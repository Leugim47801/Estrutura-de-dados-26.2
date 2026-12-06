import csv, random
with open("/content/dados.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["dre", "nome", "nota"])
    for i in range(500000):
        w.writerow([random.randint(100000000, 999999999), f"aluno{i}", round(random.uniform(0, 10), 1)])
