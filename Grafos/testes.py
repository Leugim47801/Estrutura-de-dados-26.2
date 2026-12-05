"""
Testes automatizados (unittest) da Tarefa 10 - Grafos, Dígrafos,
Multigrafos e Hipergrafos.

Como rodar (com Grafos.py na mesma pasta):
    python -m unittest -v test_grafos.py

Obs.: o arquivo de código precisa se chamar Grafos.py.
"""
import unittest

from Grafos import (
    ARMAZENAMENTOS,
    FINAIS_ENUNCIADO,
    FINAIS_ESTENDIDO,
    Digrafo,
    Grafo,
    Hipergrafo,
    Multigrafo,
    app_mapa_ruas,
    app_mer,
    app_rede_amigos,
    aceita,
    bfs,
    caminho,
    construir_automato,
    dfs,
    dijkstra,
)

ARM_HIPER = ["lista_arestas", "lista_incidencia", "matriz_incidencia"]


# ----------------------------------------------------------------------
# Módulo I: GrafoBase, Grafo, Digrafo, Multigrafo
# ----------------------------------------------------------------------
class TestGrafoBase(unittest.TestCase):
    def test_regras_grafo_simples_digrafo_e_multigrafo(self):
        for arm in ARMAZENAMENTOS:
            with self.subTest(arm=arm, tipo="Grafo"):
                g = Grafo(arm)
                g.adicionar_no("A")
                g.adicionar_no("B")
                g.adicionar_aresta("A", "B")
                with self.assertRaises(ValueError):
                    g.adicionar_aresta("A", "A")  # laço
                with self.assertRaises(ValueError):
                    g.adicionar_aresta("A", "B")  # repetida
                with self.assertRaises(ValueError):
                    g.adicionar_aresta("B", "A")  # repetida (não dirigido)

            with self.subTest(arm=arm, tipo="Digrafo"):
                d = Digrafo(arm)
                d.adicionar_no("X")
                d.adicionar_no("Y")
                d.adicionar_aresta("X", "Y")
                d.adicionar_aresta("Y", "X")  # orientação oposta é permitida
                with self.assertRaises(ValueError):
                    d.adicionar_aresta("X", "X")  # laço
                with self.assertRaises(ValueError):
                    d.adicionar_aresta("X", "Y")  # repetida

            with self.subTest(arm=arm, tipo="Multigrafo"):
                m = Multigrafo(arm)
                m.adicionar_no("q0")
                m.adicionar_no("q1")
                m.adicionar_aresta("q0", "q1", rotulo="+")
                m.adicionar_aresta("q0", "q1", rotulo="-")  # paralela
                m.adicionar_aresta("q0", "q0", rotulo="0")  # laço
                viz = m.vizinhos("q0")
                self.assertEqual(len(viz), 3)
                self.assertEqual(sorted(r for _, _, r in viz), ["+", "-", "0"])

    def test_armazenamento_invalido(self):
        for classe in (Grafo, Digrafo, Multigrafo):
            with self.subTest(classe=classe.__name__):
                with self.assertRaises(ValueError):
                    classe("invalido")
        with self.assertRaises(ValueError):
            Hipergrafo("invalido")

    def test_vizinhos_de_no_inexistente(self):
        for arm in ARMAZENAMENTOS:
            with self.subTest(arm=arm):
                g = Grafo(arm)
                g.adicionar_no("A")
                with self.assertRaises(KeyError):
                    g.vizinhos("Z")

    def test_no_duplicado_e_aresta_com_no_inexistente(self):
        for arm in ARMAZENAMENTOS:
            with self.subTest(arm=arm):
                g = Grafo(arm)
                g.adicionar_no("A")
                with self.assertRaises(ValueError):
                    g.adicionar_no("A")
                with self.assertRaises(KeyError):
                    g.adicionar_aresta("A", "Z")
                with self.assertRaises(KeyError):
                    g.adicionar_aresta("Z", "A")

    def test_vizinhos_simetrico_em_nao_dirigido(self):
        """Justifica a remoção da checagem redundante em _existe_aresta_simples."""
        for arm in ARMAZENAMENTOS:
            with self.subTest(arm=arm):
                g = Grafo(arm)
                for c in "ABC":
                    g.adicionar_no(c)
                g.adicionar_aresta("A", "B", peso=3)
                g.adicionar_aresta("C", "A", peso=5)
                self.assertEqual({v for v, _, _ in g.vizinhos("A")}, {"B", "C"})
                self.assertEqual([(v, p) for v, p, _ in g.vizinhos("B")], [("A", 3)])
                self.assertEqual([(v, p) for v, p, _ in g.vizinhos("C")], [("A", 5)])

    def test_digrafo_vizinhos_respeita_direcao(self):
        for arm in ARMAZENAMENTOS:
            with self.subTest(arm=arm):
                d = Digrafo(arm)
                d.adicionar_no("X")
                d.adicionar_no("Y")
                d.adicionar_aresta("X", "Y")
                self.assertEqual([v for v, _, _ in d.vizinhos("X")], ["Y"])
                self.assertEqual(d.vizinhos("Y"), [])


