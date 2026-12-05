# ==============================================================================
# 1. CLASSE BASE (ESTRUTURA LINEAR)
# Define o "molde" e as regras comuns para todas as listas e filas.
# ==============================================================================
class EstruturaLinear:
    def __init__(self, iteravel=None, capacidade=None):
        self.tamanho = 0              # Contador de quantos nós existem na estrutura
        self.capacidade = capacidade  # Limite máximo de itens (None = sem limite)
        
        # Variáveis de memória usadas apenas pelo método consultaProximo(chave)
        # para lembrar onde a última busca parou quando há chaves repetidas:
        self._ultimo_no = None
        self._ultima_chave = None

        # Se o usuário passar uma lista/tupla na criação (ex: Lista([10, 20])),
        # percorre esse iterável e insere cada item no fim da estrutura.
        if iteravel:
            for item in iteravel:
                self.insereNoFim(item)

    def _chave(self, dado):
        """
        Extrai a chave de busca do 'dado'.
        Se o dado for um objeto complexo com atributo .chave (ex: Pedido, PalavraIndice),
        retorna dado.chave. Se for um tipo simples (ex: int 10, str 'Ana'), retorna o próprio dado.
        """
        return dado.chave if hasattr(dado, 'chave') else dado

    def __len__(self):
        """Permite usar len(estrutura) nativamente no Python."""
        return self.tamanho

    def estaVazia(self):
        """Retorna True se não houver nenhum nó (Underflow se tentar remover)."""
        return self.tamanho == 0

    def estaCheia(self):
        """Retorna True se atingiu a capacidade máxima definida (Overflow se tentar inserir)."""
        return self.capacidade is not None and self.tamanho >= self.capacidade

    def _checkOverflow(self):
        """Trava de segurança chamada antes de qualquer inserção."""
        if self.estaCheia():
            raise OverflowError("Estrutura cheia (Overflow).")

    def _checkUnderflow(self):
        """Trava de segurança chamada antes de qualquer remoção ou consulta."""
        if self.estaVazia():
            raise IndexError("Estrutura vazia (Underflow).")

    def __getitem__(self, pos):
        """Permite ler elementos usando colchetes, ex: x = lista[1]."""
        return self.consultaPosicao(pos)

    def __setitem__(self, pos, valor):
        """Permite alterar elementos usando colchetes, ex: lista[1] = 99."""
        self.atualizaPosicao(pos, valor)

    def ordena(self):
        """
        Ordena os elementos em ordem crescente usando Bubble Sort (bolha).
        Compara pares vizinhos (j e j+1) e chama swap(j) se estiverem fora de ordem.
        """
        for i in range(self.tamanho):
            trocou = False
            for j in range(1, self.tamanho - i):
                if self._chave(self[j]) > self._chave(self[j + 1]):
                    self.swap(j)
                    trocou = True
            if not trocou:  # Se passou pela lista sem fazer trocas, já está ordenada
                break


# ==============================================================================
# 2. LISTA ENCADEADA SIMPLES
# Cada nó conhece apenas o PRÓXIMO nó (sentido único: inicio -> ... -> fim).
# ==============================================================================
class NoSimples:
    def __init__(self, dado):
        self.dado = dado  # Informação armazenada dentro do nó
        self.prox = None  # Referência (ponteiro) para o próximo NoSimples (ou None)


