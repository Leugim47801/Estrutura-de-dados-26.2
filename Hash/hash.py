"""
tabela_hash.py
Tabela Hash (tabela de dispersão / escrutínio) com:
  - função de hashing configurável (divisão, multiplicação, dobra,
    meio-quadrado, extração, raiz e universal);
  - resolução de colisão por:
      * encadeamento exterior                  -> TabelaHashEncadeada
      * endereçamento aberto, sondagem linear  -> TabelaHashAberta(sondagem="linear")
      * endereçamento aberto, hash duplo       -> TabelaHashAberta(sondagem="duplo")
  - inserção, busca e remoção por chave;
  - redimensionamento automático (rehash) para manter O(1) médio;
  - estatísticas (colisões, sondagens, rehashes, maior cadeia/cluster).

Mudanças em relação à primeira versão:
  1. h_multiplicacao agora usa 64 bits (antes a máscara de 32 bits jogava
     fora os bits altos da chave: chaves como i << 32 colidiam todas).
  2. O endereçamento aberto conta as "lápides" no fator de carga. Antes,
     inserir/remover muitas vezes enchia a tabela de lápides, sem nenhuma
     posição vazia, e a busca por chave ausente virava O(m).
  3. Novas funções de hashing: extração e raiz (pedidas na especificação).
  4. Novo método de sondagem: hash duplo.
  5. As colisões/sondagens feitas durante o rehash não entram nas métricas.
  6. Métodos de estatística: estatisticas() e maior_agrupamento().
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
_FNV_OFFSET = 0xCBF29CE484222325
_FNV_PRIMO = 0x100000001B3
_PHI_64 = 11400714819323198485  # floor(2**64 / phi): constante de Knuth


def chave_para_inteiro(chave):
    """Converte a chave num inteiro não negativo de até 64 bits."""
    if isinstance(chave, int):
        return chave & _MASCARA_64
    if isinstance(chave, (tuple, list)):
        texto = "\x1f".join(str(x) for x in chave)  # \x1f separa os campos
    else:
        texto = str(chave)
    h = _FNV_OFFSET
    for byte in texto.encode("utf-8"):
        h ^= byte
        h = (h * _FNV_PRIMO) & _MASCARA_64
    return h


# ----------------------------------------------------------------------
# 2) FUNÇÕES DE HASHING  (todas: f(k, m) -> índice em [0, m-1])
# ----------------------------------------------------------------------

def h_divisao(k, m):
    """Método da divisão: h(k) = k mod m. (m deve ser primo.)"""
    return k % m


def h_multiplicacao(k, m):
    """Método da multiplicação (Knuth), em aritmética inteira de 64 bits:
    h(k) = floor(m * frac(k * A)), com A = 1/phi.
    Em inteiros: ((k * A64) mod 2**64) * m >> 64. Usa TODOS os bits de k."""
    frac = (k * _PHI_64) & _MASCARA_64
    return (frac * m) >> 64


def h_dobra(k, m):
    """Método da dobra (enlaçamento): soma os blocos de 3 dígitos decimais
    da chave e tira o resto por m.
    Limitação: a soma é no máximo ~7 * 999, então com m grande os índices
    ficam concentrados nas primeiras posições. Serve de exemplo de função
    que parece razoável mas se comporta mal."""
    soma = 0
    while k:
        soma += k % 1000
        k //= 1000
    return soma % m


def h_meio_quadrado(k, m):
    """Método do meio-quadrado: eleva a chave (64 bits) ao quadrado
    (128 bits) e usa os 64 bits do meio (bits 32 a 95)."""
    k2 = (k & _MASCARA_64) ** 2
    return ((k2 >> 32) & _MASCARA_64) % m


def criar_extracao(inicio=0, tamanho=9):
    """Extração: usa só `tamanho` dígitos decimais da chave, a partir da
    posição `inicio` (contada da direita para a esquerda), depois mod m."""
    div, mod = 10 ** inicio, 10 ** tamanho

    def h_extracao(k, m):
        return ((k // div) % mod) % m

    return h_extracao


def h_raiz(k, m, base=11):
    """Transformação de raiz: lê os dígitos decimais da chave como se
    estivessem escritos na base `base` (11 por padrão) e tira o resto por m."""
    return int(str(k), base) % m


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
    "extracao": criar_extracao(0, 9),
    "raiz": h_raiz,
    "universal": criar_hash_universal(semente=42),
}


# ----------------------------------------------------------------------
# 3) UTILITÁRIO: próximo número primo (capacidade prima ajuda a divisão
#    e garante que o hash duplo percorre a tabela inteira)
# ----------------------------------------------------------------------

def _eh_primo(n):
    if n < 2:
        return False
    if n < 4:
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    f = 5
    while f * f <= n:
        if n % f == 0 or n % (f + 2) == 0:
            return False
        f += 6
    return True


def proximo_primo(n):
    while not _eh_primo(n):
        n += 1
    return n


# ----------------------------------------------------------------------
# 4) CLASSE BASE (parte comum às estratégias)
# ----------------------------------------------------------------------

class _TabelaBase:
    def __init__(self, capacidade=11, funcao_hash=h_divisao, fator_max=0.75):
        if fator_max <= 0:
            raise ValueError("fator_max deve ser positivo")
        self._m = proximo_primo(max(capacidade, 3))  # tamanho da tabela
        self._hash = funcao_hash                     # função configurável
        self._fator_max = fator_max                  # limite p/ redimensionar
        self._n = 0                                  # nº de elementos
        # estatísticas
        self.colisoes = 0           # inserções cuja posição inicial já estava ocupada
        self.sondagens = 0          # posições/nós examinados (inserção e busca; o fim do
                                    # caminho conta como 1 acesso)
        self.redimensionamentos = 0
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

    def __delitem__(self, chave):
        if not self.remover(chave):
            raise KeyError(chave)

    def __iter__(self):
        for chave, _ in self.itens():
            yield chave

    @property
    def fator_carga(self):
        return self._n / self._m

    def estatisticas(self):
        return {
            "elementos": self._n,
            "capacidade": self._m,
            "fator_carga": round(self.fator_carga, 3),
            "colisoes": self.colisoes,
            "sondagens": self.sondagens,
            "redimensionamentos": self.redimensionamentos,
            "maior_agrupamento": self.maior_agrupamento(),
        }

    def _redimensionar(self):
        """Rehash: reinsere tudo. Se a tabela está cheia de verdade, a nova
        tabela tem ~2x o tamanho; se está cheia de lápides (poucos elementos
        vivos), só limpa as lápides mantendo o tamanho. O(n), mas raro, então
        o custo amortizado por inserção continua O(1)."""
        itens = list(self.itens())
        colisoes, sondagens = self.colisoes, self.sondagens
        if self._n / self._m > self._fator_max / 2:
            self._m = proximo_primo(self._m * 2)
        self._n = 0
        self._criar_estrutura()
        for chave, dado in itens:
            self._inserir_interno(chave, dado, substituir=True)
        # o trabalho do rehash não entra nas métricas das operações do usuário
        self.colisoes, self.sondagens = colisoes, sondagens
        self.redimensionamentos += 1

    def inserir(self, chave, dado=None, substituir=True):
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
            self.sondagens += 1
            if no.chave == chave:         # é duplicata!
                if substituir:
                    no.dado = dado
                return False
            no = no.prox
        self.sondagens += 1               # o acesso que grava o novo nó
        self._baldes[i] = _No(chave, dado, self._baldes[i])  # insere na cabeça
        self._n += 1
        return True

    def buscar(self, chave):
        """Retorna (dado,) se achar, senão None. (Tupla permite guardar None.)"""
        no = self._baldes[self._indice(chave)]
        while no is not None:
            self.sondagens += 1
            if no.chave == chave:
                return (no.dado,)
            no = no.prox
        self.sondagens += 1               # fim da lista (busca sem sucesso)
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

    def maior_agrupamento(self):
        """Maior cadeia (lista ligada) da tabela."""
        maior = 0
        for cabeca in self._baldes:
            c, no = 0, cabeca
            while no is not None:
                c, no = c + 1, no.prox
            maior = max(maior, c)
        return maior

    maior_cadeia = maior_agrupamento   # nome da primeira versão


# ----------------------------------------------------------------------
# 6) ENDEREÇAMENTO ABERTO (sondagem linear ou hash duplo)
# ----------------------------------------------------------------------
# Tudo fica dentro do próprio array. Se a posição h está ocupada, tenta
#   linear: h+1, h+2, ...            (passo sempre 1)
#   duplo : h+p, h+2p, ...           (p = 1 + k mod (m-1), depende da chave)
# sempre de forma circular. Como m é primo, qualquer passo entre 1 e m-1
# visita todas as posições. Ao remover, deixamos uma "lápide" (REMOVIDO)
# para não quebrar a busca de chaves que passaram por ali.
# As lápides CONTAM no fator de carga: elas alongam as sondagens do mesmo
# jeito que um elemento vivo, e o rehash também serve para limpá-las.

_VAZIO = None
_REMOVIDO = object()   # marcador único (lápide)


class TabelaHashAberta(_TabelaBase):
    def __init__(self, capacidade=11, funcao_hash=h_divisao, fator_max=0.5,
                 sondagem="linear"):
        if sondagem not in ("linear", "duplo"):
            raise ValueError("sondagem deve ser 'linear' ou 'duplo'")
        if not 0 < fator_max < 1:
            raise ValueError("no endereçamento aberto, 0 < fator_max < 1")
        self._sondagem = sondagem
        super().__init__(capacidade, funcao_hash, fator_max)

    def _criar_estrutura(self):
        self._slots = [_VAZIO] * self._m
        self._lapides = 0

    @property
    def fator_carga(self):
        """Elementos vivos + lápides, sobre o tamanho da tabela."""
        return (self._n + self._lapides) / self._m

    def _inicio_passo(self, chave):
        """Retorna (posição inicial, passo da sondagem)."""
        k = chave_para_inteiro(chave)
        inicio = self._hash(k, self._m) % self._m
        passo = 1 if self._sondagem == "linear" else 1 + k % (self._m - 1)
        return inicio, passo

    def _inserir_interno(self, chave, dado, substituir):
        i, passo = self._inicio_passo(chave)
        lapide = None      # primeira posição "removida" encontrada (reaproveitável)
        destino = None
        for n in range(self._m):
            self.sondagens += 1
            slot = self._slots[i]
            if slot is _VAZIO:                 # fim da sequência: chave não existe
                destino = i if lapide is None else lapide
                break
            if slot is _REMOVIDO:
                if lapide is None:
                    lapide = i
            else:
                if n == 0:
                    self.colisoes += 1         # posição inicial já ocupada
                if slot[0] == chave:           # RESOLUÇÃO: mesma chave = duplicata
                    if substituir:
                        self._slots[i] = (chave, dado)
                    return False
            i = (i + passo) % self._m
        else:                                  # percorreu tudo sem achar vazio
            if lapide is None:
                raise RuntimeError("Tabela cheia")
            destino = lapide
        if self._slots[destino] is _REMOVIDO:
            self._lapides -= 1                 # reaproveitou uma lápide
        self._slots[destino] = (chave, dado)
        self._n += 1
        return True

    def _achar_posicao(self, chave):
        i, passo = self._inicio_passo(chave)
        for _ in range(self._m):
            self.sondagens += 1
            slot = self._slots[i]
            if slot is _VAZIO:
                return None
            if slot is not _REMOVIDO and slot[0] == chave:
                return i
            i = (i + passo) % self._m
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
        self._lapides += 1
        return True

    def itens(self):
        for slot in self._slots:
            if slot is not _VAZIO and slot is not _REMOVIDO:
                yield slot

    def maior_agrupamento(self):
        """Maior cluster: posições consecutivas não vazias (lápides contam,
        pois também alongam a sondagem)."""
        melhor = atual = 0
        for slot in self._slots:
            if slot is _VAZIO:
                atual = 0
            else:
                atual += 1
                if atual > melhor:
                    melhor = atual
        return melhor
