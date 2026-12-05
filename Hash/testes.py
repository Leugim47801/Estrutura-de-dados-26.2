"""
Testes automáticos. Rode com:  python -m unittest -v test_tabela_hash
"""
import random
import unittest

from tabela_hash import (FUNCOES_HASH, TabelaHashAberta, TabelaHashEncadeada,
                         chave_para_inteiro, h_divisao, proximo_primo)
from deduplicar import deduplicar_com_hash, deduplicar_com_ordenacao


def h_pessima(k, m):
    """Hash propositalmente ruim: tudo cai na posição 0 (força colisões)."""
    return 0


class TesteBasico:
    """Mixin: roda os mesmos testes para as duas estratégias de colisão."""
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


class TesteEncadeada(TesteBasico, unittest.TestCase):
    classe = TabelaHashEncadeada


class TesteAberta(TesteBasico, unittest.TestCase):
    classe = TabelaHashAberta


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


class TesteDeduplicacao(unittest.TestCase):
    def setUp(self):
        rng = random.Random(3)
        base = [[str(i), rng.choice("ABC"), str(rng.randint(2000, 2020))]
                for i in range(2000)]
        self.linhas = base + [list(rng.choice(base)) for _ in range(800)]
        rng.shuffle(self.linhas)

    def test_igual_ao_metodo_por_ordenacao(self):
        esperado = set(deduplicar_com_ordenacao(self.linhas))
        for classe in (TabelaHashEncadeada, TabelaHashAberta):
            for nome, f in FUNCOES_HASH.items():
                with self.subTest(classe=classe.__name__, hash=nome):
                    tabela, dups = deduplicar_com_hash(self.linhas, classe, f)
                    obtido = {tuple(d) for _, d in tabela.itens()}
                    self.assertEqual(obtido, esperado)
                    self.assertEqual(dups, len(self.linhas) - len(esperado))

    def test_sem_duplicatas_nao_remove_nada(self):
        unicas = [[str(i)] for i in range(100)]
        tabela, dups = deduplicar_com_hash(unicas)
        self.assertEqual((len(tabela), dups), (100, 0))

    def test_tudo_duplicado(self):
        tabela, dups = deduplicar_com_hash([["x", "y"]] * 50)
        self.assertEqual((len(tabela), dups), (1, 49))


if __name__ == "__main__":
    unittest.main(verbosity=2)