class ListaEncadeadaSimples(EstruturaLinear):
    def __init__(self, iteravel=None, capacidade=None):
        self.inicio = None  # Aponta para o 1º nó da lista
        self.fim = None     # Aponta para o último nó da lista
        super().__init__(iteravel, capacidade)

    def _obterNo(self, pos):
        """
        Método interno que caminha de nó em nó a partir do início até chegar
        na 'pos' desejada (indexação começa em 1). Retorna o objeto NoSimples.
        """
        if pos < 1 or pos > self.tamanho:
            raise IndexError("Posição fora dos limites (out of bound).")
        aux = self.inicio
        for _ in range(1, pos):
            aux = aux.prox
        return aux

    # --- INSERÇÕES ---
    def insereNoInicio(self, dado):
        """Cria um nó e o coloca na frente do atual self.inicio (custo O(1))."""
        self._checkOverflow()
        novo = NoSimples(dado)
        if not self.inicio:               # Caso 1: lista estava vazia
            self.inicio = self.fim = novo
        else:                             # Caso 2: lista já tem elementos
            novo.prox = self.inicio       # O novo nó aponta para o antigo primeiro
            self.inicio = novo            # O início da lista passa a ser o novo nó
        self.tamanho += 1

    def insereNoFim(self, dado):
        """Cria um nó e o engata logo após o atual self.fim (custo O(1))."""
        self._checkOverflow()
        novo = NoSimples(dado)
        if not self.inicio:               # Caso 1: lista estava vazia
            self.inicio = self.fim = novo
        else:                             # Caso 2: engata no último nó e atualiza self.fim
            self.fim.prox = novo
            self.fim = novo
        self.tamanho += 1

    def insereNaPosicao(self, dado, pos):
        """Insere um novo nó exatamente na posição 'pos', empurrando os seguintes."""
        self._checkOverflow()
        if pos < 1 or pos > self.tamanho + 1:
            raise IndexError("Posição fora dos limites.")
        if pos == 1:
            return self.insereNoInicio(dado)
        if pos == self.tamanho + 1:
            return self.insereNoFim(dado)

        # Para inserir no meio, precisamos parar um nó ANTES (pos - 1)
        ant = self._obterNo(pos - 1)
        novo = NoSimples(dado)
        novo.prox = ant.prox  # O novo nó aponta para quem estava na posição
        ant.prox = novo       # O nó anterior passa a apontar para o novo nó
        self.tamanho += 1

    def insereDepoisDaChave(self, chave, dado):
        """Procura o nó com a 'chave' e insere o novo 'dado' logo depois dele."""
        self._checkOverflow()
        aux = self.inicio
        while aux:
            if self._chave(aux.dado) == chave:
                if aux == self.fim:
                    return self.insereNoFim(dado)
                novo = NoSimples(dado)
                novo.prox = aux.prox
                aux.prox = novo
                self.tamanho += 1
                return
            aux = aux.prox
        raise KeyError("Chave não encontrada.")

    # --- ATUALIZAÇÕES ---
    def atualiza(self, chave, dadoNovo):
        """Localiza o primeiro nó com a 'chave' e substitui seu conteúdo (dado)."""
        aux = self.inicio
        while aux:
            if self._chave(aux.dado) == chave:
                aux.dado = dadoNovo
                return
            aux = aux.prox
        raise KeyError("Chave não encontrada.")

    def atualizaPosicao(self, pos, dadoNovo):
        """Vai direto ao nó da posição 'pos' e troca o dado guardado nele."""
        self._obterNo(pos).dado = dadoNovo

    # --- REMOÇÕES ---
    def deletaDoInicio(self):
        """Remove o primeiro nó, avança self.inicio e devolve o dado removido (O(1))."""
        self._checkUnderflow()
        removido = self.inicio
        dado = removido.dado
        self.inicio = self.inicio.prox  # O 2º nó vira o 1º
        if not self.inicio:             # Se a lista ficou vazia, zera o fim também
            self.fim = None
        del removido                    # Apaga a referência do nó para liberar memória
        self.tamanho -= 1
        return dado

    def deletaDoFim(self):
        """
        Remove o último nó (O(n)). Na lista simples precisamos caminhar até o
        penúltimo nó porque o último nó não tem ponteiro para trás.
        """
        self._checkUnderflow()
        if self.tamanho == 1:
            return self.deletaDoInicio()
        penultimo = self._obterNo(self.tamanho - 1)
        removido = self.fim
        dado = removido.dado
        penultimo.prox = None   # Corta a ligação com o antigo último nó
        self.fim = penultimo    # O penúltimo passa a ser o novo fim
        del removido
        self.tamanho -= 1
        return dado

    def deletaPosicao(self, pos):
        """Remove o nó da posição 'pos' ligando o anterior diretamente ao próximo."""
        self._checkUnderflow()
        if pos == 1:
            return self.deletaDoInicio()
        if pos == self.tamanho:
            return self.deletaDoFim()
        ant = self._obterNo(pos - 1)
        removido = ant.prox
        dado = removido.dado
        ant.prox = removido.prox  # "Pula" o nó removido
        del removido
        self.tamanho -= 1
        return dado

    def deleta(self, chave):
        """Busca um nó pela 'chave', remove-o da cadeia e retorna seu dado."""
        self._checkUnderflow()
        if self._chave(self.inicio.dado) == chave:
            return self.deletaDoInicio()
        aux = self.inicio
        while aux.prox:
            if self._chave(aux.prox.dado) == chave:
                removido = aux.prox
                dado = removido.dado
                if removido == self.fim:
                    self.fim = aux
                aux.prox = removido.prox
                del removido
                self.tamanho -= 1
                return dado
            aux = aux.prox
        raise KeyError("Chave não encontrada.")

    # --- CONSULTAS E PERCURSO ---
    def consultaInicio(self):
        """Apenas espia o dado do 1º nó sem removê-lo."""
        self._checkUnderflow()
        return self.inicio.dado

    def consultaFim(self):
        """Apenas espia o dado do último nó sem removê-lo."""
        self._checkUnderflow()
        return self.fim.dado

    def consultaPosicao(self, pos):
        """Retorna o dado armazenado no nó da posição 'pos'."""
        return self._obterNo(pos).dado

    def consulta(self, chave):
        """
        Busca a primeira ocorrência da 'chave' e salva o nó encontrado em
        self._ultimo_no caso o usuário queira buscar repetições depois.
        """
        aux = self.inicio
        while aux:
            if self._chave(aux.dado) == chave:
                self._ultimo_no = aux
                self._ultima_chave = chave
                return aux.dado
            aux = aux.prox
        return None

    def consultaProximo(self, chave):
        """Continua a busca a partir do nó seguinte ao último encontrado."""
        if self._ultima_chave != chave or not self._ultimo_no:
            return self.consulta(chave)
        aux = self._ultimo_no.prox
        while aux:
            if self._chave(aux.dado) == chave:
                self._ultimo_no = aux
                return aux.dado
            aux = aux.prox
        return None

    def __iter__(self):
        """Torna a lista iterável em laços 'for item in lista:'."""
        aux = self.inicio
        while aux:
            yield aux.dado  # Entrega o dado atual e pausa até a próxima volta do loop
            aux = aux.prox

    def swap(self, pos):
        """Troca os dados entre os nós 'pos' e 'pos + 1' sem precisar religar ponteiros."""
        no1 = self._obterNo(pos)
        no2 = self._obterNo(pos + 1)
        no1.dado, no2.dado = no2.dado, no1.dado

    # --- OPERAÇÕES ESPECÍFICAS DA LISTA SIMPLES ---
    def concatenar(self, outra):
        """Engata o fim desta lista ao início de 'outra' em O(1) e esvazia 'outra'."""
        if outra.estaVazia():
            return
        if self.estaVazia():
            self.inicio, self.fim = outra.inicio, outra.fim
        else:
            self.fim.prox = outra.inicio
            self.fim = outra.fim
        self.tamanho += outra.tamanho
        outra.inicio = outra.fim = None
        outra.tamanho = 0

    def separar(self, pos):
        """Corta a lista na posição 'pos', devolvendo uma nova lista com a 2ª metade."""
        if pos <= 1 or pos > self.tamanho:
            raise IndexError("Posição de corte inválida.")
        nova = ListaEncadeadaSimples()
        corte = self._obterNo(pos - 1)       # Nó imediatamente anterior ao corte
        nova.inicio, nova.fim = corte.prox, self.fim
        nova.tamanho = self.tamanho - (pos - 1)
        corte.prox = None                    # Encerra a primeira lista no ponto de corte
        self.fim = corte
        self.tamanho = pos - 1
        return nova

    def inserirListaEntre(self, pos, outra):
        """Encaixa todos os nós de 'outra' logo após o nó da posição 'pos'."""
        if outra.estaVazia():
            return
        alvo = self._obterNo(pos)
        outra.fim.prox = alvo.prox  # O fim da lista inserida aponta para o resto da original
        alvo.prox = outra.inicio    # O nó alvo aponta para o início da lista inserida
        if alvo == self.fim:
            self.fim = outra.fim
        self.tamanho += outra.tamanho
        outra.inicio = outra.fim = None
        outra.tamanho = 0


