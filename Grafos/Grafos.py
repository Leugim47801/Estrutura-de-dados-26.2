"""
Tarefa 10 - Grafos, Dígrafos, Multigrafos e Hipergrafos (MAE014 / UFRJ)
Versão refinada a partir de testegrafos.py.

Organização do arquivo:
  1. Nó e Aresta (dados básicos)
  2. Formas de ARMAZENAMENTO (lista de arestas, lista de adjacência,
     matriz de adjacência, matriz de incidência)
  3. Classes de grafos: Grafo, Digrafo, Multigrafo e Hipergrafo
  4. Algoritmos: BFS, DFS, Dijkstra
  5. Aplicações: rede de amigos, mapa de ruas, autômato, MER
  6. Benchmark comparando os armazenamentos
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
        if any(v == d for v, _, _ in self.arm.vizinhos(o)):
            return True
        if not self.direcionado and any(v == o for v, _, _ in self.arm.vizinhos(d)):
            return True
        return False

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


def construir_automato(arm="lista_adjacencia"):
    """
    Multigrafo direcionado q0..q8 para ponto flutuante em notação científica.
    Mantém o conjunto de estados finais configurado para aceitar números válidos
    com parte inteira/fracionária e expoente (ex.: 3.14, -2.5e+10, .5E3).
    """
    m = Multigrafo(arm, direcionado=True)
    estados_finais = {"q2", "q5", "q8"}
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
def benchmark(n=300, m=1500, seed=42):
    rnd = random.Random(seed)
    arestas = set()
    while len(arestas) < m:
        a, b = rnd.sample(range(n), 2)
        arestas.add((min(a, b), max(a, b)))
    print(f"\nBenchmark: Grafo aleatório n={n}, m={m}")
    print(f"{'armazenamento':<20}{'construção':>12}{'BFS':>10}{'DFS':>10}{'memória':>12}")
    for nome in ARMAZENAMENTOS:
        tracemalloc.start()
        t0 = time.perf_counter()
        g = Grafo(nome)
        for i in range(n):
            g.adicionar_no(i)
        for a, b in arestas:
            g.arm.adicionar_aresta(Aresta(a, b))
        t_build = time.perf_counter() - t0
        mem = tracemalloc.get_traced_memory()[0]
        tracemalloc.stop()

        t0 = time.perf_counter()
        bfs(g, 0)
        t_bfs = time.perf_counter() - t0

        t0 = time.perf_counter()
        dfs(g, 0)
        t_dfs = time.perf_counter() - t0

        print(
            f"{nome:<20}{t_build * 1000:>9.1f} ms{t_bfs * 1000:>7.1f} ms"
            f"{t_dfs * 1000:>7.1f} ms{mem / 1024:>9.0f} KB"
        )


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
        assert d == 11.5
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
    for arm in ARMAZENAMENTOS:
        m = construir_automato(arm)
        res = {t: aceita(m, t) for t, _ in testes}
        for t, esperado in testes:
            assert res[t] == esperado, f"Falha em {arm} para {t!r}: {res[t]} != {esperado}"
        print(f"{arm:<18}", res)

    print("\n=== 4. Hipergrafo (MER) em DOT ===")
    for arm in ["lista_arestas", "lista_incidencia", "matriz_incidencia"]:
        h = app_mer(arm)
        print(arm, "-> vizinhos de Aluno:", [v for v, _, _ in h.vizinhos("Aluno")])
    print(app_mer().para_dot())

    benchmark()