# ----------------------------------------------------------------------
# Módulo II: Hipergrafo
# ----------------------------------------------------------------------
class TestHipergrafo(unittest.TestCase):
    def _h(self, arm):
        h = Hipergrafo(arm)
        for c in ["Aluno", "Professor", "Disciplina", "Sala"]:
            h.adicionar_no(c)
        return h

    def test_validacoes_hipergrafo(self):
        for arm in ARM_HIPER:
            with self.subTest(arm=arm):
                h = self._h(arm)
                with self.assertRaises(ValueError):  # nó duplicado
                    h.adicionar_no("Aluno")
                with self.assertRaises(ValueError):  # 1 vértice
                    h.adicionar_hiperaresta("H1", ["Aluno"])
                with self.assertRaises(ValueError):  # vazio
                    h.adicionar_hiperaresta("H1", [])
                with self.assertRaises(ValueError):  # 1 vértice distinto (repetido)
                    h.adicionar_hiperaresta("H1", ["Aluno", "Aluno"])
                with self.assertRaises(KeyError):  # vértice inexistente
                    h.adicionar_hiperaresta("H1", ["Aluno", "Inexistente"])
                h.adicionar_hiperaresta("H1", ["Aluno", "Sala"])
                with self.assertRaises(ValueError):  # nome repetido
                    h.adicionar_hiperaresta("H1", ["Professor", "Sala"])
                with self.assertRaises(KeyError):  # vizinhos de nó inexistente
                    h.vizinhos("Inexistente")

    def test_hiperaresta_invalida_nao_deixa_rastro(self):
        for arm in ARM_HIPER:
            with self.subTest(arm=arm):
                h = self._h(arm)
                with self.assertRaises(KeyError):
                    h.adicionar_hiperaresta("H1", ["Aluno", "Inexistente"])
                self.assertEqual(h.vizinhos("Aluno"), [])
                h.adicionar_hiperaresta("H1", ["Aluno", "Sala"])  # nome ainda livre
                self.assertEqual([v for v, _, _ in h.vizinhos("Aluno")], ["Sala"])

    def test_membros_repetidos_nao_duplicam_incidencia(self):
        for arm in ARM_HIPER:
            with self.subTest(arm=arm):
                h = self._h(arm)
                h.adicionar_hiperaresta("H", ["Aluno", "Aluno", "Sala"])
                self.assertEqual(h.arm.incidentes("Aluno"), ["H"])
                self.assertEqual(h.vizinhos("Aluno"), [("Sala", 1, "H")])

    def test_mer_consistente_entre_armazenamentos(self):
        dots = []
        for arm in ARM_HIPER:
            with self.subTest(arm=arm):
                h = app_mer(arm)
                viz = [v for v, _, _ in h.vizinhos("Aluno")]
                self.assertEqual(viz, ["Disciplina", "Professor", "Semestre"])
                # Sala só se relaciona com Disciplina (Aula_em)
                self.assertEqual([v for v, _, _ in h.vizinhos("Sala")], ["Disciplina"])
                dot = h.para_dot()
                for rel in ("Leciona", "Cursa", "Aula_em"):
                    self.assertIn(f'"{rel}" [shape=diamond];', dot)
                dots.append(dot)
        self.assertEqual(dots[0], dots[1])
        self.assertEqual(dots[1], dots[2])


