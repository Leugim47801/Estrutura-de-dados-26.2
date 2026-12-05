"""
tabela_hash.py
Tabela Hash (tabela de dispersão / escrutínio) com:
  - função de hashing configurável (divisão, multiplicação, dobra,
    meio-quadrado e universal);
  - duas formas de resolver colisão:
      * encadeamento exterior   -> TabelaHashEncadeada
      * endereçamento aberto    -> TabelaHashAberta (sondagem linear)
  - inserção, busca e remoção por chave;
  - redimensionamento automático (rehash) para manter O(1) médio.
"""

import random

# ----------------------------------------------------------------------
# 1) CHAVE -> INTEIRO
# ----------------------------------------------------------------------
# As funções de hashing trabalham com números inteiros. Se a chave for
# um texto, uma tupla (ex.: uma linha inteira do CSV) etc., primeiro a
# transformamos em inteiro. NÃO usamos o hash() do Python, pois para
# strings ele muda a cada execução (aleatorização de segurança).
# Usamos o FNV-1a de 64 bits, simples e determinístico.

_MASCARA_64 = (1 << 64) - 1


def chave_para_inteiro(chave):
    if isinstance(chave, int):
        return abs(chave)
    if isinstance(chave, (tuple, list)):
        texto = "\x1f".join(str(x) for x in chave)  # \x1f separa os campos
    else:
        texto = str(chave)
    h = 0xCBF29CE484222325  # constante inicial do FNV-1a
    for byte in texto.encode("utf-8"):
        h ^= byte
        h = (h * 0x100000001B3) & _MASCARA_64
    return h


# ----------------------------------------------------------------------
# 2) FUNÇÕES DE HASHING  (todas: f(k, m) -> índice em [0, m-1])
# ----------------------------------------------------------------------

def h_divisao(k, m):
    """Método da divisão: h(k) = k mod m. (m deve ser primo.)"""
    return k % m


def h_multiplicacao(k, m):
    """Método da multiplicação (Knuth), em aritmética inteira de 32 bits:
    h(k) = floor(m * frac(k * A)), com A ~ (sqrt(5)-1)/2 = 2654435769/2^32."""
    frac = (k * 2654435769) & 0xFFFFFFFF  # parte fracionária de k*A (x 2^32)
    return (frac * m) >> 32


def h_dobra(k, m):
    """Método da dobra (enlaçamento): quebra o número em grupos de 3
    dígitos, soma os grupos e tira o resto por m."""
    s = str(k)
    soma = sum(int(s[i:i + 3]) for i in range(0, len(s), 3))
    return soma % m


def h_meio_quadrado(k, m):
    """Método do meio-quadrado: eleva ao quadrado e pega os bits do meio."""
    k2 = (k & 0xFFFFFFFF) ** 2          # até 64 bits
    meio = (k2 >> 16) & 0xFFFFFFFF      # 32 bits do meio
    return meio % m


def criar_hash_universal(semente=None):
    """Hashing universal: h(k) = ((a*k + b) mod p) mod m, com p primo
    grande e a, b sorteados. Sorteando a função, nenhuma entrada fixa
    consegue ser 'sempre ruim'."""
    rng = random.Random(semente)
    p = (1 << 61) - 1                    # primo de Mersenne
    a = rng.randrange(1, p)
    b = rng.randrange(0, p)

    def h_universal(k, m):
        return ((a * k + b) % p) % m

    return h_universal


FUNCOES_HASH = {
    "divisao": h_divisao,
    "multiplicacao": h_multiplicacao,
    "dobra": h_dobra,
    "meio_quadrado": h_meio_quadrado,
    "universal": criar_hash_universal(semente=42),
}


# ----------------------------------------------------------------------
# 3) UTILITÁRIO: próximo número primo (capacidade primo ajuda a divisão)
# ----------------------------------------------------------------------

