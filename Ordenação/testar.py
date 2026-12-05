"""Testes automáticos: compara a ordenação externa com sorted() em memória."""
import csv, os, random, tempfile
from ordenacao_externa import ordenacao_externa, extrair_chave

def ler(p):
    with open(p, newline="", encoding="utf-8") as f: return list(csv.reader(f))

def caso(nome, linhas, col, ordem, buffer_mb):
    d = tempfile.mkdtemp(); ent, sai = os.path.join(d, "e.csv"), os.path.join(d, "s.csv")
    cab = ["id", "texto"]
    with open(ent, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(cab); w.writerows(linhas)
    ordenacao_externa(ent, col, ordem, sai, buffer_mb, verbose=False)
    obtido = ler(sai)
    idx = cab.index(col) if col in cab else int(col)
    esperado = [cab] + sorted(linhas, key=lambda l: extrair_chave(l, idx), reverse=(ordem == "desc"))
    ok = obtido == esperado and not [x for x in os.listdir(d) if x.startswith("runs_")]
    print(f"{'OK ' if ok else 'FALHOU'} {nome}")
    assert ok, nome

random.seed(1)
ids = list(range(5000)); random.shuffle(ids)
base = [[str(i), f"linha, {i}\ncom quebra"] for i in ids]
caso("asc numérico, muitos runs", base, "id", "asc", 0.02)
caso("desc numérico, muitos runs", base, "id", "desc", 0.02)
caso("chave por posição", base, "0", "asc", 0.05)
caso("buffer grande (1 run)", base, "id", "asc", 64)
caso("chaves repetidas (estabilidade)", [[str(random.randint(0, 9)), str(i)] for i in range(3000)], "id", "asc", 0.02)
caso("chave textual", [["x", random.choice(["ana", "Bia", "carlos", "zé", ""])] for _ in range(2000)], "texto", "desc", 0.01)
caso("arquivo só com cabeçalho", [], "id", "asc", 1)
caso("1 registro", [["1", "a"]], "id", "asc", 1)
print("Todos os testes passaram.")
