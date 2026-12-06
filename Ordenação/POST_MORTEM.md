## 1. Arquitetura e Divisão de Módulos

O projeto implementa a **Ordenação Externa por MergeSort** (Tarefa 09) para ordenar um CSV maior que a memória disponível. A organização é:

```
ordenacao_externa/
├── ordenacao_externa.py   # solução completa (módulo importável + linha de comando)
├── gerar_csv.py           # gerador de CSV sintético (chave "dre" embaralhada)
├── testar.py              # testes automáticos (comparam com sorted() em memória)
├── POST_MORTEM.md         # este documento
└── Relatorio_Tarefa09_Ordenacao_Externa.pdf
```

**Decisões de design:**

* **Duas camadas, como pedido no enunciado.** A *Fase 1* (`gerar_runs`) divide o arquivo em *runs* do tamanho do buffer, ordena cada um em memória e grava em disco. A *Fase 2* (`mergesort_externo`) faz o merge dos runs, de dois em dois.
  
* **Divisão e conquista recursiva sobre os runs.** A lista de runs é dividida ao meio, cada metade é resolvida recursivamente (resulta em 1 run) e os dois resultados sofrem merge. O caso base é uma lista com 1 run.
  
* **Memória constante no merge.** `merge_dois_runs` mantém apenas **uma linha de cada run** em memória.
  
* **Chave comparável e consistente.** `extrair_chave` devolve uma tupla `(tipo, número, texto)`: valores numéricos são comparados como números, e textos como texto. A regra é a mesma em todos os runs.
  
* **Ordenação estável** em ambas as ordens (asc/desc).
  
* **Limpeza dos temporários.** Os runs de entrada são apagados logo após cada merge (disco ≈ 2N) e um `finally` remove a pasta temporária mesmo em caso de erro.
  
* **Leitura de CSV com o módulo `csv`** (`newline=''`), para suportar campos com vírgula e quebra de linha entre aspas.
  
* **Interface:** `ordenacao_externa(arquivo, coluna, ordem, saida, buffer_mb, ...)`, onde `coluna` pode ser nome ou posição (0-based) e `ordem` é `asc` ou `desc`.

---

## 2. Descrição das Estruturas, Rotinas e Complexidade (Tempo e Espaço)

Notação: **N** = número de registros; **M** = registros que cabem no buffer; **R = N/M** = número de runs.

### 2.1. Estruturas de Dados Implementadas
O projeto é funcional (sem classes). As estruturas usadas são:

* **Lista Python (buffer):** guarda as linhas (listas de campos) do run atual em memória. É ordenada com `list.sort` (Timsort, estável), com `reverse=True` na ordem descendente.
  
* **Arquivos CSV temporários (runs):** representam as sequências ordenadas em memória secundária. São lidos e gravados de forma estritamente sequencial.
  
* **Tupla `(tipo, número, texto)` (chave de comparação):** números viram `(0, float, "")` e textos viram `(1, 0.0, texto)`. Isso garante que `"10" > "9"` e que a comparação entre runs seja coerente.
  
* **Pilha de recursão:** a profundidade é ⌈log₂ R⌉.
  
* **Contador (lista de 1 elemento):** dá nomes únicos aos arquivos intermediários de merge.

### 2.2. Descrição das Rotinas das Aplicações

* **`resolver_coluna(cabecalho, coluna)`:** converte nome ou posição em índice e valida entradas inválidas (`ValueError`).
* **`extrair_chave(linha, idx)`:** gera a chave comparável. Linha curta (sem a coluna) recebe chave vazia.
* **`tamanho_estimado(linha)`:** estima os bytes em RAM de uma linha (texto + 120 bytes de sobrecarga de objetos Python).
* **`gerar_runs(...)` (Fase 1):** lê o CSV, acumula linhas até o buffer encher, ordena e grava um run. Devolve cabeçalho, lista de runs e total de registros.
* **`merge_dois_runs(...)`:** merge clássico de duas sequências ordenadas. Em empate, sai a linha do run da esquerda (estabilidade).
* **`mergesort_externo(...)` (Fase 2):** divisão e conquista recursiva sobre os runs, apagando os runs de entrada após cada merge.
* **`ordenacao_externa(...)`:** procedimento principal. Coordena as fases, escreve o cabeçalho e o resultado final e garante a limpeza (`finally`).

### 2.3. Tabela de Complexidade Assintótica (Tempo e Espaço)

