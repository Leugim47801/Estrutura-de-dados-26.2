"""
deduplicar.py
Remove linhas duplicadas de um CSV usando a Tabela Hash (O(n) esperado) e
compara com a abordagem clássica por ordenação (O(n log n)).

Uso:
    python deduplicar.py                      # gera dataset de exemplo e roda
    python deduplicar.py entrada.csv saida.csv
"""

import csv
import random
import sys
import time

from tabela_hash import (FUNCOES_HASH, TabelaHashAberta, TabelaHashEncadeada)


def gerar_dataset_exemplo(caminho, n_unicos=20000, n_duplicatas=8000, semente=1):
    """Cria um CSV (id, nome, ano, cidade) com linhas repetidas misturadas."""
    rng = random.Random(semente)
    nomes = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Felipe", "Gabi", "Hugo"]
    cidades = ["Rio", "SP", "BH", "Recife", "Curitiba", "Salvador"]
    linhas = [[i, rng.choice(nomes), rng.randint(1990, 2026), rng.choice(cidades)]
              for i in range(n_unicos)]
    linhas += [list(rng.choice(linhas)) for _ in range(n_duplicatas)]
    rng.shuffle(linhas)
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "nome", "ano", "cidade"])
        w.writerows(linhas)


def deduplicar_com_hash(linhas, classe=TabelaHashEncadeada, funcao_hash=FUNCOES_HASH["divisao"]):
    """Recebe uma lista de linhas (listas de str). Retorna (tabela, nº duplicatas).
    A CHAVE é a linha inteira (como tupla); se já existir, é duplicata."""
    tabela = classe(capacidade=101, funcao_hash=funcao_hash)
    duplicatas = 0
    for linha in linhas:
        chave = tuple(linha)
        if not tabela.inserir(chave, linha, substituir=False):
            duplicatas += 1
    return tabela, duplicatas


def deduplicar_com_ordenacao(linhas):
    """Abordagem clássica O(n log n): ordena e descarta vizinhos iguais."""
    ordenadas = sorted(tuple(l) for l in linhas)
    saida = []
    for l in ordenadas:
        if not saida or saida[-1] != l:
            saida.append(l)
    return saida


def ler_csv(caminho):
    with open(caminho, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        cabecalho = next(r)
        return cabecalho, list(r)


def escrever_csv(caminho, cabecalho, linhas):
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cabecalho)
        w.writerows(linhas)


def main():
    if len(sys.argv) == 3:
        entrada, saida = sys.argv[1], sys.argv[2]
    else:
        entrada, saida = "dataset_exemplo.csv", "dataset_sem_duplicatas.csv"
        gerar_dataset_exemplo(entrada)

    cabecalho, linhas = ler_csv(entrada)
    print(f"Linhas lidas: {len(linhas)}\n")

    print(f"{'estratégia':<12}{'hash':<15}{'únicos':>8}{'dups':>7}{'colisões':>10}{'tempo(s)':>10}")
    melhor = None
    for classe in (TabelaHashEncadeada, TabelaHashAberta):
        for nome, f in FUNCOES_HASH.items():
            t0 = time.perf_counter()
            tabela, dups = deduplicar_com_hash(linhas, classe, f)
            dt = time.perf_counter() - t0
            print(f"{classe.__name__[10:]:<12}{nome:<15}{len(tabela):>8}{dups:>7}"
                  f"{tabela.colisoes:>10}{dt:>10.3f}")
            if melhor is None or tabela.colisoes < melhor[0]:
                melhor = (tabela.colisoes, tabela)

    t0 = time.perf_counter()
    ord_res = deduplicar_com_ordenacao(linhas)
    dt = time.perf_counter() - t0
    print(f"\nPor ordenação: {len(ord_res)} únicos em {dt:.3f}s (O(n log n))")

    # O resultado final é o conteúdo da tabela hash:
    escrever_csv(saida, cabecalho, [dado for _, dado in melhor[1].itens()])
    print(f"Arquivo sem duplicatas salvo em: {saida}")


if __name__ == "__main__":
    main()
