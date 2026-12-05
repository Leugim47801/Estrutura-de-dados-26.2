"""
Verificador da ordenação externa (evidência de testes).

Confere se o arquivo de saída:
  1) tem o mesmo cabeçalho da entrada;
  2) tem exatamente as mesmas linhas da entrada (nada perdido ou duplicado);
  3) está ordenado pela coluna-chave, na ordem pedida.

Uso:
  python verificar.py ENTRADA.csv SAIDA.csv --coluna id --ordem asc
"""
import argparse
import csv
import sys

from ordenacao_externa import extrair_chave, resolver_coluna


def ler(caminho, delimitador, encoding):
    with open(caminho, newline="", encoding=encoding) as f:
        leitor = csv.reader(f, delimiter=delimitador)
        cabecalho = next(leitor)
        return cabecalho, [linha for linha in leitor if linha]


def main():
    p = argparse.ArgumentParser(description="Verifica a saída da ordenação externa")
    p.add_argument("entrada")
    p.add_argument("saida")
    p.add_argument("--coluna", required=True)
    p.add_argument("--ordem", default="asc", choices=["asc", "desc"])
    p.add_argument("--encoding", default="utf-8")
    p.add_argument("--delimitador", default=",")
    a = p.parse_args()

    cab_e, linhas_e = ler(a.entrada, a.delimitador, a.encoding)
    cab_s, linhas_s = ler(a.saida, a.delimitador, a.encoding)
    idx = resolver_coluna(cab_e, a.coluna)

    chaves = [extrair_chave(l, idx) for l in linhas_s]
    esperado = sorted(chaves, reverse=(a.ordem == "desc"))

    resultados = {
        "cabeçalho igual": cab_e == cab_s,
        f"mesmo nº de linhas ({len(linhas_e)} / {len(linhas_s)})": len(linhas_e) == len(linhas_s),
        "mesmo conteúdo": sorted(linhas_e) == sorted(linhas_s),
        f"ordenado ({a.ordem})": chaves == esperado,
    }
    for nome, ok in resultados.items():
        print(("OK     " if ok else "FALHOU ") + nome)

    sys.exit(0 if all(resultados.values()) else 1)


if __name__ == "__main__":
    main()