| Estrutura / Operação | Complexidade de Tempo (Melhor / Pior Caso) | Complexidade de Espaço Auxiliar | Observações |
| :--- | :---: | :---: | :--- |
| `gerar_runs` (Fase 1) | $O(N \log M)$ / $O(N \log M)$ | $O(M)$ | R ordenações de M registros, cada uma $O(M \log M)$ (Timsort). Dados já ordenados custam menos na prática. |
| `merge_dois_runs` | $O(n_a + n_b)$ / $O(n_a + n_b)$ | $O(1)$ | Percurso sequencial; só 1 linha de cada run em memória. |
| `mergesort_externo` (Fase 2) | $O(N \log R)$ / $O(N \log R)$ | $O(1)$ + pilha $O(\log R)$ | $\log_2 R$ níveis; cada nível lê e grava os N registros. |
| `ordenacao_externa` (total) | $O(N \log N)$ / $O(N \log N)$ | $O(M)$ em RAM; $\approx 2N$ em disco | $N \log M + N \log R = N \log N$. Na prática o I/O domina o tempo. |

---

## 3. Problemas e Observações Durante o Desenvolvimento

* **Comparação de números como texto:** ordenar a chave como string coloca `"10"` antes de `"9"`. Verificado: `sorted(['9','10','100','2','25'])` devolve `['10','100','2','25','9']`, enquanto a ordem numérica é `['2','9','10','25','100']`. Contornado com a chave `(tipo, número, texto)`.
  
* **Consistência da chave entre runs:** se cada run decidisse sozinho se a coluna é numérica, o merge produziria resultado errado sem avisar. A conversão é feita registro a registro, com regra fixa.
  
* **Estabilidade na ordem descendente:** `sort(reverse=True)` preserva a estabilidade, mas o merge descendente precisa usar `>=` (e o ascendente `<=`) para manter o empate saindo do run da esquerda.
  
* **CSV não é texto simples:** campos entre aspas podem ter vírgula e quebra de linha. Usar `split(',')` quebraria registros. Efeito colateral do módulo `csv`: a saída usa fim de linha CRLF.
  
* **Cabeçalho:** é lido uma vez, não entra nos runs e é escrito apenas no arquivo final.
  
* **Memória real vs. bytes em disco:** uma linha em Python ocupa bem mais RAM que seu texto; o buffer usa uma *estimativa*, então o limite é aproximado.
  
* **Resultados experimentais** (500.000 registros, 22,9 MB, chave `dre`, Python 3.12):

| Buffer (MB) | Runs | Merges | Tempo total (s) |
| :---: | :---: | :---: | :---: |
| 0,5 | 151 | 150 | 7,05 |
| 1 | 76 | 75 | 6,45 |
| 2 | 38 | 37 | 5,85 |
| 8 | 10 | 9 | 4,78 |
| 64 | 2 | 1 | 3,37 |

  Em memória (`list` + `sort`): 0,98 s e pico de ≈ 205 MB. Externo com buffer de 2 MB: 5,85 s e pico de ≈ 18 MB (inclui ≈ 9 MB do interpretador). Ou seja, trocou-se tempo por memória, como esperado.


---

## 4. Post-Mortem do Uso de Inteligência Artificial

Ferramenta: **Claude (Anthropic)**.Os trechos abaixo são os devolvidos pela IA, com algumas modificações manuais.

### 4.1. Fase 1 — Geração de runs e chave de ordenação

#### Log de Iteração e Prompts
* **Prompt utilizado (Iteração 1):**
  > Disponibilizarei um estudo dirigido apresentando um problema em que nos teremos que resolver atraves que um codigo no pyhon. Preciso que vc analise o problema e faça um codigo para resolver-lo e tambem que me explica de forma compreensivel como é o problema e como vc conseguiu resolver e tambem fazer alguns pontos como esses  desenvolvimento da estrutura de dados utilizadas, divisão de módulos, descrição das rotinas e funções, complexidades de tempo e espaço, problemas e observações encontrados durante o desenvolvimento, e tambem uma conclusao sobre os resultados obtidos.
  > O "problema a ser resolvido" está no PDF que eu te mandei junto com algumas coisas que eu ja havia falado
  >
  > *(anexo: PDF "Tarefa_09_-_Ordenacao.pdf" com a especificação da tarefa)*

* **Código bruto retornado pela IA (Iteração 1):**
  ```python
  OVERHEAD_POR_LINHA = 120  # estimativa (bytes) do custo de objetos Python por linha

  def extrair_chave(linha, idx):
      valor = linha[idx].strip() if idx < len(linha) else ""
      try:
          return (0, float(valor), "")
      except ValueError:
          return (1, 0.0, valor)

  def tamanho_estimado(linha):
      return sum(len(c) for c in linha) + OVERHEAD_POR_LINHA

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
  ```

