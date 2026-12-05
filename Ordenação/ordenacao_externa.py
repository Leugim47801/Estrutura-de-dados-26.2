import argparse
import csv
import os
import shutil
import sys
import tempfile
import time

OVERHEAD_POR_LINHA = 120  # estimativa (bytes) do custo de objetos Python por linha


# ---------------------------------------------------------------- utilidades
def resolver_coluna(cabecalho, coluna):
    """Converte nome ou posição (0-based) da coluna em índice inteiro."""
    if coluna.lstrip("-").isdigit() and coluna not in cabecalho:
        idx = int(coluna)
        if not 0 <= idx < len(cabecalho):
            raise ValueError(f"Posição {idx} fora do intervalo 0..{len(cabecalho)-1}")
        return idx
    if coluna not in cabecalho:
        raise ValueError(f"Coluna '{coluna}' não existe. Colunas: {cabecalho}")
    return cabecalho.index(coluna)


def extrair_chave(linha, idx):
    """
    Chave comparável e consistente entre todos os runs:
    valores numéricos vêm antes dos textuais; numéricos comparados como número
    (assim "10" > "9"), textos comparados como string.
    """
    valor = linha[idx].strip() if idx < len(linha) else ""
    try:
        return (0, float(valor), "")
    except ValueError:
        return (1, 0.0, valor)


def tamanho_estimado(linha):
    return sum(len(c) for c in linha) + OVERHEAD_POR_LINHA


# ------------------------------------------------------- FASE 1: gerar runs
def gerar_runs(entrada, idx, reverso, buffer_bytes, pasta_tmp, encoding, delimitador):
    runs, buffer, usado, total = [], [], 0, 0

    def descarregar():
        nonlocal buffer, usado
        if not buffer:
            return
        # sort estável; reverse=True também preserva a estabilidade
        buffer.sort(key=lambda l: extrair_chave(l, idx), reverse=reverso)
        caminho = os.path.join(pasta_tmp, f"run_{len(runs):06d}.csv")
        with open(caminho, "w", newline="", encoding=encoding) as f:
            csv.writer(f, delimiter=delimitador).writerows(buffer)
        runs.append(caminho)
        buffer, usado = [], 0

    with open(entrada, newline="", encoding=encoding) as f:
        leitor = csv.reader(f, delimiter=delimitador)
        cabecalho = next(leitor)
        for linha in leitor:
            if not linha:
                continue
            buffer.append(linha)
            usado += tamanho_estimado(linha)
            total += 1
            if usado >= buffer_bytes:
                descarregar()
        descarregar()
    return cabecalho, runs, total


# -------------------------------------------------------- FASE 2: merge
def merge_dois_runs(run_a, run_b, destino, idx, reverso, encoding, delimitador):
    """
    Merge clássico de duas sequências ordenadas lendo linha a linha.
    Memória usada: apenas 1 linha de cada run. Empate -> sai o de A (estável).
    """
    with open(run_a, newline="", encoding=encoding) as fa, \
         open(run_b, newline="", encoding=encoding) as fb, \
         open(destino, "w", newline="", encoding=encoding) as fo:
        ra, rb = csv.reader(fa, delimiter=delimitador), csv.reader(fb, delimiter=delimitador)
        w = csv.writer(fo, delimiter=delimitador)
        a, b = next(ra, None), next(rb, None)
        while a is not None and b is not None:
            ka, kb = extrair_chave(a, idx), extrair_chave(b, idx)
            pega_a = ka >= kb if reverso else ka <= kb
            if pega_a:
                w.writerow(a)
                a = next(ra, None)
            else:
                w.writerow(b)
                b = next(rb, None)
        while a is not None:
            w.writerow(a)
            a = next(ra, None)
        while b is not None:
            w.writerow(b)
            b = next(rb, None)


def mergesort_externo(runs, idx, reverso, pasta_tmp, encoding, delimitador, contador):
    """
    Divisão e conquista sobre a lista de runs.
      Caso base : 1 run -> já está ordenado.
      Divisão   : separa a lista de runs em duas metades.
      Conquista : ordena recursivamente cada metade (1 run cada).
      Combinação: merge dos dois runs; apaga os dois de entrada.
    """
    if len(runs) == 1:
        return runs[0]
    meio = len(runs) // 2
    esq = mergesort_externo(runs[:meio], idx, reverso, pasta_tmp, encoding, delimitador, contador)
    dir_ = mergesort_externo(runs[meio:], idx, reverso, pasta_tmp, encoding, delimitador, contador)
    contador[0] += 1
    destino = os.path.join(pasta_tmp, f"merge_{contador[0]:06d}.csv")
    merge_dois_runs(esq, dir_, destino, idx, reverso, encoding, delimitador)
    os.remove(esq)   # libera disco assim que o merge termina
    os.remove(dir_)
    return destino


# ---------------------------------------------------------- procedimento principal
def ordenacao_externa(arquivo, coluna, ordem="asc", saida=None, buffer_mb=64.0,
                      encoding="utf-8", delimitador=",", verbose=True):
    if ordem not in ("asc", "desc"):
        raise ValueError("ordem deve ser 'asc' ou 'desc'")
    reverso = ordem == "desc"
    saida = saida or os.path.splitext(arquivo)[0] + "_ordenado.csv"
    t0 = time.time()

    with open(arquivo, newline="", encoding=encoding) as f:
        cabecalho = next(csv.reader(f, delimiter=delimitador))
    idx = resolver_coluna(cabecalho, coluna)

    pasta_tmp = tempfile.mkdtemp(prefix="runs_", dir=os.path.dirname(os.path.abspath(saida)))
    try:
        _, runs, total = gerar_runs(arquivo, idx, reverso, int(buffer_mb * 1024 * 1024),
                                    pasta_tmp, encoding, delimitador)
        if verbose:
            print(f"[fase 1] {total} registros -> {len(runs)} runs ({time.time()-t0:.2f}s)")
        with open(saida, "w", newline="", encoding=encoding) as fo:
            csv.writer(fo, delimiter=delimitador).writerow(cabecalho)
        if runs:
            contador = [0]
            final = mergesort_externo(runs, idx, reverso, pasta_tmp, encoding, delimitador, contador)
            with open(saida, "ab") as fo, open(final, "rb") as ff:
                shutil.copyfileobj(ff, fo)
            if verbose:
                print(f"[fase 2] {contador[0]} merges de pares ({time.time()-t0:.2f}s)")
    finally:
        shutil.rmtree(pasta_tmp, ignore_errors=True)  # apaga todos os runs
    if verbose:
        print(f"Arquivo ordenado: {saida}  (total {time.time()-t0:.2f}s)")
    return saida


def main():
    p = argparse.ArgumentParser(description="Ordenação externa por MergeSort")
    p.add_argument("arquivo")
    p.add_argument("--coluna", required=True, help="nome ou posição (0-based) da chave")
    p.add_argument("--ordem", default="asc", choices=["asc", "desc"])
    p.add_argument("--buffer-mb", type=float, default=64.0)
    p.add_argument("--saida")
    p.add_argument("--encoding", default="utf-8")
    p.add_argument("--delimitador", default=",")
    a = p.parse_args()
    try:
        ordenacao_externa(a.arquivo, a.coluna, a.ordem, a.saida, a.buffer_mb,
                          a.encoding, a.delimitador)
    except (ValueError, OSError) as e:
        sys.exit(f"Erro: {e}")


if __name__ == "__main__":
    main()
