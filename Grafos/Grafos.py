"""
Tarefa 10 - Grafos, Dígrafos, Multigrafos e Hipergrafos (MAE014 / UFRJ)
Versão refinada a partir de testegrafos.py (corrigida: 12.5 km, finais do autômato configuráveis, benchmark ampliado).

Organização do arquivo:
  1. Nó e Aresta (dados básicos)
  2. Formas de Armazenamento (lista de arestas, lista de adjacência,
     matriz de adjacência, matriz de incidência)
  3. Classes de grafos: Grafo, Digrafo, Multigrafo e Hipergrafo
  4. Algoritmos: BFS, DFS, Dijkstra
  5. Aplicações: Rede de amigos, Mapa de ruas, Autômato, MER
  6. Benchmark Comparando os armazenamentos
  7. Desenho: Representação gráfica do que foi produzido
"""
from abc import ABC, abstractmethod
from collections import deque
import heapq
import random
import time
import tracemalloc


# ======================================================================
# 1. DADOS BÁSICOS
# ======================================================================
class No:
    """Vértice: chave + referência ao dado (label) + flag 'final' (autômato)."""
    __slots__ = ("chave", "dado", "final")

    def __init__(self, chave, dado=None, final=False):
        self.chave = chave
        self.dado = dado
        self.final = final


class Aresta:
    """Aresta com peso (mapa de ruas) e rótulo (autômato)."""
    __slots__ = ("origem", "destino", "peso", "rotulo")

    def __init__(self, origem, destino, peso=1, rotulo=None):
        self.origem = origem
        self.destino = destino
        self.peso = peso
        self.rotulo = rotulo


# ======================================================================
# 2. ARMAZENAMENTOS (grafos comuns)
# Todos oferecem a mesma interface:
#   adicionar_vertice(chave), adicionar_aresta(Aresta),
#   vizinhos(chave) -> lista de (destino, peso, rotulo), arestas()
# ======================================================================
class Armazenamento(ABC):
    def __init__(self, direcionado):
        self.direcionado = direcionado

    @abstractmethod
    def adicionar_vertice(self, chave): ...

    @abstractmethod
    def adicionar_aresta(self, a): ...

    @abstractmethod
    def vizinhos(self, chave): ...

    @abstractmethod
    def arestas(self): ...


class ListaArestas(Armazenamento):
    """Só uma lista de arestas. Espaço O(V+E); vizinhos(u) custa O(E)."""

    def __init__(self, direcionado):
        super().__init__(direcionado)
        self._vertices = []
        self._e = []

    def adicionar_vertice(self, chave):
        self._vertices.append(chave)

    def adicionar_aresta(self, a):
        self._e.append(a)

    def vizinhos(self, c):
        res = []
        for a in self._e:
            if a.origem == c:
                res.append((a.destino, a.peso, a.rotulo))
            elif not self.direcionado and a.destino == c:
                res.append((a.origem, a.peso, a.rotulo))
        return res

    def arestas(self):
        return list(self._e)


class ListaAdjacencia(Armazenamento):
    """dict: vértice -> lista de vizinhos. Espaço O(V+E); vizinhos(u) = O(grau)."""

    def __init__(self, direcionado):
        super().__init__(direcionado)
        self._adj = {}
        self._e = []

    def adicionar_vertice(self, chave):
        self._adj[chave] = []

    def adicionar_aresta(self, a):
        self._e.append(a)
        self._adj[a.origem].append((a.destino, a.peso, a.rotulo))
        if not self.direcionado and a.origem != a.destino:
            self._adj[a.destino].append((a.origem, a.peso, a.rotulo))

    def vizinhos(self, c):
        return self._adj[c]

    def arestas(self):
        return list(self._e)


class MatrizAdjacencia(Armazenamento):
    """
    Matriz VxV. Cada célula é None ou uma LISTA de (peso, rótulo): permite
    arestas paralelas (multigrafo). Espaço O(V²); vizinhos(u) = O(V).
    """

    def __init__(self, direcionado):
        super().__init__(direcionado)
        self._chaves = []
        self._idx = {}
        self._m = []

    def adicionar_vertice(self, chave):
        self._idx[chave] = len(self._chaves)
        self._chaves.append(chave)
        for linha in self._m:
            linha.append(None)
        self._m.append([None] * len(self._chaves))

    def _celula(self, i, j, peso, rotulo):
        if self._m[i][j] is None:
            self._m[i][j] = []
        self._m[i][j].append((peso, rotulo))

    def adicionar_aresta(self, a):
        i, j = self._idx[a.origem], self._idx[a.destino]
        self._celula(i, j, a.peso, a.rotulo)
        if not self.direcionado and i != j:
            self._celula(j, i, a.peso, a.rotulo)

    def vizinhos(self, c):
        i = self._idx[c]
        res = []
        for j, cel in enumerate(self._m[i]):
            if cel:
                for peso, rot in cel:
                    res.append((self._chaves[j], peso, rot))
        return res

    def arestas(self):
        res = []
        for i, linha in enumerate(self._m):
            for j, cel in enumerate(linha):
                if cel and (self.direcionado or i <= j):
                    for peso, rot in cel:
                        res.append(Aresta(self._chaves[i], self._chaves[j], peso, rot))
        return res