# ==============================================================================
# 3. LISTA ENCADEADA DUPLA (E CIRCULAR)
# Cada nó conhece o PRÓXIMO (prox) e o ANTERIOR (ant).
# Se circular=True, o último nó aponta de volta para o primeiro (formando um anel).
# ==============================================================================
class NoDuplo:
    def __init__(self, dado):
        self.dado = dado  # Conteúdo guardado no nó
        self.prox = None  # Ponteiro para o nó seguinte
        self.ant = None   # Ponteiro para o nó anterior


class ListaEncadeadaDupla(EstruturaLinear):
    def __init__(self, iteravel=None, capacidade=None, circular=False):
        self.inicio = None
        self.fim = None
        self.circular = circular  # Define se as pontas se conectam
        super().__init__(iteravel, capacidade)

    def _fecharCiclo(self):
        """Se a lista for circular, garante que fim.prox == inicio e inicio.ant == fim."""
        if self.circular and self.tamanho > 0:
            self.fim.prox = self.inicio
            self.inicio.ant = self.fim

    def _obterNo(self, pos):
        """Localiza o nó na posição 'pos' (base 1)."""
        if pos < 1 or pos > self.tamanho:
            raise IndexError("Posição fora dos limites.")
        aux = self.inicio
        for _ in range(1, pos):
            aux = aux.prox
        return aux

    def insereNoInicio(self, dado):
        """Insere na frente ajustando 'prox' do novo e 'ant' do antigo início."""
        self._checkOverflow()
        novo = NoDuplo(dado)
        if not self.inicio:
            self.inicio = self.fim = novo
        else:
            novo.prox = self.inicio
            self.inicio.ant = novo
            self.inicio = novo
        self.tamanho += 1
        self._fecharCiclo()

    def insereNoFim(self, dado):
        """Insere no final ajustando 'ant' do novo e 'prox' do antigo fim."""
        self._checkOverflow()
        novo = NoDuplo(dado)
        if not self.inicio:
            self.inicio = self.fim = novo
        else:
            novo.ant = self.fim
            self.fim.prox = novo
            self.fim = novo
        self.tamanho += 1
        self._fecharCiclo()

    def insereNaPosicao(self, dado, pos):
        """Insere no meio ligando os 4 ponteiros envolvidos (ant e prox dos vizinhos)."""
        self._checkOverflow()
        if pos == 1:
            return self.insereNoInicio(dado)
        if pos == self.tamanho + 1:
            return self.insereNoFim(dado)
        atual = self._obterNo(pos)
        novo = NoDuplo(dado)
        novo.ant, novo.prox = atual.ant, atual
        atual.ant.prox = novo
        atual.ant = novo
        self.tamanho += 1

    def atualiza(self, chave, dadoNovo):
        """Busca pela chave (usando range(tamanho) para não travar se for circular)."""
        aux = self.inicio
        for _ in range(self.tamanho):
            if self._chave(aux.dado) == chave:
                aux.dado = dadoNovo
                return
            aux = aux.prox
        raise KeyError("Chave não encontrada.")

    def atualizaPosicao(self, pos, dadoNovo):
        self._obterNo(pos).dado = dadoNovo

    def deletaDoInicio(self):
        """Remove do início em O(1) e refaz o ciclo se a lista for circular."""
        self._checkUnderflow()
        removido = self.inicio
        dado = removido.dado
        if self.tamanho == 1:
            self.inicio = self.fim = None
        else:
            self.inicio = self.inicio.prox
            self.inicio.ant = None
        del removido
        self.tamanho -= 1
        self._fecharCiclo()
        return dado

    def deletaDoFim(self):
        """Remove do fim em O(1)! Diferente da lista simples, aqui temos self.fim.ant."""
        self._checkUnderflow()
        removido = self.fim
        dado = removido.dado
        if self.tamanho == 1:
            self.inicio = self.fim = None
        else:
            self.fim = self.fim.ant
            self.fim.prox = None
        del removido
        self.tamanho -= 1
        self._fecharCiclo()
        return dado

    def deletaPosicao(self, pos):
        """Remove o nó da posição 'pos' fazendo seus vizinhos apontarem um para o outro."""
        self._checkUnderflow()
        if pos == 1:
            return self.deletaDoInicio()
        if pos == self.tamanho:
            return self.deletaDoFim()
        removido = self._obterNo(pos)
        dado = removido.dado
        removido.ant.prox = removido.prox
        removido.prox.ant = removido.ant
        del removido
        self.tamanho -= 1
        return dado

    def deleta(self, chave):
        """Remove o primeiro nó que tiver a 'chave'."""
        self._checkUnderflow()
        aux = self.inicio
        for _ in range(self.tamanho):
            if self._chave(aux.dado) == chave:
                if aux == self.inicio:
                    return self.deletaDoInicio()
                if aux == self.fim:
                    return self.deletaDoFim()
                dado = aux.dado
                aux.ant.prox = aux.prox
                aux.prox.ant = aux.ant
                del aux
                self.tamanho -= 1
                return dado
            aux = aux.prox
        raise KeyError("Chave não encontrada.")

    def consultaInicio(self):
        self._checkUnderflow()
        return self.inicio.dado

    def consultaFim(self):
        self._checkUnderflow()
        return self.fim.dado

    def consultaPosicao(self, pos):
        return self._obterNo(pos).dado

    def consulta(self, chave):
        aux = self.inicio
        for _ in range(self.tamanho):
            if self._chave(aux.dado) == chave:
                self._ultimo_no = aux
                self._ultima_chave = chave
                return aux.dado
            aux = aux.prox
        return None

    def consultaProximo(self, chave):
        if self._ultima_chave != chave or not self._ultimo_no:
            return self.consulta(chave)
        aux = self._ultimo_no.prox
        while aux and aux != self.inicio:  # Para se der a volta completa na circular
            if self._chave(aux.dado) == chave:
                self._ultimo_no = aux
                return aux.dado
            aux = aux.prox
        return None

    def __iter__(self):
        """Percorre exatamente 'self.tamanho' nós (evita loop infinito se circular=True)."""
        aux = self.inicio
        for _ in range(self.tamanho):
            yield aux.dado
            aux = aux.prox

    def swap(self, pos):
        no1 = self._obterNo(pos)
        no2 = self._obterNo(pos + 1)
        no1.dado, no2.dado = no2.dado, no1.dado