#### Code Review Crítico
* **Eficiência:**
  * `extrair_chave` chama `float()` com `try/except` em cada comparação do sort. Com `ValueError` frequente (chave textual), o custo de exceções é alto.
  * O tamanho do buffer é uma estimativa (texto + 120 bytes/linha), não uma medição da memória real.
    
* **Complexidade:**
  * $O(N \log M)$ de tempo e $O(M)$ de espaço: correto e dentro do esperado para a Fase 1.
    
* **Segurança e Conformidade:**
  * **Falha encontrada:** `next(leitor)` não tem valor padrão. Em um arquivo **vazio (0 bytes)**, levanta `StopIteration`, que não é tratada pela interface (o `main` só captura `ValueError` e `OSError`), resultando em traceback para o usuário.
    
  * Números convertidos para `float` perdem precisão acima de 2⁵³ (≈ 9×10¹⁵); inteiros muito longos (ex.: identificadores de 17+ dígitos) podem empatar indevidamente.
    
  * Linhas em branco são descartadas silenciosamente, e linhas sem a coluna da chave recebem chave vazia sem aviso.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** arquivo vazio gera `StopIteration`; linhas sem a coluna da chave passam sem aviso.
    
  * **Alteração realizada:** `next(leitor, None)` seguido de `ValueError("arquivo vazio (sem cabeçalho)")`, tanto em `gerar_runs` quanto em `ordenacao_externa`; `gerar_runs` agora conta as linhas sem a coluna-chave e `ordenacao_externa` emite um aviso em `stderr` ao final. Com isso, `main` mostra `Erro: arquivo vazio (sem cabeçalho)` em vez de um traceback.
    
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** conversão `float()` repetida e perda de precisão em inteiros longos.
    
  * **Alteração realizada:** `extrair_chave` converte com `int()` quando o valor é inteiro (só dígitos, com sinal opcional) e usa `float()` apenas para decimais e expoentes; o teste `isdecimal()` evita pagar o custo de uma exceção no caminho dos inteiros.
    
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** `tamanho_estimado`, `gerar_runs` e `ordenacao_externa` passaram a receber o parâmetro `overhead` (opção `--overhead` na linha de comando; o padrão continua `OVERHEAD_POR_LINHA = 120`), e a documentação do módulo informa que o limite de memória do buffer é aproximado.
    
#### Evidência de Testes
* **Teste 1 — Muitos runs com buffer minúsculo:** 5.000 registros, buffer de 0,02 MB, ordem asc e desc, chave numérica. A saída foi igual a `sorted()` em memória. **OK.**
  
* **Teste 2 — Chave por posição, buffer grande e chave textual:** `--coluna "0"`, buffer de 64 MB (um único run) e coluna de texto com valores vazios e acentuados (`zé`). **OK.**
  
* **Teste 3 — Casos de borda:** arquivo só com cabeçalho e arquivo com 1 registro. **OK.** *(O arquivo totalmente vazio, de 0 bytes, **não está coberto** pelos testes atuais e é a falha apontada acima.)*

---

### 4.2. Fase 2 (parte A) — Merge de dois runs

#### Log de Iteração e Prompts
* **Prompt utilizado:** o mesmo prompt da seção 4.1 (geração em uma única iteração).

* **Código bruto retornado pela IA:**
  ```python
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
  ```

#### Code Review Crítico
* **Eficiência:**
  * **Ineficiência encontrada:** a cada iteração do laço, `extrair_chave` é chamada para **as duas linhas**, mas só uma delas mudou. A chave da linha que continua parada é recalculada (e reconvertida com `float()`) várias vezes. Dá para guardar `ka` e `kb` e recalcular só a chave da linha que avançou.
    
  * Cada nível do merge relê e reescreve todo o CSV (parse + escrita pelo módulo `csv`), o que é custoso em CPU.
    
* **Complexidade:**
  * $O(n_a + n_b)$ de tempo e $O(1)$ de espaço: ótimo para um merge de dois fluxos. O custo extra é só constante (chave recalculada).
    