class MatrizIncidencia(Armazenamento):
    """
    Matriz V x E (linha = vértice, coluna = aresta).
    Dirigido: -1 na origem, +1 no destino; laço = 2.
    Não dirigido: 1 nas pontas; laço = 2.
    Espaço O(V*E); vizinhos(u) = O(E).
    """

    def __init__(self, direcionado):
        super().__init__(direcionado)
        self._chaves = []
        self._idx = {}
        self._m = []
        self._cols = []

    def adicionar_vertice(self, chave):
        self._idx[chave] = len(self._chaves)
        self._chaves.append(chave)
        self._m.append([0] * len(self._cols))

    def adicionar_aresta(self, a):
        for linha in self._m:
            linha.append(0)
        i, j = self._idx[a.origem], self._idx[a.destino]
        if i == j:
            self._m[i][-1] = 2
        elif self.direcionado:
            self._m[i][-1], self._m[j][-1] = -1, 1
        else:
            self._m[i][-1] = self._m[j][-1] = 1
        self._cols.append(a)

    def vizinhos(self, c):
        i = self._idx[c]
        res = []
        for k, v in enumerate(self._m[i]):
            if v == 0:
                continue
            a = self._cols[k]
            if self.direcionado:
                if v == -1 or v == 2:
                    res.append((a.destino, a.peso, a.rotulo))
            else:
                outro = a.destino if a.origem == c else a.origem
                res.append((outro, a.peso, a.rotulo))
        return res

    def arestas(self):
        return list(self._cols)


ARMAZENAMENTOS = {
    "lista_arestas": ListaArestas,
    "lista_adjacencia": ListaAdjacencia,
    "matriz_adjacencia": MatrizAdjacencia,
    "matriz_incidencia": MatrizIncidencia,
}


# ======================================================================
# 3. CLASSES DE GRAFOS
# ======================================================================
class GrafoBase:
    """Guarda os nós e delega a estrutura de relações ao armazenamento."""

    def __init__(self, armazenamento, direcionado, multi, laco):
        if armazenamento not in ARMAZENAMENTOS:
            raise ValueError(f"Armazenamento inválido: {armazenamento!r}")
        self.nos = {}
        self.direcionado = direcionado
        self.multi = multi
        self.laco = laco
        self.arm = ARMAZENAMENTOS[armazenamento](direcionado)

    def adicionar_no(self, chave, dado=None, final=False):
        if chave in self.nos:
            raise ValueError(f"Nó {chave!r} já existe")
        self.nos[chave] = No(chave, dado, final)
        self.arm.adicionar_vertice(chave)

    def _existe_aresta_simples(self, o, d):
        # Nos 4 armazenamentos, vizinhos() já é simétrico em grafos não
        # dirigidos; basta consultar a vizinhança de 'o'.
        return any(v == d for v, _, _ in self.arm.vizinhos(o))

    def adicionar_aresta(self, o, d, peso=1, rotulo=None):
        if o not in self.nos or d not in self.nos:
            raise KeyError("Nó inexistente")
        if o == d and not self.laco:
            raise ValueError("Este tipo de grafo não aceita laços")
        if not self.multi and self._existe_aresta_simples(o, d):
            raise ValueError(f"Aresta {o}-{d} repetida (grafo não é multigrafo)")
        self.arm.adicionar_aresta(Aresta(o, d, peso, rotulo))

    def vizinhos(self, chave):
        if chave not in self.nos:
            raise KeyError(f"Nó {chave!r} não encontrado")
        return self.arm.vizinhos(chave)

    def para_dot(self, nome="G"):
        """Texto Graphviz (DOT) para apresentação gráfica."""
        tipo, seta = ("digraph", "->") if self.direcionado else ("graph", "--")
        linhas = [f"{tipo} {nome} {{"]
        for c, n in self.nos.items():
            forma = "doublecircle" if n.final else "ellipse"
            linhas.append(f'  "{c}" [label="{n.dado or c}", shape={forma}];')
        for a in self.arm.arestas():
            lab = a.rotulo if a.rotulo is not None else a.peso
            linhas.append(f'  "{a.origem}" {seta} "{a.destino}" [label="{lab}"];')
        linhas.append("}")
        return "\n".join(linhas)