# ----------------------------------------------------------------------
# Módulo III: algoritmos, autômato e aplicações
# ----------------------------------------------------------------------
class TestAlgoritmosEAplicacoes(unittest.TestCase):
    def _grafo_exemplo(self, arm):
        g = Grafo(arm)
        for c in "ABCDEF":
            g.adicionar_no(c)
        for a, b in [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D"), ("D", "E")]:
            g.adicionar_aresta(a, b)
        return g  # F é isolado

    def test_bfs_e_dfs_em_todos_armazenamentos(self):
        for arm in ARMAZENAMENTOS:
            with self.subTest(arm=arm):
                g = self._grafo_exemplo(arm)
                ordem_b, pai_b = bfs(g, "A")
                self.assertEqual(ordem_b, ["A", "B", "C", "D", "E"])
                self.assertEqual(caminho(pai_b, "E"), ["A", "B", "D", "E"])
                self.assertIsNone(caminho(pai_b, "F"))

                ordem_d, pai_d = dfs(g, "A")
                self.assertEqual(set(ordem_d), {"A", "B", "C", "D", "E"})
                self.assertEqual(len(ordem_d), len(set(ordem_d)))  # sem repetidos
                self.assertEqual(ordem_d[0], "A")
                self.assertIsNone(pai_d["A"])
                self.assertNotIn("F", pai_d)

    def test_origem_inexistente(self):
        g = self._grafo_exemplo("lista_adjacencia")
        for algoritmo in (bfs, dfs, dijkstra):
            with self.subTest(algoritmo=algoritmo.__name__):
                with self.assertRaises(KeyError):
                    algoritmo(g, "Z")

    def test_dfs_iterativa_em_cadeia_longa(self):
        """A versão iterativa não pode estourar o limite de recursão."""
        n = 3000
        g = Grafo("lista_adjacencia")
        for i in range(n):
            g.adicionar_no(i)
        for i in range(n - 1):
            g.adicionar_aresta(i, i + 1)
        ordem, pai = dfs(g, 0)
        self.assertEqual(len(ordem), n)
        self.assertEqual(ordem[-1], n - 1)

    def test_dijkstra_prefere_caminho_mais_barato(self):
        for arm in ARMAZENAMENTOS:
            with self.subTest(arm=arm):
                d = Digrafo(arm)
                for c in "ABC":
                    d.adicionar_no(c)
                d.adicionar_aresta("A", "C", peso=10)
                d.adicionar_aresta("A", "B", peso=2)
                d.adicionar_aresta("B", "C", peso=3)
                dist, pai = dijkstra(d, "A")
                self.assertEqual(dist["C"], 5)
                self.assertEqual(caminho(pai, "C"), ["A", "B", "C"])

    def test_dijkstra_rejeita_peso_negativo(self):
        for arm in ARMAZENAMENTOS:
            with self.subTest(arm=arm):
                d = Digrafo(arm)
                d.adicionar_no("A")
                d.adicionar_no("B")
                d.adicionar_aresta("A", "B", peso=-1)
                with self.assertRaises(ValueError):
                    dijkstra(d, "A")

    def test_rede_amigos_e_mapa_ruas(self):
        for arm in ARMAZENAMENTOS:
            with self.subTest(arm=arm):
                c1, c2 = app_rede_amigos(arm)
                self.assertEqual(c1, ["Ana", "Bruno", "Davi", "Elisa", "Fabio"])
                self.assertEqual(len(c1) - 1, 4)  # 4 saltos
                self.assertIsNone(c2)  # Gil é isolado

                dist, rota, _ = app_mapa_ruas(arm)
                self.assertEqual(dist, 12.5)
                self.assertEqual(
                    rota, ["Centro", "Lapa", "Botafogo", "Copacabana", "Ipanema", "Leblon"]
                )

    CADEIAS = [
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
    CADEIAS_ENUNCIADO = {  # só q8 final: exige expoente completo
        "3.14": False, "-2.5e+10": True, ".5E3": True, "1e5": True,
        "1.": False, "1.5e-3": True, "12e": False, "": False,
    }

    def test_automato_notacao_cientifica(self):
        for arm in ARMAZENAMENTOS:
            m = construir_automato(arm)
            for cadeia, esperado in self.CADEIAS:
                with self.subTest(arm=arm, modo="estendido", cadeia=cadeia):
                    self.assertEqual(aceita(m, cadeia), esperado)

    def test_automato_com_finais_do_enunciado(self):
        for arm in ARMAZENAMENTOS:
            m = construir_automato(arm, finais=FINAIS_ENUNCIADO)
            for cadeia, esperado in self.CADEIAS_ENUNCIADO.items():
                with self.subTest(arm=arm, modo="enunciado", cadeia=cadeia):
                    self.assertEqual(aceita(m, cadeia), esperado)

    def test_conjuntos_de_finais(self):
        self.assertEqual(FINAIS_ENUNCIADO, {"q8"})
        self.assertEqual(FINAIS_ESTENDIDO, {"q2", "q4", "q5", "q8"})
        m = construir_automato("lista_adjacencia", finais=FINAIS_ENUNCIADO)
        self.assertEqual({c for c, n in m.nos.items() if n.final}, {"q8"})

    def test_aceita_estado_inicial_inexistente(self):
        m = construir_automato("lista_adjacencia")
        with self.assertRaises(KeyError):
            aceita(m, "1", inicial="q99")

    def test_aceita_com_aresta_sem_rotulo(self):
        """rotulo=None não pode causar TypeError em 'ch in rot'."""
        for arm in ARMAZENAMENTOS:
            with self.subTest(arm=arm):
                m = Multigrafo(arm)
                m.adicionar_no("q0")
                m.adicionar_no("q1", final=True)
                m.adicionar_aresta("q0", "q1")  # sem rótulo
                m.adicionar_aresta("q0", "q1", rotulo="x")
                self.assertTrue(aceita(m, "x"))
                self.assertFalse(aceita(m, "y"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