* **Segurança e Conformidade:**
  * Atende ao enunciado (percurso sequencial nos arquivos, gravando novo run) e é estável em ambas as ordens.
    
  * Não há vazamento de recursos: os arquivos são abertos com `with`.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** não há tratamento de erro de I/O no merge (disco cheio, run removido). A exceção sobe até `ordenacao_externa`, onde o `finally` limpa os temporários.
    
  * **Alteração realizada:** antido o tratamento no nível superior, com a justificativa: uma exceção de I/O dentro do merge sobe até `ordenacao_externa`, onde o `finally` apaga os temporários; tratá-la em cada merge só repetiria código sem mudar o resultado. O que faltava era a mensagem ao usuário, tratada em `main` (disco cheio e demais erros de E/S, ver 4.3) e verificada pela falha simulada do Teste 3 da seção 4.3.
* **Ajustes de Desempenho e Estrutura:**
  
  * **Problema inicial:** chave recalculada a cada iteração.
    
  * **Alteração realizada:** `merge_dois_runs` passou a calcular a chave de cada linha uma única vez, ao lê-la, mantendo `ka` e `kb` entre as iterações e recalculando só a do lado que avançou (a leitura com `next()` foi embutida no laço, sem função auxiliar, porque a chamada extra custava mais do que economizava).
    
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** os dois laços finais de `merge_dois_runs` (quando um dos runs acaba) foram substituídos por `writerow` do item pendente e `writerows` do restante do arquivo, mais curtos; a função também ganhou o parâmetro opcional `cabecalho`, usado pelo merge final, e a docstring foi atualizada.

#### Evidência de Testes
* **Teste 1 — Estabilidade com chaves repetidas:** 3.000 registros com chaves de 0 a 9 (muitos empates), buffer minúsculo. A ordem relativa dos empates foi mantida. **OK.**
  
* **Teste 2 — Escala:** 300.000 registros, buffer de 2 MB (23 runs, 22 merges), ordem asc por `dre` e desc por `nota`. Resultados corretos. **OK.**
  
* **Teste 3 — Benchmark antes/depois da refatoração:** `python benchmark.py` (500.000 registros sintéticos, 11,4 MB, chave `dre`, Python 3.12.3; menor tempo de 3 repetições):

| Buffer (MB) | Original (s) | Refatorado (s) | Variação |
| :---: | :---: | :---: | :---: |
| 0,5 | 3,95 | 3,89 | +2% |
| 2 | 3,27 | 3,39 | −4% |
| 8 | 2,81 | 2,43 | +14% |
| 64 | 2,30 | 2,27 | +1% |

---

### 4.3. Fase 2 (parte B) — Recursão, orquestração e limpeza

#### Log de Iteração e Prompts
* **Prompt utilizado:** o mesmo prompt da seção 4.1.

* **Código bruto retornado pela IA:**
  ```python
  def mergesort_externo(runs, idx, reverso, pasta_tmp, encoding, delimitador, contador):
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

  # trecho de ordenacao_externa(...)
  pasta_tmp = tempfile.mkdtemp(prefix="runs_", dir=os.path.dirname(os.path.abspath(saida)))
  try:
      _, runs, total = gerar_runs(arquivo, idx, reverso, int(buffer_mb * 1024 * 1024),
                                  pasta_tmp, encoding, delimitador)
      with open(saida, "w", newline="", encoding=encoding) as fo:
          csv.writer(fo, delimiter=delimitador).writerow(cabecalho)
      if runs:
          contador = [0]
          final = mergesort_externo(runs, idx, reverso, pasta_tmp, encoding, delimitador, contador)
          with open(saida, "ab") as fo, open(final, "rb") as ff:
              shutil.copyfileobj(ff, fo)
  finally:
      shutil.rmtree(pasta_tmp, ignore_errors=True)  # apaga todos os runs
  ```

#### Code Review Crítico
* **Eficiência:**
  * **Ineficiência encontrada:** o último run é **copiado** para o arquivo de saída (`copyfileobj`), o que reescreve o arquivo inteiro uma vez a mais (+1 passada de I/O). Seria possível gravar o cabeçalho no próprio run final ou mover o arquivo.
    
  * A pasta temporária fica ao lado do arquivo de saída; se aquele disco for pequeno, falha. Não há opção `--tmp-dir`.
    
  * Como o merge é de pares, são $\log_2 R$ passadas sobre o disco (um merge k-way com heap faria $\log_k R$). Isso é exigência do enunciado, mas vale registrar.
    
* **Complexidade:**
  * $O(N \log R)$ de tempo e de I/O; pilha de recursão $O(\log R)$. Corresponde ao esperado, e os benchmarks confirmaram que menos runs implica menos tempo.
    