class Grafo(GrafoBase):
    """Grafo geral G(V,E): não dirigido, simples, sem laços."""

    def __init__(self, armazenamento="lista_adjacencia"):
        super().__init__(armazenamento, direcionado=False, multi=False, laco=False)


class Digrafo(GrafoBase):
    """Dígrafo D(V,E): arestas orientadas, sem paralelas e sem laços."""

    def __init__(self, armazenamento="lista_adjacencia"):
        super().__init__(armazenamento, direcionado=True, multi=False, laco=False)


class Multigrafo(GrafoBase):
    """Multigrafo M(V,E): aceita arestas paralelas e laços."""

    def __init__(self, armazenamento="lista_adjacencia", direcionado=True):
        super().__init__(armazenamento, direcionado=direcionado, multi=True, laco=True)


# ----------------------------- Hipergrafo -----------------------------
class _HListaArestas:
    def __init__(self):
        self.he = {}

    def adicionar_vertice(self, c):
        pass

    def adicionar_hiperaresta(self, nome, membros):
        self.he[nome] = list(membros)

    def incidentes(self, c):
        return [n for n, m in self.he.items() if c in m]

    def membros(self, nome):
        return self.he[nome]


class _HListaIncidencia(_HListaArestas):
    def __init__(self):
        super().__init__()
        self.inc = {}

    def adicionar_vertice(self, c):
        self.inc[c] = []

    def adicionar_hiperaresta(self, nome, membros):
        super().adicionar_hiperaresta(nome, membros)
        for c in set(membros):
            self.inc[c].append(nome)

    def incidentes(self, c):
        return self.inc[c]


class _HMatrizIncidencia:
    def __init__(self):
        self.idx, self.cols, self.nomes, self.m = {}, [], [], []

    def adicionar_vertice(self, c):
        self.idx[c] = len(self.m)
        self.m.append([0] * len(self.nomes))

    def adicionar_hiperaresta(self, nome, membros):
        self.nomes.append(nome)
        self.cols.append(list(membros))
        for linha in self.m:
            linha.append(0)
        for c in set(membros):
            self.m[self.idx[c]][-1] = 1

    def incidentes(self, c):
        return [self.nomes[k] for k, v in enumerate(self.m[self.idx[c]]) if v]

    def membros(self, nome):
        return self.cols[self.nomes.index(nome)]


class Hipergrafo:
    """H(V,E): cada hiperaresta liga um conjunto de vértices (2, 3, 4...)."""

    ARM = {
        "lista_arestas": _HListaArestas,
        "lista_incidencia": _HListaIncidencia,
        "matriz_incidencia": _HMatrizIncidencia,
    }

    def __init__(self, armazenamento="lista_incidencia"):
        if armazenamento not in self.ARM:
            raise ValueError(f"Armazenamento de hipergrafo inválido: {armazenamento!r}")
        self.nos = {}
        self.arm = self.ARM[armazenamento]()

    def adicionar_no(self, chave, dado=None):
        if chave in self.nos:
            raise ValueError(f"Nó {chave!r} já existe no hipergrafo")
        self.nos[chave] = No(chave, dado)
        self.arm.adicionar_vertice(chave)

    def adicionar_hiperaresta(self, nome, membros):
        membros_lista = list(membros)
        if len(set(membros_lista)) < 2:
            raise ValueError("Hiperaresta deve conectar ao menos 2 vértices distintos")
        for m in membros_lista:
            if m not in self.nos:
                raise KeyError(f"Vértice {m!r} inexistente no hipergrafo")
        if hasattr(self.arm, "he") and nome in self.arm.he:
            raise ValueError(f"Hiperaresta {nome!r} já existe")
        if hasattr(self.arm, "nomes") and nome in self.arm.nomes:
            raise ValueError(f"Hiperaresta {nome!r} já existe")
        self.arm.adicionar_hiperaresta(nome, membros_lista)

    def vizinhos(self, chave):
        """Vértices que dividem alguma hiperaresta com 'chave'."""
        if chave not in self.nos:
            raise KeyError(f"Nó {chave!r} não encontrado")
        vistos, res = set(), []
        for nome in self.arm.incidentes(chave):
            for v in self.arm.membros(nome):
                if v != chave and v not in vistos:
                    vistos.add(v)
                    res.append((v, 1, nome))
        return res

    def para_dot(self, nome="MER"):
        """Cada hiperaresta vira um losango ligado aos seus participantes."""
        linhas = [f"graph {nome} {{"]
        for c, n in self.nos.items():
            linhas.append(f'  "{c}" [label="{n.dado or c}", shape=box];')
        hiperarestas = self.arm.he.keys() if hasattr(self.arm, "he") else self.arm.nomes
        for h in hiperarestas:
            linhas.append(f'  "{h}" [shape=diamond];')
            for c in self.arm.membros(h):
                linhas.append(f'  "{h}" -- "{c}";')
        linhas.append("}")
        return "\n".join(linhas)


