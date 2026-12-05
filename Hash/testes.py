"""
Testes automáticos. Rode com:  python -m unittest -v test_tabela_hash
"""
import random
import unittest

from tabela_hash import (FUNCOES_HASH, _REMOVIDO, TabelaHashAberta,
                         TabelaHashEncadeada, chave_para_inteiro,
                         criar_extracao, h_divisao, h_dobra, h_multiplicacao,
                         proximo_primo)
from deduplicar import (ESTRATEGIAS, LimiteSondagensExcedido,
                        deduplicar_com_hash, deduplicar_com_ordenacao,
                        linhas_em_ordem, montar_chave, resolver_colunas)


def h_pessima(k, m):
    """Hash propositalmente ruim: tudo cai na posição 0 (força colisões)."""
    return 0


def h_pares(k, m):
    """Chaves vizinhas (2j, 2j+1) caem na mesma posição: exatamente 1
    colisão por par quando as chaves são inseridas em sequência."""
    return (k // 2) % m


class TesteBasico:
    """Mixin: roda os mesmos testes para todas as estratégias de colisão."""
    classe = None

    def nova(self, **kw):
        return self.classe(**kw)

    def test_inserir_e_buscar(self):
        t = self.nova()
        t.inserir(10, "dez")
        t.inserir(20, "vinte")
        self.assertEqual(t.buscar(10), ("dez",))
        self.assertEqual(t[20], "vinte")
        self.assertIsNone(t.buscar(99))
        self.assertEqual(len(t), 2)

    def test_duplicata(self):
        t = self.nova()
        self.assertTrue(t.inserir("a", 1))
        self.assertFalse(t.inserir("a", 2))          # já existia
        self.assertEqual(t["a"], 2)                  # substituiu
        self.assertFalse(t.inserir("a", 3, substituir=False))
        self.assertEqual(t["a"], 2)                  # manteve
        self.assertEqual(len(t), 1)

    def test_remocao(self):
        t = self.nova()
        for i in range(30):
            t.inserir(i, i)
        self.assertTrue(t.remover(5))
        self.assertFalse(t.remover(5))
        self.assertNotIn(5, t)
        self.assertEqual(len(t), 29)
        self.assertIn(6, t)

    def test_del_e_iteracao(self):
        t = self.nova()
        for i in range(10):
            t[i] = i * i
        del t[3]
        with self.assertRaises(KeyError):
            del t[3]
        self.assertEqual(sorted(t), [0, 1, 2, 4, 5, 6, 7, 8, 9])

    def test_colisoes_forcadas(self):
        """Com hash péssimo tudo colide, mas a tabela deve continuar correta."""
        t = self.nova(funcao_hash=h_pessima)
        for i in range(50):
            t.inserir(i, i * 2)
        for i in range(50):
            self.assertEqual(t[i], i * 2)
        for i in range(0, 50, 2):
            t.remover(i)
        for i in range(50):
            self.assertEqual(i in t, i % 2 == 1)
        self.assertGreater(t.colisoes, 0)

    def test_reinsercao_apos_remocao(self):
        t = self.nova(funcao_hash=h_pessima)
        for i in range(5):
            t.inserir(i, i)
        t.remover(2)
        self.assertTrue(t.inserir(2, "novo"))
        self.assertEqual(t[2], "novo")
        self.assertEqual(len(t), 5)
        self.assertFalse(t.inserir(4, "x", substituir=False))  # passa pela lápide

    def test_redimensiona(self):
        t = self.nova(capacidade=5)
        m0 = t._m
        for i in range(1000):
            t.inserir(i, i)
        self.assertGreater(t._m, m0)
        self.assertGreater(t.redimensionamentos, 0)
        self.assertLess(t.fator_carga, 1.0)
        self.assertTrue(all(t[i] == i for i in range(1000)))

    def test_todas_funcoes_hash(self):
        for nome, f in FUNCOES_HASH.items():
            with self.subTest(hash=nome):
                t = self.nova(funcao_hash=f)
                for i in range(500):
                    t.inserir(f"chave{i}", i)
                self.assertEqual(len(t), 500)
                self.assertTrue(all(t[f"chave{i}"] == i for i in range(500)))

    def test_contra_dict_aleatorio(self):
        """Compara com o dict do Python após milhares de operações aleatórias."""
        rng = random.Random(7)
        t, ref = self.nova(), {}
        for _ in range(5000):
            k = rng.randint(0, 300)
            op = rng.choice("iir")
            if op == "i":
                t.inserir(k, k + 1)
                ref[k] = k + 1
            else:
                self.assertEqual(t.remover(k), ref.pop(k, None) is not None)
        self.assertEqual(len(t), len(ref))
        self.assertEqual(dict(t.itens()), ref)

    def test_chave_tupla(self):
        t = self.nova()
        t.inserir(("a", "1"), "x")
        self.assertIn(("a", "1"), t)
        self.assertNotIn(("a", "2"), t)

    def test_estatisticas(self):
        t = self.nova()
        for i in range(100):
            t.inserir(i, i)
        e = t.estatisticas()
        self.assertEqual(e["elementos"], 100)
        self.assertGreaterEqual(e["maior_agrupamento"], 1)
        self.assertGreater(e["sondagens"], 0)


class TesteEncadeada(TesteBasico, unittest.TestCase):
    classe = TabelaHashEncadeada

    def test_colisoes_nao_contam_o_rehash(self):
        """Com h_pares há exatamente n/2 colisões 'de verdade'. Se o rehash
        contasse as reinserções, o total seria maior."""
        t = self.nova(capacidade=11, funcao_hash=h_pares)
        for i in range(1000):
            t.inserir(i, i)
        self.assertGreater(t.redimensionamentos, 0)
        self.assertEqual(t.colisoes, 500)


class TesteAberta(TesteBasico, unittest.TestCase):
    classe = TabelaHashAberta


class TesteAbertaHashDuplo(TesteBasico, unittest.TestCase):
    classe = TabelaHashAberta

    def nova(self, **kw):
        return self.classe(sondagem="duplo", **kw)


class TesteLapides(unittest.TestCase):
    """Regressão: na 1ª versão, inserir+remover muitas chaves enchia a tabela
    de lápides (nenhuma posição vazia) e a busca por chave ausente virava O(m)."""

    def test_churn_nao_enche_a_tabela_de_lapides(self):
        for sond in ("linear", "duplo"):
            with self.subTest(sondagem=sond):
                t = TabelaHashAberta(101, sondagem=sond)
                for k in range(50):
                    t.inserir(k, k)
                for k in range(1000, 6000):
                    t.inserir(k, k)
                    t.remover(k)
                vazios = sum(s is None for s in t._slots)
                self.assertGreater(vazios, t._m // 4)
                self.assertLessEqual(t.fator_carga, t._fator_max)
                self.assertEqual(len(t), 50)
                self.assertTrue(all(t[k] == k for k in range(50)))

    def test_contador_de_lapides_consistente(self):
        t = TabelaHashAberta(101, funcao_hash=h_pessima)
        for i in range(10):
            t.inserir(i, i)
        for i in range(0, 10, 2):
            t.remover(i)
        self.assertEqual(t._lapides, 5)
        t.inserir(100, 100)                       # reaproveita uma lápide
        contadas = sum(s is _REMOVIDO for s in t._slots)
        self.assertEqual(t._lapides, contadas)
        self.assertEqual(contadas, 4)

    def test_argumentos_invalidos(self):
        with self.assertRaises(ValueError):
            TabelaHashAberta(11, sondagem="quadratica")
        with self.assertRaises(ValueError):
            TabelaHashAberta(11, fator_max=1.0)


class TesteFuncoesHash(unittest.TestCase):
    def test_indice_dentro_do_intervalo(self):
        rng = random.Random(1)
        for nome, f in FUNCOES_HASH.items():
            for _ in range(2000):
                k = rng.randrange(0, 10 ** 15)
                m = rng.choice([11, 101, 1009])
                self.assertTrue(0 <= f(k, m) < m, nome)

    def test_deterministico(self):
        self.assertEqual(chave_para_inteiro("abc"), chave_para_inteiro("abc"))
        self.assertNotEqual(chave_para_inteiro("abc"), chave_para_inteiro("abd"))
        self.assertEqual(h_divisao(25, 7), 4)

    def test_primo(self):
        self.assertEqual(proximo_primo(14), 17)
        self.assertEqual(proximo_primo(17), 17)
        self.assertEqual(proximo_primo(1), 2)

    def test_valores_conhecidos(self):
        self.assertEqual(h_dobra(123456789, 1000), (123 + 456 + 789) % 1000)
        self.assertEqual(criar_extracao(2, 3)(123456, 1000), 234)
        self.assertEqual(FUNCOES_HASH["raiz"](25, 1009), int("25", 11) % 1009)

    def test_multiplicacao_usa_bits_altos(self):
        """Regressão: com máscara de 32 bits, chaves i << 32 caíam todas na
        mesma posição (cadeia de tamanho n)."""
        n = 2000
        t = TabelaHashEncadeada(2 * n, h_multiplicacao)
        for i in range(n):
            t.inserir(i << 32, i)
        self.assertLessEqual(t.maior_agrupamento(), 10)


class TesteDeduplicacao(unittest.TestCase):
    def setUp(self):
        rng = random.Random(3)
        base = [[str(i), rng.choice("ABC"), str(rng.randint(2000, 2020))]
                for i in range(2000)]
        self.linhas = base + [list(rng.choice(base)) for _ in range(800)]
        rng.shuffle(self.linhas)

    def test_igual_ao_metodo_por_ordenacao(self):
        esperado = set(deduplicar_com_ordenacao(self.linhas))
        for nome_e, (classe, opcoes) in ESTRATEGIAS.items():
            for nome_h, f in FUNCOES_HASH.items():
                with self.subTest(colisao=nome_e, hash=nome_h):
                    tabela, dups = deduplicar_com_hash(self.linhas, classe, f, **opcoes)
                    obtido = {tuple(l) for _, (_, l) in tabela.itens()}
                    self.assertEqual(obtido, esperado)
                    self.assertEqual(dups, len(self.linhas) - len(esperado))

    def test_preserva_ordem_original_e_primeira_ocorrencia(self):
        tabela, _ = deduplicar_com_hash(self.linhas)
        saida = linhas_em_ordem(tabela, len(self.linhas))
        esperado, vistos = [], set()
        for l in self.linhas:
            if tuple(l) not in vistos:
                vistos.add(tuple(l))
                esperado.append(l)
        self.assertEqual(saida, esperado)

    def test_colunas_e_normalizacao(self):
        linhas = [["1", "Ana", "Rio"],
                  ["2", " ana ", "RIO"],
                  ["3", "Bia", "Rio"],
                  ["4", "Ana", "Niteroi"]]
        _, dups = deduplicar_com_hash(linhas, colunas=[1, 2], normalizar=True)
        self.assertEqual(dups, 1)                       # linhas 1 e 2
        _, dups = deduplicar_com_hash(linhas, colunas=[1, 2], normalizar=False)
        self.assertEqual(dups, 0)                       # sem normalizar, são diferentes
        tabela, _ = deduplicar_com_hash(linhas, colunas=[1, 2], normalizar=True)
        saida = linhas_em_ordem(tabela, len(linhas))
        self.assertEqual([l[0] for l in saida], ["1", "3", "4"])

    def test_chave_tolera_linha_curta(self):
        self.assertEqual(montar_chave(["a"], colunas=[0, 2]), ("a", ""))

    def test_resolver_colunas(self):
        cab = ["a", "b", "c"]
        self.assertIsNone(resolver_colunas(cab, None))
        self.assertEqual(resolver_colunas(cab, ["c", "1"]), [2, 1])
        with self.assertRaises(ValueError):
            resolver_colunas(["a"], ["zzz"])

    def test_sem_duplicatas_nao_remove_nada(self):
        unicas = [[str(i)] for i in range(100)]
        tabela, dups = deduplicar_com_hash(unicas)
        self.assertEqual((len(tabela), dups), (100, 0))

    def test_tudo_duplicado(self):
        tabela, dups = deduplicar_com_hash([["x", "y"]] * 50)
        self.assertEqual((len(tabela), dups), (1, 49))

    def test_limite_de_sondagens_aborta_hash_ruim(self):
        unicas = [[str(i)] for i in range(3000)]
        with self.assertRaises(LimiteSondagensExcedido):
            deduplicar_com_hash(unicas, TabelaHashAberta, h_pessima,
                                limite_sondagens=1000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
