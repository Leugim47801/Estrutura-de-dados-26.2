"""
deduplicar.py
Remove linhas duplicadas de um CSV usando a Tabela Hash (O(n) esperado) e
compara com a abordagem clássica por ordenação (O(n log n)).

Uso:
    python deduplicar.py
        gera um dataset de exemplo e compara todas as combinações
        (colisão x função de hash) com a ordenação

    python deduplicar.py entrada.csv saida.csv [opções]
        --colunas nome,cidade   colunas que formam a chave (nomes ou índices;
                                padrão: a linha inteira)
        --normalizar            ignora maiúsculas/minúsculas e espaços extras
        --hash multiplicacao    função de hashing (padrão: multiplicacao)
        --colisao encadeada     encadeada | linear | duplo (padrão: encadeada)

A saída mantém a ORDEM ORIGINAL das linhas e fica com a 1ª ocorrência de
cada chave.
"""

import argparse
import csv
import random
import time

from tabela_hash import FUNCOES_HASH, TabelaHashAberta, TabelaHashEncadeada

# nome -> (classe, opções extras do construtor)
ESTRATEGIAS = {
    "encadeada": (TabelaHashEncadeada, {}),
    "linear": (TabelaHashAberta, {"sondagem": "linear"}),
    "duplo": (TabelaHashAberta, {"sondagem": "duplo"}),
}


class LimiteSondagensExcedido(RuntimeError):
    """A função de hash se comportou tão mal que a execução foi abortada."""


# ----------------------------------------------------------------------
# Dados de exemplo
# ----------------------------------------------------------------------
def gerar_dataset_exemplo(caminho, n_unicos=20000, n_duplicatas=8000,
                          semente=1, frac_sujas=0.3):
    """Cria um CSV (id, nome, ano, cidade) com linhas repetidas misturadas.
    Uma fração das cópias é 'suja' (nome em maiúsculas e espaços na cidade):
    só é detectada como duplicata com normalização."""
    rng = random.Random(semente)
    nomes = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Felipe", "Gabi", "Hugo"]
    cidades = ["Rio", "SP", "BH", "Recife", "Curitiba", "Salvador"]
    linhas = [[i, rng.choice(nomes), rng.randint(1990, 2026), rng.choice(cidades)]
              for i in range(n_unicos)]
    for _ in range(n_duplicatas):
        copia = list(rng.choice(linhas))
        if rng.random() < frac_sujas:
            copia[1] = copia[1].upper()
            copia[3] = f"  {copia[3]} "
        linhas.append(copia)
    rng.shuffle(linhas)
    escrever_csv(caminho, ["id", "nome", "ano", "cidade"], linhas)


# ----------------------------------------------------------------------
# Chave de deduplicação
# ----------------------------------------------------------------------
def normalizar_campo(valor):
    """Tira espaços nas pontas/duplicados e ignora maiúsculas."""
    return " ".join(valor.split()).casefold()


def montar_chave(linha, colunas=None, normalizar=False):
    """Chave = linha inteira (colunas=None) ou só as colunas dadas (índices).
    Tolera linhas curtas (coluna ausente vira texto vazio)."""
    if colunas is None:
        campos = linha
    else:
        n = len(linha)
        campos = [linha[i] if i < n else "" for i in colunas]
    if normalizar:
        campos = [normalizar_campo(c) for c in campos]
    return tuple(campos)


def resolver_colunas(cabecalho, colunas):
    """Aceita nomes de coluna ou índices (como texto); None => todas."""
    if not colunas:
        return None
    indices = []
    for c in colunas:
        if c in cabecalho:
            indices.append(cabecalho.index(c))
        elif c.isdigit() and int(c) < len(cabecalho):
            indices.append(int(c))
        else:
            raise ValueError(f"coluna não encontrada: {c!r}")
    return indices


# ----------------------------------------------------------------------
# Deduplicação
# ----------------------------------------------------------------------
def deduplicar_com_hash(linhas, classe=TabelaHashEncadeada,
                        funcao_hash=FUNCOES_HASH["divisao"],
                        colunas=None, normalizar=False,
                        limite_sondagens=None, **opcoes):
    """Recebe uma lista de linhas (listas de str).
    Retorna (tabela, nº de duplicatas).

    A tabela mapeia  chave -> (posição original, linha).  Se a chave já
    existe, a linha é duplicata e a 1ª ocorrência é mantida.
    `opcoes` vai para o construtor (ex.: sondagem="duplo").
    `limite_sondagens` aborta se a função de hash for ruim demais."""
    tabela = classe(capacidade=101, funcao_hash=funcao_hash, **opcoes)
    duplicatas = 0
    for pos, linha in enumerate(linhas):
        chave = montar_chave(linha, colunas, normalizar)
        if not tabela.inserir(chave, (pos, linha), substituir=False):
            duplicatas += 1
        if (limite_sondagens and pos % 256 == 255
                and tabela.sondagens > limite_sondagens):
            raise LimiteSondagensExcedido(
                f"mais de {limite_sondagens} sondagens após {pos + 1} linhas")
    return tabela, duplicatas