# ======================================================================
# 4. ALGORITMOS (funcionam com qualquer classe que tenha .vizinhos())
# ======================================================================
def _validar_origem(g, origem):
    if hasattr(g, "nos") and origem not in g.nos:
        raise KeyError(f"Origem {origem!r} inexistente")


def bfs(g, origem):
    """Busca em largura com FILA. Retorna (ordem visitada, dict de pais)."""
    _validar_origem(g, origem)
    pai, ordem = {origem: None}, []
    fila = deque([origem])
    while fila:
        u = fila.popleft()
        ordem.append(u)
        for v, _, _ in g.vizinhos(u):
            if v not in pai:
                pai[v] = u
                fila.append(v)
    return ordem, pai


def dfs(g, origem):
    """Busca em profundidade iterativa com PILHA."""
    _validar_origem(g, origem)
    pai, ordem = {}, []
    pilha = [(origem, None)]
    while pilha:
        u, p = pilha.pop()
        if u in pai:
            continue
        pai[u] = p
        ordem.append(u)
        for v, _, _ in reversed(g.vizinhos(u)):
            if v not in pai:
                pilha.append((v, u))
    return ordem, pai


def caminho(pai, destino):
    """Reconstrói origem -> destino a partir do dict de pais."""
    if destino not in pai:
        return None
    c = []
    while destino is not None:
        c.append(destino)
        destino = pai[destino]
    return c[::-1]