* **Segurança e Conformidade:**
  * Não há vazamento de arquivos: os runs de entrada são apagados após cada merge e o `finally` remove tudo, mesmo em erro (verificado: nenhuma pasta `runs_*` sobra após os testes).
    
  * Atende ao enunciado: recursivo, fases de Divisão e Merge bem definidas, runs temporários apagados ao final.
    
  * O arquivo de saída é aberto (e truncado) *antes* do merge terminar; se o programa falhar no meio, resta uma saída parcial só com o cabeçalho.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** saída parcial deixada em caso de falha; erro de disco cheio sem mensagem clara.
  * 
  * **Alteração realizada:** o resultado passou a ser montado em `saida_parcial.csv`, dentro da pasta temporária, e só é colocado no destino com `os.replace` (troca atômica) depois que tudo terminou; se algo falhar, o destino anterior fica intacto e o `finally` apaga os temporários. Em `main`, o erro de disco cheio (`ENOSPC`) agora mostra `Erro: disco cheio. Libere espaço ou use --tmp-dir com outra pasta/disco.`, e os demais erros de E/S aparecem como `Erro de E/S: ...`.
    
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** cópia final do último run (+1 passada de I/O).
    
  * **Alteração realizada:** o cabeçalho passou a ser gravado pelo próprio merge final (parâmetro `cabecalho` de `mergesort_externo`/`merge_dois_runs`, repassado só ao nível mais alto da recursão), e o run final é movido para o destino com `os.replace`, eliminando o `copyfileobj` e a passada extra de I/O. Foi adicionada a opção `--tmp-dir` para colocar os runs em outro disco. Caso especial: com 0 ou 1 run não há merge; então o cabeçalho é gravado e o único run é copiado (arquivo pequeno, que cabe no buffer).
    
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** nova função auxiliar `_publicar(parcial, saida)`, que usa `os.replace` e, se a pasta temporária estiver em outro disco (onde a troca atômica não é possível), recorre a `shutil.copyfile`. `ordenacao_externa` ganhou os parâmetros `tmp_dir` e `overhead`, e o aviso de linhas sem chave é emitido em `stderr`.

#### Evidência de Testes
* **Teste 1 — Sem temporários residuais:** `testar.py` verifica, após cada caso, que nenhuma pasta `runs_*` permaneceu. **OK nos 8 casos.**
  
* **Teste 2 — Comparação de memória:** mesmo arquivo de 500.000 registros. Em memória: pico ≈ 205 MB; externo com buffer de 2 MB: pico ≈ 18 MB. **Memória limitada pelo buffer, como projetado.**
  
* **Teste 3 — Falha no meio da execução: o teste substitui `merge_dois_runs` por uma versão que lança `OSError(ENOSPC)` (disco cheio) no 2º merge, com um arquivo de saída anterior já existente. Verifica (a) que a exceção sobe, (b) que nenhuma pasta `runs_*` sobra e (c) que a saída anterior permanece intacta. **Código bruto:** (a) e (b) **OK**, pois o `finally` já limpava os temporários, mas (c) **FALHOU**: o arquivo de saída tinha sido truncado antes do merge. **Refatorado: OK nos três.**

---

## 5. Conclusão

A solução ordenou arquivos muito maiores que o buffer usando memória constante, e o resultado foi idêntico ao da ordenação em memória (`sorted()`) em todos os testes automáticos, em ambas as ordens, com chaves numéricas, textuais e repetidas e casos de borda. A complexidade de tempo é $O(N \log N)$, a de memória é $O(M)$ e o uso de disco é de ≈ 2N. Os benchmarks confirmaram a análise teórica $O(N \log R)$: reduzir o buffer de 64 MB para 0,5 MB aumentou o número de runs de 2 para 151 e o tempo total de 3,4 s para 7,1 s. Em troca, o pico de memória caiu de ≈ 205 MB para ≈ 18 MB.

**Impacto da revisão crítica sobre o código da IA.** A IA gerou uma solução funcional e correta na primeira iteração, já evitando erros clássicos (comparação numérica como texto, merge instável, esquecimento de temporários). A revisão crítica, porém, encontrou **ineficiências reais** (chave recalculada no merge, cópia final do último run) e **falhas de robustez** (arquivo vazio gera `StopIteration`, perda de precisão em inteiros longos, saída parcial em caso de erro). Esses pontos mostram que código gerado por IA que "passa nos testes" ainda precisa de revisão humana: os testes iniciais não cobriam o arquivo vazio, por exemplo.