def linhas_em_ordem(tabela, total):
    """Devolve as linhas da tabela na ordem original do arquivo, em O(n)
    (sem ordenar): cada linha volta para a posição em que foi lida."""
    saida = [None] * total
    for _, (pos, linha) in tabela.itens():
        saida[pos] = linha
    return [linha for linha in saida if linha is not None]


def deduplicar_com_ordenacao(linhas, colunas=None, normalizar=False):
    """Abordagem clássica O(n log n): ordena pela chave e descarta vizinhos
    iguais, ficando com a 1ª ocorrência. Devolve as linhas (como tuplas)."""
    chaves = sorted((montar_chave(l, colunas, normalizar), pos)
                    for pos, l in enumerate(linhas))
    saida, anterior = [], None
    for chave, pos in chaves:
        if anterior is None or chave != anterior:
            saida.append(tuple(linhas[pos]))
        anterior = chave
    return saida


# ----------------------------------------------------------------------
# CSV
# ----------------------------------------------------------------------
def ler_csv(caminho):
    with open(caminho, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        cabecalho = next(r)
        return cabecalho, [linha for linha in r if linha]


def escrever_csv(caminho, cabecalho, linhas):
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cabecalho)
        w.writerows(linhas)


# ----------------------------------------------------------------------
# Programa principal
# ----------------------------------------------------------------------
def main(argv=None):
    p = argparse.ArgumentParser(description="Deduplica um CSV com Tabela Hash própria")
    p.add_argument("entrada", nargs="?")
    p.add_argument("saida", nargs="?")
    p.add_argument("--colunas", default=None,
                   help="colunas-chave separadas por vírgula (nomes ou índices)")
    p.add_argument("--normalizar", action="store_true",
                   help="ignora maiúsculas/minúsculas e espaços extras")
    p.add_argument("--hash", default="multiplicacao", choices=sorted(FUNCOES_HASH))
    p.add_argument("--colisao", default="encadeada", choices=sorted(ESTRATEGIAS))
    a = p.parse_args(argv)
    if bool(a.entrada) != bool(a.saida):
        p.error("informe entrada e saída, ou nenhuma das duas (modo demonstração)")

    normalizar = a.normalizar
    if a.entrada is None:
        entrada, saida = "dataset_exemplo.csv", "dataset_sem_duplicatas.csv"
        gerar_dataset_exemplo(entrada)
        normalizar = True   # o exemplo tem duplicatas "sujas"
        print("Modo demonstração: dataset gerado, normalização ligada.\n")
    else:
        entrada, saida = a.entrada, a.saida

    cabecalho, linhas = ler_csv(entrada)
    colunas = resolver_colunas(cabecalho, a.colunas.split(",") if a.colunas else None)
    print(f"Linhas lidas: {len(linhas)}\n")

    if a.entrada is None:   # demonstração: compara todas as combinações
        print(f"{'colisão':<11}{'hash':<15}{'únicos':>8}{'dups':>7}{'colisões':>10}"
              f"{'sondagens':>11}{'maior':>7}{'tempo(s)':>10}")
        for nome_e, (classe, opcoes) in ESTRATEGIAS.items():
            for nome_h, f in FUNCOES_HASH.items():
                t0 = time.perf_counter()
                try:
                    tabela, dups = deduplicar_com_hash(
                        linhas, classe, f, colunas, normalizar,
                        limite_sondagens=5_000_000, **opcoes)
                except LimiteSondagensExcedido:
                    print(f"{nome_e:<11}{nome_h:<15}  abortou: função de hash ruim demais")
                    continue
                dt = time.perf_counter() - t0
                e = tabela.estatisticas()
                print(f"{nome_e:<11}{nome_h:<15}{len(tabela):>8}{dups:>7}"
                      f"{e['colisoes']:>10}{e['sondagens']:>11}"
                      f"{e['maior_agrupamento']:>7}{dt:>10.3f}")

        t0 = time.perf_counter()
        ord_res = deduplicar_com_ordenacao(linhas, colunas, normalizar)
        dt = time.perf_counter() - t0
        print(f"\nPor ordenação: {len(ord_res)} únicos em {dt:.3f}s (O(n log n))")

    # Resultado final: o conteúdo da tabela hash, na ordem original do arquivo
    classe, opcoes = ESTRATEGIAS[a.colisao]
    tabela, dups = deduplicar_com_hash(linhas, classe, FUNCOES_HASH[a.hash],
                                       colunas, normalizar, **opcoes)
    escrever_csv(saida, cabecalho, linhas_em_ordem(tabela, len(linhas)))
    print(f"\n[{a.colisao} + {a.hash}] {len(tabela)} únicos, {dups} duplicatas removidas")
    print(f"Arquivo sem duplicatas salvo em: {saida}")


if __name__ == "__main__":
    main()