def dijkstra(g, origem):
    """Menor caminho com pesos >= 0, usando heap. Retorna (dist, pai)."""
    _validar_origem(g, origem)
    dist, pai = {origem: 0}, {origem: None}
    heap = [(0, origem)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, peso, _ in g.vizinhos(u):
            if peso < 0:
                raise ValueError("Dijkstra exige pesos não negativos")
            nd = d + peso
            if v not in dist or nd < dist[v]:
                dist[v], pai[v] = nd, u
                heapq.heappush(heap, (nd, v))
    return dist, pai


# ======================================================================
# 5. APLICAÇÕES
# ======================================================================
def app_rede_amigos(arm="lista_adjacencia"):
    g = Grafo(arm)
    for p in ["Ana", "Bruno", "Carla", "Davi", "Elisa", "Fabio", "Gil"]:
        g.adicionar_no(p)
    for a, b in [
        ("Ana", "Bruno"),
        ("Ana", "Carla"),
        ("Bruno", "Davi"),
        ("Carla", "Davi"),
        ("Davi", "Elisa"),
        ("Elisa", "Fabio"),
    ]:
        g.adicionar_aresta(a, b)
    _, pai = bfs(g, "Ana")
    return caminho(pai, "Fabio"), caminho(pai, "Gil")


def app_mapa_ruas(arm="lista_adjacencia"):
    g = Digrafo(arm)
    for l in [
        "Centro",
        "Lapa",
        "Botafogo",
        "Copacabana",
        "Ipanema",
        "Leblon",
        "Maracana",
        "Tijuca",
    ]:
        g.adicionar_no(l)
    ruas = [
        ("Centro", "Lapa", 1.5, True),
        ("Lapa", "Botafogo", 4.0, True),
        ("Botafogo", "Copacabana", 3.0, True),
        ("Copacabana", "Ipanema", 2.5, True),
        ("Ipanema", "Leblon", 1.5, True),
        ("Centro", "Maracana", 6.0, True),
        ("Maracana", "Tijuca", 2.0, True),
        ("Tijuca", "Botafogo", 7.0, False),
        ("Leblon", "Botafogo", 5.0, False),
    ]
    for a, b, km, dupla in ruas:
        g.adicionar_aresta(a, b, peso=km)
        if dupla:
            g.adicionar_aresta(b, a, peso=km)
    dist, pai = dijkstra(g, "Centro")
    return dist["Leblon"], caminho(pai, "Leblon"), g


DIGITOS = "0123456789"

# Estados finais: a tabela do enunciado marca só q8; a versão estendida também
# aceita mantissa sem expoente (q2 = "12", q5 = "3.14") e "1." (q4).
FINAIS_ENUNCIADO = frozenset({"q8"})
FINAIS_ESTENDIDO = frozenset({"q2", "q4", "q5", "q8"})


def construir_automato(arm="lista_adjacencia", finais=FINAIS_ESTENDIDO):
    """
    Multigrafo direcionado q0..q8 para ponto flutuante em notação científica.
    'finais' escolhe o conjunto de estados de aceitação:
      FINAIS_ENUNCIADO  -> só q8 (exatamente a tabela do enunciado)
      FINAIS_ESTENDIDO  -> q2, q4, q5, q8 (aceita 3.14, 12, 1.)
    """
    m = Multigrafo(arm, direcionado=True)
    estados_finais = set(finais)
    for i in range(9):
        estado = f"q{i}"
        m.adicionar_no(estado, dado=estado, final=(estado in estados_finais))

    transicoes = [
        ("q0", "q1", "+"),
        ("q0", "q1", "-"),
        ("q0", "q2", DIGITOS),
        ("q0", "q3", "."),
        ("q1", "q2", DIGITOS),
        ("q1", "q3", "."),
        ("q2", "q2", DIGITOS),
        ("q2", "q4", "."),
        ("q2", "q6", "eE"),
        ("q3", "q5", DIGITOS),
        ("q4", "q5", DIGITOS),
        ("q4", "q6", "eE"),
        ("q5", "q5", DIGITOS),
        ("q5", "q6", "eE"),
        ("q6", "q7", "+"),
        ("q6", "q7", "-"),
        ("q6", "q8", DIGITOS),
        ("q7", "q8", DIGITOS),
        ("q8", "q8", DIGITOS),
    ]
    for o, d, rot in transicoes:
        m.adicionar_aresta(o, d, rotulo=rot)
    return m


def aceita(m, cadeia, inicial="q0"):
    """Percorre o grafo caractere a caractere; sem aresta => rejeita."""
    if inicial not in m.nos:
        raise KeyError(f"Estado inicial {inicial!r} inexistente")
    estado = inicial
    for ch in cadeia:
        prox = None
        for dest, _, rot in m.vizinhos(estado):
            if rot is not None and ch in rot:
                prox = dest
                break
        if prox is None:
            return False
        estado = prox
    return m.nos[estado].final


def app_mer(arm="lista_incidencia"):
    h = Hipergrafo(arm)
    for c in ["Aluno", "Professor", "Disciplina", "Semestre", "Sala"]:
        h.adicionar_no(c)
    h.adicionar_hiperaresta("Leciona", ["Professor", "Disciplina", "Semestre"])
    h.adicionar_hiperaresta("Cursa", ["Aluno", "Disciplina", "Professor", "Semestre"])
    h.adicionar_hiperaresta("Aula_em", ["Disciplina", "Sala"])
    return h


# ======================================================================
# 6. BENCHMARK: tempo e memória por armazenamento
# ======================================================================
def _melhor_tempo(f, repeticoes=3):
    """Menor tempo entre várias execuções (reduz ruído de SO/GC)."""
    melhor = float("inf")
    for _ in range(repeticoes):
        t0 = time.perf_counter()
        f()
        melhor = min(melhor, time.perf_counter() - t0)
    return melhor


def benchmark(configs=((200, 400), (600, 1800), (200, 2000), (200, 10000)), seed=42):
    """
    Compara os 4 armazenamentos em BFS, DFS e Dijkstra para grafos
    esparsos (m ~ 2n a 3n) e denso (n=200, m=10000 de 19900 possíveis).
    A construção usa arm.adicionar_aresta direto (sem a validação de
    GrafoBase, que é O(E) por inserção em lista de arestas/matriz de incidência).
    """
    rnd = random.Random(seed)
    for n, m in configs:
        arestas = set()
        while len(arestas) < m:
            a, b = rnd.sample(range(n), 2)
            arestas.add((min(a, b), max(a, b)))
        pesos = {e: rnd.randint(1, 10) for e in arestas}
        dens = m / (n * (n - 1) / 2)
        print(f"\nBenchmark: n={n}, m={m} (densidade {dens:.1%}); menor de 3 execuções")
        print(f"{'armazenamento':<20}{'construção':>12}{'BFS':>10}{'DFS':>10}"
              f"{'Dijkstra':>11}{'memória':>11}")
        for nome in ARMAZENAMENTOS:
            tracemalloc.start()
            t0 = time.perf_counter()
            g = Grafo(nome)
            for i in range(n):
                g.adicionar_no(i)
            for (a, b) in arestas:
                g.arm.adicionar_aresta(Aresta(a, b, pesos[(a, b)]))
            t_build = time.perf_counter() - t0
            mem = tracemalloc.get_traced_memory()[0]
            tracemalloc.stop()
            t_bfs = _melhor_tempo(lambda: bfs(g, 0))
            t_dfs = _melhor_tempo(lambda: dfs(g, 0))
            t_dij = _melhor_tempo(lambda: dijkstra(g, 0))
            print(
                f"{nome:<20}{t_build * 1000:>9.1f} ms{t_bfs * 1000:>7.1f} ms"
                f"{t_dfs * 1000:>7.1f} ms{t_dij * 1000:>8.1f} ms{mem / 1024:>8.0f} KB"
            )


# ======================================================================
# 7. DESENHO (apresentação gráfica) – só precisa de: pip install matplotlib
# ======================================================================
def _rotulo_legivel(rot):
    """Encurta rótulos de autômato: '0123456789' -> '0-9', 'eE' -> 'e,E'."""
    if rot == DIGITOS:
        return "0-9"
    if rot == ".":
        return "'.'"
    if isinstance(rot, str) and len(rot) > 1:
        return ",".join(rot)
    return str(rot)


def _posicoes_circulo(chaves):
    import math
    n = max(len(chaves), 1)
    return {c: (3 * math.cos(2 * math.pi * k / n + math.pi / 2),
                3 * math.sin(2 * math.pi * k / n + math.pi / 2))
            for k, c in enumerate(chaves)}


def desenhar(g, arquivo="grafo.png", titulo=None, posicoes=None,
             mostrar_pesos=True, mostrar=False, curvas=None):
    """
    Desenha Grafo, Digrafo, Multigrafo ou Hipergrafo e grava em 'arquivo' (PNG).
      posicoes : dict chave -> (x, y); se None, os nós ficam num círculo.
                 (no hipergrafo, também aceita o nome de uma hiperaresta)
      mostrar_pesos : escreve o peso nas arestas sem rótulo (use False p/ amigos).
      mostrar : se True, também abre a janela do matplotlib.
      curvas : dict (origem, destino) -> curvatura, p/ desviar uma seta que
               atravessaria outros nós (ex.: {("Leblon", "Botafogo"): -0.3}).
    Convenções: seta = aresta dirigida; borda dupla = estado final (autômato);
    arestas paralelas viram uma só seta com rótulos juntos; losango = hiperaresta.
    """
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, Circle

    chaves = list(g.nos)
    pos = dict(posicoes) if posicoes else _posicoes_circulo(chaves)
    for c in chaves:
        if c not in pos:
            raise KeyError(f"Sem posição para o nó {c!r}")

    fig, ax = plt.subplots(figsize=(10, 7))
    ax.set_aspect("equal")
    ax.axis("off")
    if titulo:
        ax.set_title(titulo, fontsize=14, fontweight="bold")

    def meia_largura(c):  # raio aproximado (em pontos) para a seta parar na borda
        return 2.6 * len(str(g.nos[c].dado or c)) + 9

    if isinstance(g, Hipergrafo):
        nomes = g.arm.he.keys() if hasattr(g.arm, "he") else g.arm.nomes
        for h in nomes:
            membros = g.arm.membros(h)
            if h in pos:  # posição manual da hiperaresta (opcional)
                hx, hy = pos[h]
            else:  # padrão: centro dos participantes
                hx = sum(pos[m][0] for m in set(membros)) / len(set(membros))
                hy = sum(pos[m][1] for m in set(membros)) / len(set(membros))
            for m in set(membros):
                ax.plot([hx, pos[m][0]], [hy, pos[m][1]], color="#555", lw=1.3, zorder=1)
            ax.plot(hx, hy, "D", ms=15, mfc="#ffe8a3", mec="black", zorder=3)
            ax.text(hx + 0.4, hy, f"{h} ({len(set(membros))})", ha="left", va="center",
                    fontsize=9, style="italic", zorder=4,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    else:
        # agrupa arestas por par (origem, destino): paralelas viram um só traço
        grupos = {}
        for a in g.arm.arestas():
            chave = (a.origem, a.destino) if g.direcionado else tuple(
                sorted((a.origem, a.destino), key=str))
            if a.rotulo is not None:
                txt = _rotulo_legivel(a.rotulo)
            elif mostrar_pesos:
                txt = f"{a.peso:g}"
            else:
                txt = ""
            grupos.setdefault(chave, []).append(txt)
        for (o, d), textos in grupos.items():
            txt = ", ".join(t for t in textos if t)
            (x1, y1), (x2, y2) = pos[o], pos[d]
            if o == d:  # laço: círculo do lado oposto ao dos outros vizinhos
                import math
                sx = sy = 0.0
                for (p, q) in grupos:
                    outro = q if p == o else p if q == o else None
                    if outro is not None and outro != o:
                        vx, vy = pos[outro][0] - x1, pos[outro][1] - y1
                        norma = math.hypot(vx, vy) or 1.0
                        sx += vx / norma
                        sy += vy / norma
                norma = math.hypot(sx, sy)
                ux, uy = (-sx / norma, -sy / norma) if norma > 1e-6 else (0.0, 1.0)
                ax.add_patch(Circle((x1 + 0.6 * ux, y1 + 0.6 * uy), 0.3,
                                    fill=False, ec="#333", lw=1.4))
                ax.text(x1 + 1.05 * ux, y1 + 1.05 * uy, txt, ha="center", va="center",
                        fontsize=9, color="#a00")
                continue
            tem_volta = g.direcionado and (d, o) in grupos
            rad = (curvas or {}).get((o, d), 0.22 if tem_volta else 0.0)
            seta = FancyArrowPatch(
                (x1, y1), (x2, y2), arrowstyle="-|>" if g.direcionado else "-",
                mutation_scale=16, lw=1.4, color="#333",
                connectionstyle=f"arc3,rad={rad}",
                shrinkA=meia_largura(o), shrinkB=meia_largura(d), zorder=1)
            ax.add_patch(seta)
            if txt:
                t = 0.5 if rad else 0.4  # rótulo mais perto da origem evita colisões
                mx = x1 + t * (x2 - x1) + 0.5 * rad * (y2 - y1)
                my = y1 + t * (y2 - y1) - 0.5 * rad * (x2 - x1)
                ax.text(mx, my, txt, ha="center", va="center", fontsize=9, color="#a00",
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"), zorder=4)

    for c in chaves:
        n = g.nos[c]
        x, y = pos[c]
        if getattr(n, "final", False):  # borda dupla = estado de aceitação
            ax.text(x, y, str(n.dado or c), ha="center", va="center", fontsize=11,
                    color="none", zorder=2,
                    bbox=dict(boxstyle="round,pad=0.75", fc="white", ec="black", lw=1.4))
        forma = "square,pad=0.5" if isinstance(g, Hipergrafo) else "round,pad=0.5"
        ax.text(x, y, str(n.dado or c), ha="center", va="center", fontsize=11, zorder=5,
                bbox=dict(boxstyle=forma, fc="#d6e6ff", ec="black", lw=1.4))

    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    ax.set_xlim(min(xs) - 1.5, max(xs) + 1.5)
    ax.set_ylim(min(ys) - 1.5, max(ys) + 2.0)
    fig.tight_layout()
    fig.savefig(arquivo, dpi=150)
    if mostrar:
        plt.show()
    plt.close(fig)
    return arquivo


POS_MAPA = {
    "Centro": (0, 0), "Lapa": (2, -0.7), "Botafogo": (4.5, -1.2),
    "Copacabana": (7, -1.2), "Ipanema": (9.5, -1.2), "Leblon": (12, -1.2),
    "Maracana": (1.5, 2.5), "Tijuca": (4.5, 2.2),
}
CURVAS_MAPA = {("Leblon", "Botafogo"): -0.3}  # rua de mão única que contorna Copacabana/Ipanema
POS_MER = {
    "Aluno": (0, 4.5), "Professor": (-5.5, 0.5), "Semestre": (5.5, 0.5),
    "Disciplina": (0, -3.5), "Sala": (5, -4.5),
    "Cursa": (0, 1.3), "Leciona": (-1.6, -1.2), "Aula_em": (2.5, -4.0),
}
POS_AUTOMATO = {
    "q0": (0, 1), "q1": (2, 2.6), "q3": (2, -0.6), "q2": (4, 1),
    "q4": (6, 2.6), "q5": (6, -0.6), "q6": (8, 1), "q7": (10, 2.6), "q8": (10, -0.6),
}


def gerar_imagens(pasta="imagens"):
    """Desenha as 4 aplicações e grava os PNG em 'pasta'. Retorna os caminhos."""
    import os
    os.makedirs(pasta, exist_ok=True)
    g = Grafo()
    for p in ["Ana", "Bruno", "Carla", "Davi", "Elisa", "Fabio", "Gil"]:
        g.adicionar_no(p)
    for a, b in [("Ana", "Bruno"), ("Ana", "Carla"), ("Bruno", "Davi"),
                 ("Carla", "Davi"), ("Davi", "Elisa"), ("Elisa", "Fabio")]:
        g.adicionar_aresta(a, b)
    _, _, mapa = app_mapa_ruas()
    caminhos = [
        desenhar(g, os.path.join(pasta, "rede_amigos.png"),
                 "Rede de amigos (Grafo)", mostrar_pesos=False,
                 posicoes=_posicoes_circulo(
                     ["Ana", "Bruno", "Davi", "Elisa", "Fabio", "Gil", "Carla"])),
        desenhar(mapa, os.path.join(pasta, "mapa_ruas.png"),
                 "Mapa de ruas (Dígrafo, peso = km)", POS_MAPA,
                 curvas=CURVAS_MAPA),
        desenhar(construir_automato(), os.path.join(pasta, "automato.png"),
                 "Autômato de ponto flutuante (borda dupla = final)", POS_AUTOMATO),
        desenhar(app_mer(), os.path.join(pasta, "mer.png"),
                 "MER como hipergrafo (losango = relacionamento)", POS_MER),
    ]
    return caminhos


# ======================================================================
# PROGRAMA PRINCIPAL
# ======================================================================
if __name__ == "__main__":
    print("=== 1. Rede de amigos (Grafo, BFS) ===")
    for arm in ARMAZENAMENTOS:
        c1, c2 = app_rede_amigos(arm)
        assert c1 == ["Ana", "Bruno", "Davi", "Elisa", "Fabio"]
        assert c2 is None
        print(f"{arm:<18} Ana->Fabio: {' -> '.join(c1)} | Ana->Gil: {c2}")

    print("\n=== 2. Mapa de ruas (Digrafo, Dijkstra) ===")
    for arm in ARMAZENAMENTOS:
        d, c, g = app_mapa_ruas(arm)
        assert d == 12.5
        print(f"{arm:<18} Centro->Leblon: {d} km via {' -> '.join(c)}")

    print("\n=== 3. Autômato (Multigrafo direcionado) ===")
    testes = [
        ("3.14", True),
        ("-2.5e+10", True),
        (".5E3", True),
        ("1e5", True),
        ("+.e1", False),
        ("abc", False),
        ("1.", True),
        ("e5", False),
        ("12e", False),
        ("1.5e-3", True),
        ("--1", False),
        ("", False),
    ]
    testes_enunciado = {  # só q8 final: exige expoente completo
        "3.14": False, "-2.5e+10": True, ".5E3": True, "1e5": True,
        "1.": False, "1.5e-3": True, "12e": False, "": False,
    }
    for arm in ARMAZENAMENTOS:
        m = construir_automato(arm)
        res = {t: aceita(m, t) for t, _ in testes}
        for t, esperado in testes:
            assert res[t] == esperado, f"Falha em {arm} para {t!r}: {res[t]} != {esperado}"
        m0 = construir_automato(arm, finais=FINAIS_ENUNCIADO)
        for t, esperado in testes_enunciado.items():
            assert aceita(m0, t) == esperado, f"[enunciado] {arm} {t!r}"
        print(f"{arm:<18}", res)
    print("(também validado com FINAIS_ENUNCIADO = só q8)")

    print("\n=== 4. Hipergrafo (MER) em DOT ===")
    for arm in ["lista_arestas", "lista_incidencia", "matriz_incidencia"]:
        h = app_mer(arm)
        viz = [v for v, _, _ in h.vizinhos("Aluno")]
        assert viz == ["Disciplina", "Professor", "Semestre"], viz
        print(arm, "-> vizinhos de Aluno:", viz)
    print(app_mer().para_dot())
    try:
        caminhos_imagens = gerar_imagens()
        print("\nImagens geradas:", caminhos_imagens)
        
        # Bloco adicionado para fazer o display das imagens geradas
        from IPython.display import Image, display
        print("\n=== Exibindo as imagens geradas ===")
        for caminho_img in caminhos_imagens:
            print(f"\nImagem: {caminho_img}")
            display(Image(caminho_img))
            
    except ImportError:
        print("\n(Para gerar e exibir as imagens: pip install matplotlib)")

    benchmark()