# ==============================================================================
# 4. FILA SIMPLES (QUEUE) E FILA DUPLA (DEQUE)
# Reutilizam os métodos das listas, expondo apenas as operações típicas de fila.
# ==============================================================================
class FilaSimples(ListaEncadeadaSimples):
    """Política FIFO (First-In, First-Out): entra no fim, sai do início (ambos O(1))."""
    def enfileirar(self, dado): self.insereNoFim(dado)
    def desenfileirar(self): return self.deletaDoInicio()
    def frente(self): return self.consultaInicio()


class FilaDupla(ListaEncadeadaDupla):
    """Deque (Double-Ended Queue): permite entrar e sair pelos dois lados em O(1)."""
    def enfileirarInicio(self, dado): self.insereNoInicio(dado)
    def enfileirarFim(self, dado): self.insereNoFim(dado)
    def desenfileirarInicio(self): return self.deletaDoInicio()
    def desenfileirarFim(self): return self.deletaDoFim()


# ==============================================================================
# 5. APLICAÇÃO 1: ÍNDICE INVERTIDO (LISTA DE LISTA ENCADEADA SIMPLES)
# Estrutura: Lista principal de palavras -> cada nó guarda outra lista com (linha, pos).
# ==============================================================================

class PalavraIndice:
    """
    Representa o DADO (no.dado) armazenado dentro de cada nó da lista principal.
    Em vez de guardar apenas uma string solta, guardamos um objeto que reúne
    a palavra (chave) e a sua própria lista encadeada de posições no texto.
    """
    def __init__(self, palavra):
        # A própria palavra em minúsculo serve como 'chave' de busca.
        # É esse atributo que os métodos consulta() e ordena() da ListaEncadeadaSimples
        # leem automaticamente através do método auxiliar _chave(dado).
        self.chave = palavra

        # Cada palavra ganha sua própria ListaEncadeadaSimples vazia para armazenar
        # os pares (num_linha, pos_na_linha) onde ela aparecer ao longo do arquivo.
        self.ocorrencias = ListaEncadeadaSimples()

    def __str__(self):
        """
        Define como o objeto é impresso no terminal quando fazemos print(item).
        Percorre a sublista 'self.ocorrencias' (usando o __iter__ da lista simples)
        e formata cada tupla ligando-as com setas '->' para mostrar o encadeamento.
        """
        cadeia = " -> ".join(f"(Linha {l}, Pos {p})" for l, p in self.ocorrencias)
        return f"[{self.chave}] -> {cadeia}"


class IndiceInvertido:
    """
    Gerencia o índice completo do documento. Possui uma única lista encadeada
    externa (self.palavras) cujos nós contêm objetos do tipo PalavraIndice.
    """
    def __init__(self):
        # Lista encadeada principal (vocabulário de palavras únicas encontradas no texto)
        self.palavras = ListaEncadeadaSimples()

    def indexarArquivo(self, caminho):
        """
        Lê um arquivo .TXT, quebra o texto em linhas e palavras e preenche
        a estrutura de lista de listas.
        """
        # Abre o arquivo em modo leitura ('r') com codificação UTF-8 para aceitar acentos
        with open(caminho, "r", encoding="utf-8") as f:

            # enumerate(f, start=1) entrega cada linha do arquivo já numerada a partir de 1
            for num_linha, linha in enumerate(f, start=1):

                # 1. Limpeza de pontuação: substitui sinais gráficos por vazio ("")
                # para evitar que "Python." e "Python" sejam tratadas como palavras diferentes.
                for c in ".,!?;:()\"'-":
                    linha = linha.replace(c, "")

                # 2. Normalização e quebra em palavras:
                # .lower() transforma tudo em minúsculo ("Python" -> "python").
                # .split() separa a linha nos espaços em branco, gerando as palavras.
                # enumerate(..., start=1) numera a posição da palavra dentro daquela linha (1ª, 2ª, 3ª...).
                for pos, palavra in enumerate(linha.lower().split(), start=1):

                    # 3. Busca na lista principal:
                    # Verifica se já existe algum nó em self.palavras com chave == palavra.
                    # Se existir, 'item' recebe a referência para o objeto PalavraIndice encontrado.
                    # Se não existir, 'item' recebe None.
                    item = self.palavras.consulta(palavra)

                    # 4. Caso a palavra seja nova no texto:
                    if not item:
                        item = PalavraIndice(palavra)      # Cria o pacote (palavra + sublista vazia)
                        self.palavras.insereNoFim(item)    # Cria um NoSimples e engata no fim da lista principal

                    # 5. Registro da ocorrência (funciona tanto para palavra nova quanto repetida):
                    # Acessa a sublista 'ocorrencias' daquele nó e insere a tupla (linha, posição)
                    # no final dela em tempo constante O(1), graças ao ponteiro 'fim' da lista.
                    item.ocorrencias.insereNoFim((num_linha, pos))

    def buscar(self, palavra):
        """
        Responde à pergunta 'onde no texto esta palavra aparece?'.
        Converte a busca para minúsculo e usa o método consulta() da lista principal.
        Retorna o objeto PalavraIndice (se achar) ou None (se a palavra não existir no texto).
        """
        return self.palavras.consulta(palavra.lower())

    def exibirIndice(self):
        """
        Ordena o vocabulário em ordem alfabética e imprime todas as palavras
        seguidas de suas listas encadeadas de ocorrências.
        """
        # Reaproveita o Bubble Sort (ordena) da EstruturaLinear. Como cada item tem
        # self.chave = palavra (string), o Python compara as strings em ordem alfabética.
        self.palavras.ordena()

        # Percorre a lista principal usando o __iter__ e chama o __str__ de cada PalavraIndice
        for item in self.palavras:
            print(item)