def _eh_primo(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True


def proximo_primo(n):
    while not _eh_primo(n):
        n += 1
    return n


# ----------------------------------------------------------------------
# 4) CLASSE BASE (parte comum às duas estratégias)
# ----------------------------------------------------------------------

class _TabelaBase:
    def __init__(self, capacidade=11, funcao_hash=h_divisao, fator_max=0.75):
        self._m = proximo_primo(max(capacidade, 3))  # tamanho da tabela
        self._hash = funcao_hash                     # função configurável
        self._fator_max = fator_max                  # limite p/ redimensionar
        self._n = 0                                  # nº de elementos
        self.colisoes = 0                            # estatística
        self._criar_estrutura()

    def _indice(self, chave):
        """chave -> inteiro -> índice. Garante que fique em [0, m-1]."""
        return self._hash(chave_para_inteiro(chave), self._m) % self._m

    # --- interface "de dicionário" (açúcar sintático) ---
    def __len__(self):
        return self._n

    def __contains__(self, chave):
        return self.buscar(chave) is not None

    def __getitem__(self, chave):
        r = self.buscar(chave)
        if r is None:
            raise KeyError(chave)
        return r[0]

    def __setitem__(self, chave, dado):
        self.inserir(chave, dado)

    @property
    def fator_carga(self):
        return self._n / self._m

    def _redimensionar(self):
        """Rehash: nova tabela ~2x maior, reinsere tudo (O(n), mas raro,
        então o custo amortizado por inserção continua O(1))."""
        itens = list(self.itens())
        self._m = proximo_primo(self._m * 2)
        self._n = 0
        self._criar_estrutura()
        for chave, dado in itens:
            self._inserir_interno(chave, dado, substituir=True)

    def inserir(self, chave, dado, substituir=True):
        """Insere (chave, dado).
        Retorna True se a chave era NOVA, False se já existia (duplicata).
        substituir=False -> mantém o dado antigo (útil p/ deduplicar)."""
        novo = self._inserir_interno(chave, dado, substituir)
        if novo and self.fator_carga > self._fator_max:
            self._redimensionar()
        return novo


# ----------------------------------------------------------------------
# 5) ENCADEAMENTO EXTERIOR
# ----------------------------------------------------------------------
# Cada posição do array guarda o início de uma lista ligada. Chaves que
# caem no mesmo índice (colisão) são penduradas na mesma lista.

class _No:
    __slots__ = ("chave", "dado", "prox")

    def __init__(self, chave, dado, prox=None):
        self.chave, self.dado, self.prox = chave, dado, prox


class TabelaHashEncadeada(_TabelaBase):
    def __init__(self, capacidade=11, funcao_hash=h_divisao, fator_max=0.75):
        super().__init__(capacidade, funcao_hash, fator_max)

    def _criar_estrutura(self):
        self._baldes = [None] * self._m   # array indexável de "cabeças"

    def _inserir_interno(self, chave, dado, substituir):
        i = self._indice(chave)
        no = self._baldes[i]
        if no is not None:
            self.colisoes += 1            # posição já ocupada = colisão
        # RESOLUÇÃO DA COLISÃO: percorre a lista procurando a MESMA chave
        while no is not None:
            if no.chave == chave:         # é duplicata!
                if substituir:
                    no.dado = dado
                return False
            no = no.prox
        self._baldes[i] = _No(chave, dado, self._baldes[i])  # insere na cabeça
        self._n += 1
        return True

    def buscar(self, chave):
        """Retorna (dado,) se achar, senão None. (Tupla permite guardar None.)"""
        no = self._baldes[self._indice(chave)]
        while no is not None:
            if no.chave == chave:
                return (no.dado,)
            no = no.prox
        return None

    def remover(self, chave):
        """Remove a chave. Retorna True se removeu, False se não existia."""
        i = self._indice(chave)
        ant, no = None, self._baldes[i]
        while no is not None:
            if no.chave == chave:
                if ant is None:
                    self._baldes[i] = no.prox
                else:
                    ant.prox = no.prox
                self._n -= 1
                return True
            ant, no = no, no.prox
        return False

    def itens(self):
        for cabeca in self._baldes:
            no = cabeca
            while no is not None:
                yield no.chave, no.dado
                no = no.prox

    def maior_cadeia(self):
        maior = 0
        for cabeca in self._baldes:
            c, no = 0, cabeca
            while no is not None:
                c, no = c + 1, no.prox
            maior = max(maior, c)
        return maior


# ----------------------------------------------------------------------
# 6) ENDEREÇAMENTO ABERTO (sondagem linear)
# ----------------------------------------------------------------------
# Tudo fica dentro do próprio array. Se a posição h está ocupada, tenta
# h+1, h+2, ... (circular). Ao remover, deixamos uma "lápide"
# (REMOVIDO) para não quebrar a busca de chaves que passaram por ali.

_VAZIO = None
_REMOVIDO = object()   # marcador único (lápide)


class TabelaHashAberta(_TabelaBase):
    def __init__(self, capacidade=11, funcao_hash=h_divisao, fator_max=0.5):
        super().__init__(capacidade, funcao_hash, fator_max)

    def _criar_estrutura(self):
        self._slots = [_VAZIO] * self._m

    def _inserir_interno(self, chave, dado, substituir):
        inicio = self._indice(chave)
        lapide = None      # primeira posição "removida" encontrada (reaproveitável)
        destino = None
        for passo in range(self._m):
            i = (inicio + passo) % self._m     # sondagem linear
            slot = self._slots[i]
            if slot is _VAZIO:                 # fim da sequência: chave não existe
                destino = lapide if lapide is not None else i
                break
            if slot is _REMOVIDO:
                if lapide is None:
                    lapide = i
                continue
            if passo == 0:
                self.colisoes += 1             # posição inicial já ocupada
            if slot[0] == chave:               # RESOLUÇÃO: mesma chave = duplicata
                if substituir:
                    self._slots[i] = (chave, dado)
                return False
        else:                                  # percorreu tudo sem achar vazio
            if lapide is None:
                raise RuntimeError("Tabela cheia")
            destino = lapide
        self._slots[destino] = (chave, dado)
        self._n += 1
        return True

    def _achar_posicao(self, chave):
        inicio = self._indice(chave)
        for passo in range(self._m):
            i = (inicio + passo) % self._m
            slot = self._slots[i]
            if slot is _VAZIO:
                return None
            if slot is not _REMOVIDO and slot[0] == chave:
                return i
        return None

    def buscar(self, chave):
        i = self._achar_posicao(chave)
        return None if i is None else (self._slots[i][1],)

    def remover(self, chave):
        i = self._achar_posicao(chave)
        if i is None:
            return False
        self._slots[i] = _REMOVIDO
        self._n -= 1
        return True

    def itens(self):
        for slot in self._slots:
            if slot is not _VAZIO and slot is not _REMOVIDO:
                yield slot