# ==============================================================================
# 6. APLICAÇÃO 2: EDITOR DE FIGURAS GEOMÉTRICAS PLANAS
# Cada figura é uma ListaEncadeadaDupla (circular se fechada) onde cada nó
# guarda uma coordenada [x, y].
# ==============================================================================
class FiguraPlana:
    def __init__(self, nome, pontos, fechada=True):
        if len(pontos) < (3 if fechada else 2):
            raise ValueError("Quantidade insuficiente de pontos para formar a figura.")
        self.chave = nome
        self.fechada = fechada
        self.vertices = ListaEncadeadaDupla(
            [[float(x), float(y)] for x, y in pontos],
            circular=fechada,
        )

    def _no_na_posicao(self, pos):
        if pos < 1 or pos > len(self.vertices):
            raise IndexError("Posição de vértice fora dos limites.")
        return self.vertices._obterNo(pos)

    def _validar_intervalo(self, inicio, fim):
        n = len(self.vertices)
        if fim is None:
            fim = n
        if inicio < 1 or fim > n or inicio > fim:
            raise IndexError("Intervalo de vértices inválido.")
        return inicio, fim

    def perimetro(self):
        total = 0.0
        atual = self.vertices.inicio
        arestas = len(self.vertices) if self.fechada else len(self.vertices) - 1
        for _ in range(arestas):
            p1, p2 = atual.dado, atual.prox.dado
            total += ((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2) ** 0.5
            atual = atual.prox
        return total

    def editarVertice(self, pos, x, y):
        """Altera um único vértice (posição base 1)."""
        no = self._no_na_posicao(pos)
        no.dado[0] = float(x)
        no.dado[1] = float(y)

    def transladar(self, xv, yv, inicio=1, fim=None):
        """Desloca um vértice (inicio == fim), uma subsequência ou a figura toda."""
        ini, end = self._validar_intervalo(inicio, fim)
        no = self._no_na_posicao(ini)
        for _ in range(ini, end + 1):
            no.dado[0] += xv
            no.dado[1] += yv
            no = no.prox

    def escalar(self, fator, inicio=1, fim=None):
        """Aplica escala em torno do centroide na figura toda ou em um intervalo."""
        if fator <= 0:
            raise ValueError("O fator de escala deve ser maior que zero.")
        n = len(self.vertices)
        cx = sum(p[0] for p in self.vertices) / n
        cy = sum(p[1] for p in self.vertices) / n

        ini, end = self._validar_intervalo(inicio, fim)
        no = self._no_na_posicao(ini)
        for _ in range(ini, end + 1):
            no.dado[0] = cx + (no.dado[0] - cx) * fator
            no.dado[1] = cy + (no.dado[1] - cy) * fator
            no = no.prox

    def concatenarFigura(self, aresta1, outra, aresta2):
        """
        Une duas figuras fechadas removendo aresta1 (de self) e aresta2 (de outra)
        e religando os ponteiros para formar um único polígono.
        """
        if not (self.fechada and outra.fechada):
            raise ValueError("A concatenação exige duas figuras fechadas.")
        if outra is self:
            raise ValueError("Não é possível concatenar uma figura com ela mesma.")
        if len(self.vertices) < 3 or len(outra.vertices) < 3:
            raise ValueError("Figuras precisam ter ao menos 3 vértices para concatenar.")

        no1_a = self._no_na_posicao(aresta1)
        no1_b = no1_a.prox
        no2_a = outra._no_na_posicao(aresta2)
        no2_b = no2_a.prox

        no1_a.prox = no2_b
        no2_b.ant = no1_a
        no2_a.prox = no1_b
        no1_b.ant = no2_a

        self.vertices.inicio = no1_a
        self.vertices.tamanho += len(outra.vertices)
        self.vertices._fecharCiclo()
        self.vertices.fim = self.vertices.inicio.ant

        outra.vertices.inicio = None
        outra.vertices.fim = None
        outra.vertices.tamanho = 0

    def sweepLado(self, aresta, trajetoria):
        if len(trajetoria) < 2:
            raise ValueError("A trajetória do sweep precisa de ao menos 2 pontos.")
        noA = self._no_na_posicao(aresta)
        noB = noA.prox
        pA, pB = list(noA.dado), list(noB.dado)

        desloc = [(x - trajetoria[0][0], y - trajetoria[0][1]) for x, y in trajetoria[1:]]
        novos = [NoDuplo([pA[0] + dx, pA[1] + dy]) for dx, dy in desloc] + [
            NoDuplo([pB[0] + dx, pB[1] + dy]) for dx, dy in reversed(desloc)
        ]

        cursor = noA
        for novo in novos:
            novo.ant, novo.prox = cursor, cursor.prox
            cursor.prox.ant = novo
            cursor.prox = novo
            cursor = novo
            self.vertices.tamanho += 1

        if self.vertices.circular:
            self.vertices._fecharCiclo()
            self.vertices.fim = self.vertices.inicio.ant

    def renderAscii(self, titulo=None, largura=56, altura=18, cor="verde", destaques=None):
        """Gera uma grade 2D proporcional com linhas ortogonais nítidas e destaque em 'O'."""
        paleta = {
            "verde": "\033[92m",
            "azul": "\033[94m",
            "ciano": "\033[96m",
            "amarelo": "\033[93m",
            "nenhuma": "",
        }
        c_base = paleta.get(cor, "")
        c_dest = "\033[93m"
        reset = "\033[0m" if (c_base or c_dest) else ""

        pts = [[p[0], p[1]] for p in self.vertices]
        if not pts:
            return f"{titulo or self.chave}: (vazia)"

        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        escala_x = (max_x - min_x) / max(1, largura - 1) if max_x != min_x else 1.0
        escala_y = ((max_y - min_y) / max(1, altura - 1)) * 1.8 if max_y != min_y else 1.0
        escala = max(escala_x, escala_y, 1e-6)

        grade = [[" " for _ in range(largura)] for _ in range(altura)]
        cores = [["" for _ in range(largura)] for _ in range(altura)]

        def celula(x, y):
            col = int((x - min_x) / escala)
            lin = (altura - 1) - int((y - min_y) / escala)
            col = max(0, min(largura - 1, col))
            lin = max(0, min(altura - 1, lin))
            return lin, col

        def linha_segmento(p1, p2):
            l1, c1 = celula(p1[0], p1[1])
            l2, c2 = celula(p2[0], p2[1])
            passos = max(abs(l2 - l1), abs(c2 - c1), 1)

            if l1 == l2:
                traco = "-"
            elif c1 == c2:
                traco = "|"
            else:
                traco = "·"

            for i in range(passos + 1):
                t = i / passos
                l = round(l1 + (l2 - l1) * t)
                c = round(c1 + (c2 - c1) * t)
                if grade[l][c] == " ":
                    grade[l][c] = traco
                    cores[l][c] = c_base

        total = len(pts)
        n_arestas = total if self.fechada else max(0, total - 1)
        for i in range(n_arestas):
            linha_segmento(pts[i], pts[(i + 1) % total])

        marcados = set(destaques or [])
        for x, y in pts:
            l, c = celula(x, y)
            chave_pt = (round(x, 2), round(y, 2))
            if chave_pt in marcados:
                grade[l][c] = "O"
                cores[l][c] = c_dest
            else:
                grade[l][c] = "#"
                cores[l][c] = c_base

        cab = titulo or f"{self.chave} [x:{min_x:.1f}..{max_x:.1f}, y:{min_y:.1f}..{max_y:.1f}]"
        linhas_out = [f"--- {cab} ---"]
        for l in range(altura):
            corpo = "".join(
                f"{cores[l][c]}{grade[l][c]}{reset}" if cores[l][c] else grade[l][c]
                for c in range(largura)
            )
            linhas_out.append(f"|{corpo}|")
        linhas_out.append("-" * (largura + 2))
        return "\n".join(linhas_out)
    def __str__(self):
        pts = " -> ".join(f"({p[0]:.1f},{p[1]:.1f})" for p in self.vertices)
        return f"{self.chave} [Perímetro={self.perimetro():.2f}]: {pts}"
        
class EditorGeometrico:
    def __init__(self):
        self.figuras = ListaEncadeadaDupla()

    def criarFigura(self, nome, pontos, fechada=True):
        fig = FiguraPlana(nome, pontos, fechada)
        self.figuras.insereNoFim(fig)
        return fig

    def figura(self, nome):
        fig = self.figuras.consulta(nome)
        if fig is None:
            raise KeyError(f"Figura '{nome}' não encontrada.")
        return fig

    def removerFigura(self, nome):
        return self.figuras.deleta(nome)

    def editarVertice(self, nome, pos, x, y):
        self.figura(nome).editarVertice(pos, x, y)

    def transladar(self, nome, xv, yv, inicio=1, fim=None):
        self.figura(nome).transladar(xv, yv, inicio, fim)

    def escalar(self, nome, fator, inicio=1, fim=None):
        self.figura(nome).escalar(fator, inicio, fim)

    def concatenar(self, nome1, aresta1, nome2, aresta2):
        fig1 = self.figura(nome1)
        fig2 = self.figura(nome2)
        antes_fig2 = {(round(p[0], 2), round(p[1], 2)) for p in fig2.vertices}

        print(fig1.renderAscii(f"Antes - {nome1}", cor="azul"))
        print(fig2.renderAscii(f"Antes - {nome2}", cor="ciano"))

        fig1.concatenarFigura(aresta1, fig2, aresta2)
        self.removerFigura(nome2)

        print(
            fig1.renderAscii(
                f"Depois - {nome1} (amarelo 'O' = vértices vindos de {nome2})",
                cor="verde",
                destaques=antes_fig2,
            )
        )
def testa_edicao_figuras():
    ed = EditorGeometrico()
    ed.criarFigura("Q1", [(0, 0), (2, 0), (2, 2), (0, 2)])
    ed.criarFigura("Q2", [(3, 0), (5, 0), (5, 2), (3, 2)])

    # 1. Ponto individual
    ed.editarVertice("Q1", 1, 1, 1)
    assert tuple(ed.figura("Q1").vertices[1]) == (1.0, 1.0)
    ed.editarVertice("Q1", 1, 0, 0)  # restaura (0, 0)

    # 2. Subsequência (vértices 3 e 4 deslocados em +1 no X)
    ed.transladar("Q1", 1.0, 0.0, inicio=3, fim=4)
    assert tuple(ed.figura("Q1").vertices[2]) == (2.0, 0.0)
    assert tuple(ed.figura("Q1").vertices[3]) == (3.0, 2.0)
    assert tuple(ed.figura("Q1").vertices[4]) == (1.0, 2.0)

    # 3. Escala da figura inteira (fator 2 dobra o perímetro)
    ed.criarFigura("Unit", [(0, 0), (1, 0), (1, 1), (0, 1)])
    per_antes = ed.figura("Unit").perimetro()
    ed.escalar("Unit", 2.0)
    assert abs(ed.figura("Unit").perimetro() - per_antes * 2.0) < 1e-6

    # 4. Concatenação e circularidade
    ed.concatenar("Q1", 2, "Q2", 4)
    q1 = ed.figura("Q1")
    assert len(q1.vertices) == 8
    assert q1.vertices.fim.prox is q1.vertices.inicio
    assert q1.vertices.inicio.ant is q1.vertices.fim
    try:
        ed.figura("Q2")
        assert False, "Q2 deveria ter sido removida após concatenar"
    except KeyError:
        pass

# 5. Visualização 2D em texto
    desenho = q1.renderAscii("Teste 2D", cor="nenhuma")
    assert isinstance(desenho, str) and "--- Teste 2D ---" in desenho
# ==============================================================================
# 7. APLICAÇÃO 3: FILA DO BANDEJÃO
# Usa FilaSimples (FIFO) onde cada nó guarda um objeto Pedido.
# ==============================================================================
class Pedido:
    """Dado armazenado em cada nó da FilaSimples do bandejão."""

    def __init__(self, dre, nome, retirada_min):
        self.chave = str(dre).strip()
        self.nome = str(nome).strip()
        self.retirada = float(retirada_min)  # Horário previsto em minutos desde 00:00

    @staticmethod
    def _formatar_hora(minutos):
        total_min = int(round(minutos)) % (24 * 60)
        h, m = divmod(total_min, 60)
        return f"{h:02d}:{m:02d}"

    def contador_texto(self, hora_atual):
        restantes = max(0.0, self.retirada - hora_atual)
        return (
            f"[{self.chave} - {self.nome}] "
            f"Hora atual: {self._formatar_hora(hora_atual)} | "
            f"Retirada: {self._formatar_hora(self.retirada)} | "
            f"Restam: {restantes:.1f} min"
        )

    def __str__(self):
        return (
            f"[{self.chave} - {self.nome} | "
            f"Retirada: {self._formatar_hora(self.retirada)}]"
        )


class SistemaBandejao:
    """Gerencia a fila de pedidos do bandejão usando FilaSimples (FIFO)."""

    def __init__(self, tempoMedio=2.0, horaAtual=720.0):
        if tempoMedio <= 0:
            raise ValueError("O tempo médio de atendimento deve ser maior que zero.")
        self.fila = FilaSimples()
        self.tempoMedio = float(tempoMedio)  # Minutos por usuário
        self.horaAtual = float(horaAtual)    # Ex.: 720.0 = 12:00

    def _buscar_posicao_e_no(self, dre):
        """Retorna (posicao_base_1, no) para o DRE informado ou (None, None)."""
        alvo = str(dre).strip()
        pos = 1
        aux = self.fila.inicio
        while aux is not None:
            if aux.dado.chave == alvo:
                return pos, aux
            pos += 1
            aux = aux.prox
        return None, None

    def consultar_espera_previa(self):
        """
        Item 3: Estimativa antes de entrar na fila, baseada no tamanho atual
        da fila e no tempo médio de atendimento.
        """
        espera_min = len(self.fila) * self.tempoMedio
        retirada_estimada = self.horaAtual + espera_min + self.tempoMedio
        return {
            "tamanho_fila": len(self.fila),
            "tempo_espera_min": espera_min,
            "hora_atual": Pedido._formatar_hora(self.horaAtual),
            "hora_retirada_estimada": Pedido._formatar_hora(retirada_estimada),
        }

    def entrar(self, dre, nome):
        """
        Item 4: Enfileira o usuário no fim da fila (FIFO) e define o horário
        previsto de retirada com base na posição na fila e no tempo médio.
        """
        dre_limpo = str(dre).strip()
        pos_existente, _ = self._buscar_posicao_e_no(dre_limpo)
        if pos_existente is not None:
            raise ValueError(f"Usuário com DRE '{dre_limpo}' já está na fila.")

        espera_atual = len(self.fila) * self.tempoMedio
        retirada_prevista = self.horaAtual + espera_atual + self.tempoMedio
        pedido = Pedido(dre_limpo, nome, retirada_prevista)
        self.fila.enfileirar(pedido)
        return pedido

    def contador_regressivo(self, dre):
        """
        Item 4: Retorna o estado do contador regressivo do usuário na fila:
        minutos restantes, hora atual e hora para retirada do prato.
        """
        pos, no = self._buscar_posicao_e_no(dre)
        if no is None:
            raise KeyError(f"Usuário com DRE '{dre}' não está na fila.")

        pedido = no.dado
        minutos_restantes = max(0.0, pedido.retirada - self.horaAtual)
        return {
            "dre": pedido.chave,
            "nome": pedido.nome,
            "posicao": pos,
            "minutos_restantes": round(minutos_restantes, 2),
            "hora_atual": Pedido._formatar_hora(self.horaAtual),
            "hora_retirada": Pedido._formatar_hora(pedido.retirada),
        }

    def _ajustar_a_partir_da_posicao(self, delta_min, pos_inicial=1):
        """Percorre os nós a partir de pos_inicial (base 1) em O(n) e ajusta retirada."""
        if delta_min == 0:
            return
        idx = 1
        aux = self.fila.inicio
        while aux is not None:
            if idx >= pos_inicial:
                aux.dado.retirada += delta_min
            idx += 1
            aux = aux.prox

    def desistir(self, dre):
        """
        Item 5: Remove o usuário da fila e atualiza o contador de tempo
        de todos os usuários que estavam após a posição removida.
        """
        pos, _ = self._buscar_posicao_e_no(dre)
        if pos is None:
            raise KeyError(f"Usuário com DRE '{dre}' não está na fila.")

        removido = self.fila.deleta(str(dre).strip())
        # Quem estava após a posição deletada agora ocupa uma posição à frente
        # e ganha 'tempoMedio' minutos de antecipação.
        self._ajustar_a_partir_da_posicao(-self.tempoMedio, pos_inicial=pos)
        return removido

    def registrar_entrega(self, hora_real_entrega, faltou=False):
        """
        Itens 6a e 6b:
        - faltou=True (6b): usuário não apareceu; o próximo entra no lugar e os
          demais têm o tempo de espera reduzido em tempoMedio.
        - faltou=False (6a): compara hora_real_entrega com o horário previsto
          de retirada do primeiro pedido e ajusta a fila para mais (atraso) ou
          para menos (adiantamento).
        """
        if self.fila.estaVazia():
            raise IndexError("Fila vazia (Underflow): não há pedidos para atender.")

        pedido_atual = self.fila.desenfileirar()

        if faltou:
            self.horaAtual += self.tempoMedio
            self._ajustar_a_partir_da_posicao(-self.tempoMedio, pos_inicial=1)
            return {
                "pedido": pedido_atual,
                "status": "faltou",
                "diferenca_min": -self.tempoMedio,
                "hora_atual": Pedido._formatar_hora(self.horaAtual),
            }

        hora_real = float(hora_real_entrega)
        diferenca = hora_real - pedido_atual.retirada
        self.horaAtual = hora_real

        # Atualiza os demais pedidos na fila de acordo com o atraso (> 0) ou adiantamento (< 0)
        if diferenca != 0:
            self._ajustar_a_partir_da_posicao(diferenca, pos_inicial=1)

        return {
            "pedido": pedido_atual,
            "status": "atraso" if diferenca > 0 else ("adiantamento" if diferenca < 0 else "no_horario"),
            "diferenca_min": round(diferenca, 2),
            "hora_atual": Pedido._formatar_hora(self.horaAtual),
        }

    def exibir_contadores(self):
        """Exibe o contador regressivo de todos os usuários atualmente na fila."""
        if self.fila.estaVazia():
            print("Fila vazia no momento.")
            return
        pos = 1
        for pedido in self.fila:
            print(f"  {pos}º -> {pedido.contador_texto(self.horaAtual)}")
            pos += 1
# ==============================================================================
# 8. TESTE VISUAL DIRETO
# ==============================================================================
if __name__ == "__main__":
    
    print("=== 1. ÍNDICE INVERTIDO ===")
    
   # with open("texto.txt", "w", encoding="utf-8") as f:
    #    f.write("Estrutura de dados em Python.\nPython usa listas encadeadas.")
    #idx = IndiceInvertido()
    #idx.indexarArquivo("texto.txt")
    #print(idx.buscar("python"))
    "REFATORAÇÃO: LOOP PARA VERIFICAR SE ARQUIVO FOI CRIADO"
    caminho_txt = "texto.txt"

    # Verifica se o arquivo já existe sem usar 'import os':
    try:
        # Tenta abrir apenas para leitura; se existir, não altera nada
        with open(caminho_txt, "r", encoding="utf-8"):
            pass
    except FileNotFoundError:
        # Só entra aqui se o arquivo NÃO existir: cria o texto padrão inicial
        with open(caminho_txt, "w", encoding="utf-8") as f:
            f.write("Estrutura de dados em Python.\nPython usa listas encadeadas.")

    # Lê e indexa o que estiver dentro do arquivo (seja o criado agora ou o editado por você)
    indice = IndiceInvertido()
    indice.indexarArquivo(caminho_txt)
    indice.exibirIndice()
    
    print("\n=== 2. EDITOR GEOMÉTRICO ===")
    
    ed = EditorGeometrico()
    q1 = ed.criarFigura("Quad1", [(0, 0), (2, 0), (2, 2), (0, 2)])
    q2 = ed.criarFigura("Quad2", [(3, 0), (5, 0), (5, 2), (3, 2)])
    # Guarda os vértices de Quad2 antes de concatenar para destacar em amarelo ('O')
    vertices_q2 = {(round(p[0], 2), round(p[1], 2)) for p in q2.vertices}

    print(q1.renderAscii("Quad1 antes", cor="azul"))
    print(q2.renderAscii("Quad2 antes", cor="ciano"))

    q1.concatenarFigura(2, q2, 4)
    print("Concatenação (8 vértices):", q1)
    print(
        q1.renderAscii(
            "Quad1 após concatenação ('O' = de Quad2)",
            cor="verde",
            destaques=vertices_q2,
        )
    )

    q3 = ed.criarFigura("QuadSweep", [(0, 0), (2, 0), (2, 2), (0, 2)])
    print(q3.renderAscii("QuadSweep antes", cor="azul"))
    q3.sweepLado(2, [(2, 0), (4, 2), (6, 0)])
    print("Sweep:", q3)
    print(q3.renderAscii("QuadSweep após sweep", cor="verde"))
    
    print("\n=== 3. FILA DO BANDEJÃO ===")
    
    band = SistemaBandejao(tempoMedio=3.0, horaAtual=720.0)  # 12:00, 3 min/pessoa
    
    # 3. Consulta prévia antes de entrar
    print("Prévia:", band.consultar_espera_previa())
    
    # 4. Entrada e contador regressivo
    band.entrar("101", "Ana")
    band.entrar("102", "Bruno")
    band.entrar("103", "Carla")
    print("Contador Bruno:", band.contador_regressivo("102"))
    
    # 5. Desistência de Ana (1º) -> Bruno e Carla são atualizados
    band.desistir("101")
    print("Após Ana desistir:")
    band.exibir_contadores()
    
    # 6b. Próximo usuário faltou -> antecipação para quem ficou na fila
    band.registrar_entrega(hora_real_entrega=band.horaAtual, faltou=True)
    print("Após falta:")
    band.exibir_contadores()
    
    # 6a. Atraso ou adiantamento na entrega real (ex.: entrega ocorreu 4 min após o previsto)
    pedido_restante = band.fila.frente()
    band.registrar_entrega(hora_real_entrega=pedido_restante.retirada + 4.0, faltou=False)
    print("Hora atual após atraso de 4 min:", Pedido._formatar_hora(band.horaAtual))
