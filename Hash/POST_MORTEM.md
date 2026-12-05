## 1. Arquitetura e Divisão de Módulos

O projeto foi dividido em três arquivos Python, sem dependências externas (só biblioteca padrão):

| Arquivo | Papel |
| :--- | :--- |
| `tabela_hash.py` | Núcleo: conversão de chave em inteiro, funções de hashing, classe base e as tabelas (encadeamento exterior; endereçamento aberto com sondagem linear ou hash duplo). |
| `deduplicar.py` | Aplicação: leitura/escrita de CSV, deduplicação com tabela hash (colunas-chave, normalização, ordem original preservada), versão por ordenação (referência), *benchmark* comparativo e interface de linha de comando. |
| `test_tabela_hash.py` | Testes automáticos (`unittest`) das estruturas, das funções de hash e da deduplicação, incluindo testes de regressão das falhas achadas na revisão (Seção 4.4). |

**Decisões de design:**

* **Função de hashing injetável.** Toda função de hash tem a assinatura `f(k, m) -> índice`, e a tabela recebe a função no construtor. Assim o programador escolhe a função que melhor se adapta ao domínio da chave (requisito 3 do enunciado). Foram implementadas: divisão, multiplicação, dobra, meio-quadrado, extração, raiz e universal (`FUNCOES_HASH`).
  
* **Chave genérica.** `chave_para_inteiro` converte `int`, `str` ou tupla em inteiro usando FNV-1a de 64 bits, implementado no próprio módulo. Evitou-se o `hash()` nativo porque, para `str`, ele é aleatorizado a cada execução, o que tornaria os experimentos irreprodutíveis. Também se evitou delegar a conversão a uma função criptográfica da biblioteca (como `hashlib.blake2b`): ela distribuiria muito bem os valores e esconderia as diferenças entre as funções de hashing que o trabalho quer comparar.
  
* **Três estratégias de colisão** sobre uma classe base comum, com a mesma interface (`inserir`, `buscar`, `remover`, `itens`), o que permite rodar os mesmos testes em todas: encadeamento exterior, endereçamento aberto com sondagem linear e endereçamento aberto com hash duplo.
  
* **Estrutura linear indexável.** O armazenamento é uma `list` do Python indexada por posição (`_baldes` / `_slots`), conforme o requisito 1.
  
* **Tamanho primo e redimensionamento automático.** A capacidade é sempre um número primo (favorece o método da divisão e garante que o hash duplo percorra a tabela inteira). Ela dobra quando o fator de carga passa do limite (0,75 no encadeamento; 0,5 no endereçamento aberto). No endereçamento aberto o fator de carga **inclui as lápides**; se a tabela estiver cheia de lápides e com poucos elementos vivos, o rehash apenas as limpa, sem dobrar o tamanho.
  
* **Deduplicação.** A chave é a linha inteira do CSV (como tupla) ou só as colunas escolhidas, com normalização opcional (espaços extras e maiúsculas/minúsculas). A resolução de colisão foi adaptada: ao encontrar a mesma chave, `inserir(..., substituir=False)` devolve `False` (duplicata) e mantém o registro original. O dado guardado é `(posição original, linha)`, o que permite devolver a saída na ordem original do arquivo em $O(n)$, sem ordenar.

---

## 2. Descrição das Estruturas, Rotinas e Complexidade (Tempo e Espaço)

### 2.1. Estruturas de Dados Implementadas
* **`_TabelaBase`:** guarda tamanho `m` (primo), função de hash, contador de elementos `_n`, fator máximo de carga e as estatísticas `colisoes`, `sondagens` e `redimensionamentos`. Define `_indice(chave)` (chave → inteiro → índice), `inserir` (que dispara o rehash), `_redimensionar`, `estatisticas()` e os atalhos `__len__`, `__contains__`, `__getitem__`, `__setitem__`, `__delitem__`, `__iter__` e `fator_carga`. As colisões e sondagens feitas durante o rehash não entram nas estatísticas.
  
* **`TabelaHashEncadeada` (encadeamento exterior):** o array `_baldes` guarda em cada posição a cabeça de uma lista ligada de nós `_No(chave, dado, prox)`. Inserção é na cabeça da lista, depois de percorrê-la para detectar chave repetida. A remoção usa ponteiro para o nó anterior. Inclui `maior_agrupamento()` (maior cadeia) para análise de distribuição.
  
* **`TabelaHashAberta` (endereçamento aberto):** o array `_slots` guarda tuplas `(chave, dado)`. A sequência de sondagem é `(h + j·passo) mod m`, com `passo = 1` na sondagem **linear** e `passo = 1 + k mod (m−1)` no **hash duplo**. Como `m` é primo, qualquer passo entre 1 e `m−1` visita todas as posições. A remoção deixa uma **lápide** (`_REMOVIDO`) para não interromper buscas de chaves que passaram pela posição; lápides são reaproveitadas em inserções futuras, e um contador `_lapides` as inclui no fator de carga. `maior_agrupamento()` devolve o maior bloco de posições consecutivas não vazias.
  
* **Funções de hashing:**
  * `h_divisao`: `k mod m`.
  * `h_multiplicacao`: Knuth, aritmética inteira de **64 bits**, usando todos os bits da chave.
  * `h_dobra`: soma de grupos de 3 dígitos decimais.
  * `h_meio_quadrado`: 64 bits do meio (bits 32 a 95) de `k²`.
  * `criar_extracao`: usa só alguns dígitos decimais da chave.
  * `h_raiz`: lê os dígitos decimais como número na base 11.
  * `criar_hash_universal`: `((a·k+b) mod p) mod m`, `p = 2⁶¹−1`, `a` e `b` sorteados.

### 2.2. Descrição das Rotinas das Aplicações
* **Deduplicação com hash (`deduplicar_com_hash`):** percorre as linhas uma vez, monta a chave com `montar_chave` (linha inteira ou colunas escolhidas, normalizadas ou não) e chama `inserir(chave, (posição, linha), substituir=False)`. Cada retorno `False` é contado como duplicata. Aceita `limite_sondagens`, que aborta a execução se a função de hash for ruim demais. Ao final, `linhas_em_ordem(tabela, total)` devolve as linhas únicas na ordem original, em $O(n)$.
  
* **Deduplicação por ordenação (`deduplicar_com_ordenacao`):** linha de base. Ordena pelas chaves (com a posição como desempate, para ficar com a 1ª ocorrência) e descarta vizinhos iguais. Também serve de **oráculo nos testes**.
  
* **Rotinas de apoio:** `gerar_dataset_exemplo` (CSV sintético com 20.000 linhas únicas e 8.000 repetidas, das quais 30% "sujas", com semente fixa), `resolver_colunas`, `ler_csv`, `escrever_csv` e `main`. Sem argumentos, `main` roda 3 estratégias × 7 funções de hash, mede colisões, sondagens, maior agrupamento e tempo, compara com a ordenação e grava o CSV final. Com `entrada.csv saida.csv`, deduplica o arquivo com as opções `--colunas`, `--normalizar`, `--hash` e `--colisao`.

### 2.3. Tabela de Complexidade Assintótica (Tempo e Espaço)

*n* = nº de elementos, *m* = tamanho da tabela, *L* = tamanho da chave (em bytes).

| Estrutura / Operação | Complexidade de Tempo (Melhor / Pior Caso) | Complexidade de Espaço Auxiliar | Observações |
| :--- | :---: | :---: | :--- |
| `chave_para_inteiro` | $O(L)$ / $O(L)$ | $O(L)$ | Percorre os bytes da chave; o custo "O(1)" do hash supõe chave de tamanho limitado. |
| `inserir` (encadeada / aberta) | $O(1)$ amortizado / $O(n)$ | $O(1)$ (rehash: $O(n)$) | Pior caso: todas as chaves no mesmo índice. O rehash custa $O(n)$, mas ocorre poucas vezes (dobra de tamanho), logo é $O(1)$ amortizado. |
| `buscar` | $O(1)$ / $O(n)$ | $O(1)$ | Esperado $O(1+\alpha)$, com $\alpha$ = fator de carga mantido ≤ 0,75 (ou ≤ 0,5, contando as lápides no endereçamento aberto). |
| `remover` | $O(1)$ / $O(n)$ | $O(1)$ | No aberto, a lápide evita reorganizar a tabela. Como as lápides contam no fator de carga, o rehash as elimina e a busca de chave ausente continua $O(1)$ esperado. |
| `_redimensionar` | $O(n + m)$ | $O(n)$ | Copia os itens e reinsere na tabela nova (ou limpa as lápides, mantendo o tamanho). |
| `estatisticas` / `maior_agrupamento` | $O(n + m)$ | $O(1)$ | Diagnóstico, fora do caminho crítico. |
| `proximo_primo` | $O(\sqrt{m}\cdot g)$ | $O(1)$ | Divisão por tentativa (passos de 6); $g$ = distância ao próximo primo (pequena). |
| Deduplicação por hash | $O(n)$ esperado / $O(n^2)$ | $O(n)$ | Uma passada com inserções $O(1)$ esperadas; `linhas_em_ordem` é mais uma passada $O(n)$. |
| Deduplicação por ordenação | $O(n \log n)$ | $O(n)$ | Dominada pela ordenação. |

---

## 3. Problemas e Observações Durante o Desenvolvimento

* **Funções de hash ruins degradam muito o endereçamento aberto.** Na primeira entrega (28.000 linhas, 20.000 únicas), `h_dobra` gerou muito mais colisões (36.910 no encadeamento; 47.631 no aberto, contra ~19–20 mil das outras). No endereçamento aberto o tempo foi de **37,7 s**, contra cerca de 0,2 s das demais. A explicação provável é que a soma de grupos de 3 dígitos de um inteiro de 64 bits produz valores concentrados numa faixa pequena, o que causa aglomeração primária na sondagem linear. O encadeamento tolera melhor (0,265 s), pois a colisão só alonga listas. Na versão final, a mesma função com **hash duplo** terminou em 0,266 s com 69.143 sondagens, enquanto com sondagem linear a execução foi abortada ao passar de 5 milhões de sondagens (Seção 4.4). Isso indica que o passo dependente da chave ameniza a aglomeração primária, embora o maior bloco de posições ocupadas continue grande (2.215).
  
* **A ordenação foi mais rápida que a tabela hash neste volume.** Na primeira entrega, `sorted()` levou ~0,016 s contra ~0,17–0,29 s da tabela hash; na versão final, ~0,084 s contra ~0,16–0,27 s (a ordenação agora também monta as chaves e normaliza). Apesar de $O(n\log n)$ vs. $O(n)$, o `sorted` é implementado em C, enquanto a tabela é Python puro, então a constante domina. A vantagem assintótica não apareceu em n = 28.000; seria necessário um n muito maior ou uma implementação compilada. Registramos isso como limitação da comparação, não como falha da teoria.
  
* **Contador de colisões.** Na primeira entrega ele somava colisões também durante o rehash (reinserção). Isso foi **corrigido**: o rehash não entra mais nas estatísticas (teste `test_colisoes_nao_contam_o_rehash`). Continua sendo uma estatística aproximada: conta inserções cuja posição inicial já estava ocupada, inclusive tentativas de inserir duplicatas. Serve para comparar funções de hash entre si, mas não é uma contagem exata de "pares de chaves distintas em conflito". Por isso o benchmark também reporta o total de **sondagens** e o **maior agrupamento**, que medem melhor o custo real.
  
* **Remoção no endereçamento aberto exige lápides, e as lápides precisam ser contadas.** Apagar a posição quebraria buscas de chaves que sondaram por ela, então foi necessário tratar lápides em `buscar`, `remover` e `inserir` (reaproveitar a primeira lápide só depois de confirmar que a chave não existe mais adiante). Na primeira entrega, porém, o fator de carga ignorava as lápides: com muitas inserções e remoções a tabela ficava sem nenhuma posição vazia e a busca por chave ausente virava $O(m)$. Foi corrigido na segunda rodada (Seção 4.4).
  
* **`h_multiplicacao` ignorava os bits altos da chave.** A máscara de 32 bits da primeira entrega descartava os bits mais altos, e chaves que só diferiam neles caíam todas na mesma posição. Corrigido com aritmética de 64 bits (Seção 4.4).
  
* **Ordem de saída.** Na primeira entrega a tabela não preservava a ordem original das linhas. Agora o dado guarda a posição de origem e `linhas_em_ordem` reconstrói a ordem original em $O(n)$.
  
* **O que conta como duplicata.** Com a linha inteira como chave, "Ana, Rio" e "ANA,  Rio " são linhas diferentes. Num teste com 66.667 linhas (30% das cópias "sujas"), a igualdade exata achou 61.962 linhas únicas, contra 60.000 do gabarito. A opção `--normalizar` e a escolha de `--colunas` resolvem isso. Não é um erro de implementação, e sim uma decisão de domínio que precisa ser explícita.
  
* **Memória.** O CSV inteiro é carregado em memória (`ler_csv`), e a tabela guarda as chaves e as linhas (mais a posição de cada uma); o espaço é $O(n)$.

---

## 4. Post-Mortem do Uso de Inteligência Artificial

> Ferramenta utilizada: Claude (Anthropic), via interface de chat. Esta seção registra o que foi pedido, o que a IA devolveu e o que foi corrigido na revisão. As Seções 4.1 a 4.3 documentam a **primeira entrega** (24 testes); a Seção 4.4 documenta a **segunda rodada de revisão** (50 testes), que corrigiu falhas encontradas depois.

### 4.1. Núcleo: classe base e Tabela Hash com Encadeamento Exterior

#### Log de Iteração e Prompts
* **Prompt utilizado (Iteração 1):**
  > "Disponibilizarei um problema sobre Tabela Hash, que terá que ser resolvido em python, quero que faça o código resolvendo o problema e fazendo testes para ver se o mesmo funciona, assim como diz o documento que está em anexo, e que explique de forma didática como resolver o problema e o que cada parte do código faz para eu conseguir acompanhar e entender cada passo" (anexo: enunciado da Tarefa 08, em PDF)

* **Código bruto retornado pela IA (Iteração 1):** (fragmento central, entregue sem modificações posteriores)
  ```python
  def _inserir_interno(self, chave, dado, substituir):
      i = self._indice(chave)
      no = self._baldes[i]
      if no is not None:
          self.colisoes += 1            # posição já ocupada = colisão
      # RESOLUÇÃO DA COLISÃO: percorre a lista procurando a MESMA chave
      while no is not None:
          if no.chave == chave:         # é duplicata!
              if substituir:
                  no.dado = dado
              return False
          no = no.prox
      self._baldes[i] = _No(chave, dado, self._baldes[i])  # insere na cabeça
      self._n += 1
      return True
  ```

#### Code Review Crítico
* **Eficiência:**
  * A inserção percorre a lista inteira do balde para detectar duplicata: $O(1+\alpha)$ esperado, aceitável com o rehash em 0,75. O uso de `__slots__` em `_No` reduz o consumo de memória por nó.
  * `maior_cadeia()` é $O(m+n)$; é método de diagnóstico, fora do caminho crítico.
    
* **Complexidade:**
  * Esperada $O(1)$ amortizada nas três operações; o pior caso $O(n)$ ocorre com função de hash degenerada (coberto pelo teste de colisões forçadas).
    
* **Segurança e Conformidade:**
  * `buscar` devolve `(dado,)` ou `None`, e não o dado direto, para distinguir "chave ausente" de "dado igual a `None`".
    
  * Limitação identificada: o contador `colisoes` também era incrementado durante `_redimensionar` e em tentativas de inserção de duplicatas, o que inflava a estatística (ver Seção 3). **A parte do rehash foi corrigida na Iteração 2 (Seção 4.4).**
    
  * Não há vazamento de nós: na remoção o nó é desligado da lista e o coletor de lixo do Python o libera.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** nenhuma falha funcional encontrada neste módulo na revisão e nos testes.
    
  * **Alteração realizada:** nenhuma no encadeamento. `__getitem__` já lança `KeyError` para chave ausente, igual ao `dict`.
    
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** nenhum desvio estrutural encontrado.
    
  * **Alteração realizada:** nenhuma.
    
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** nenhuma na primeira entrega. A separação do contador de colisões do rehash foi deixada como melhoria futura e **feita na Iteração 2**.

#### Evidência de Testes
* **Teste 1 — Comparação com `dict` (`test_contra_dict_aleatorio`):** 5.000 operações aleatórias de inserção e remoção; ao final `dict(t.itens()) == dict_de_referencia`. Resultado: passou.
  
* **Teste 2 — Colisões forçadas (`test_colisoes_forcadas`):** hash que devolve sempre 0 (tudo na mesma lista); 50 inserções, buscas e remoções alternadas; todos os dados corretos. Resultado: passou.
  
* **Teste 3 — Redimensionamento (`test_redimensiona`):** 1.000 inserções a partir de capacidade 5; `m` cresce, o fator de carga fica < 1 e todas as chaves continuam acessíveis. Resultado: passou.

*(Suíte da primeira entrega: 24 testes, todos aprovados.)*

---

### 4.2. Tabela Hash com Endereçamento Aberto

#### Log de Iteração e Prompts
* **Prompt utilizado:** mesmo prompt da Seção 4.1 (a IA gerou as duas estratégias na mesma resposta).

* **Código bruto retornado pela IA (primeira versão de `_inserir_interno`):**
  ```python
  def _inserir_interno(self, chave, dado, substituir):
      inicio = self._indice(chave)
      primeira_lapide = None
      for passo in range(self._m):
          i = (inicio + passo) % self._m
          slot = self._slots[i]
          if slot is _VAZIO:
              break                          # fim da sequência: não existe
          if passo > 0 or slot is not _REMOVIDO:
              pass
          if slot is _REMOVIDO:
              if primeira_lapide is None:
                  primeira_lapide = i
          else:
              if passo == 0:
                  self.colisoes += 1
              if slot[0] == chave:           # duplicata
                  if substituir:
                      self._slots[i] = (chave, dado)
                  return False
      destino = primeira_lapide if primeira_lapide is not None else i
      if passo == 0 and slot is not _VAZIO and primeira_lapide is None:
          raise RuntimeError("Tabela cheia")
      self._slots[destino] = (chave, dado)
      self._n += 1
      return True
  ```

#### Code Review Crítico
* **Eficiência:**
  * Há um bloco morto (`if passo > 0 or ...: pass`) que não faz nada.
    
  * A lógica reaproveita a primeira lápide corretamente (só insere depois de varrer até um slot vazio), o que está certo, mas é difícil de ler.
    
* **Complexidade:**
  * $O(1)$ esperado; $O(m)$ no pior caso. O comportamento degenera com aglomeração primária, como observado com `h_dobra`.
    
* **Segurança e Conformidade:**
  * **Bug latente (encontrado por inspeção do código):** se o laço termina sem achar slot vazio e sem lápide (tabela cheia), `destino` fica igual a `i` (o último slot sondado, ocupado). A condição de erro `passo == 0 and ...` só seria verdadeira com `m == 1`. Logo, em vez de lançar `RuntimeError`, o código **sobrescreveria silenciosamente outro registro**, perdendo dados.
    
  * Na prática o bug não é alcançado, porque o fator de carga máximo de 0,5 dispara o rehash antes de a tabela encher, e por isso nenhum teste o detectou. Mesmo assim, é uma falha de robustez que não deve depender dessa invariante externa.
    
  * O código também usa as variáveis `i`, `slot` e `passo` depois do laço, o que é frágil e confunde a leitura.
    
  * **Falha adicional, achada só na Iteração 2:** o fator de carga ignorava as lápides (ver Seção 4.4).

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** tabela cheia podia sobrescrever dados em vez de sinalizar erro.
    
  * **Alteração realizada:** o laço passou a usar `for ... else`: se terminar sem achar slot vazio, usa a lápide, se existir, ou lança `RuntimeError("Tabela cheia")`. Nunca sobrescreve outra chave.
    
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** o destino da inserção dependia de variáveis do laço lidas após o fim dele.
    
  * **Alteração realizada:** `destino` é calculado explicitamente dentro do laço (`lapide` se houver, senão o slot vazio encontrado) e usado só depois.
    
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** removido o bloco morto; renomeado `primeira_lapide` para `lapide`; comentários explicando a sondagem linear e a razão de contar colisão só em `passo == 0`.

#### Evidência de Testes
* **Teste 1 — Reinserção após remoção (`test_reinsercao_apos_remocao`):** com hash degenerado, remove-se a chave 2 e insere-se de novo. A inserção reaproveita a lápide, `len` permanece 5 e inserir a chave 4 com `substituir=False` ainda a reconhece como duplicata ao atravessar a lápide. Resultado: passou.
  
* **Teste 2 — Colisões forçadas com remoções alternadas:** 50 inserções, remoção das chaves pares, `i in t` verdadeiro só para as ímpares. Resultado: passou.
  
* **Teste 3 — Comparação com `dict` (5.000 operações aleatórias):** idêntico ao referencial. Resultado: passou.
  
* **Limite conhecido:** o caso "tabela cheia" corrigido não tem teste dedicado, porque o rehash impede chegar a ele pela API pública. Continua como melhoria futura (forçar `_n` alto manualmente para testar o `RuntimeError`).

---

### 4.3. Funções de Hashing e Aplicação de Deduplicação

#### Log de Iteração e Prompts
* **Prompt utilizado:** mesmo prompt da Seção 4.1.

* **Código bruto retornado pela IA:**
  ```python
  def h_dobra(k, m):
      s = str(k)
      soma = sum(int(s[i:i + 3]) for i in range(0, len(s), 3))
      return soma % m

  # em deduplicar.py, main():
  print(f"{classe.__name__[11:]:<12}{nome:<15}{len(tabela):>8}{dups:>7}"
        f"{tabela.colisoes:>10}{dt:>10.3f}")
  ```

#### Code Review Crítico
* **Eficiência:**
  * `h_dobra` converte o inteiro para `str` a cada chamada (alocação desnecessária) e, principalmente, distribui mal: para inteiros de ~20 dígitos há no máximo ~7 grupos de até 999, então a soma fica em ≈ [0, 7000]. Em tabelas maiores, boa parte das posições nunca é usada.
    
* **Complexidade:**
  * Cada função é $O(\log k)$ no número de dígitos. O problema não é custo da função, e sim a qualidade da distribuição (colisões altas → cadeias/sondagens longas).
    
* **Segurança e Conformidade:**
  * O método da dobra está conforme o enunciado, mas não é adequado aplicado a inteiros de 64 bits vindos do FNV. Seria mais adequado para chaves numéricas curtas (como DRE ou CPF).
    
  * Bug de apresentação: `classe.__name__[11:]` cortava o nome da classe errado (saía "ncadeada" e "berta"), por contar 11 caracteres em vez de 10 do prefixo `TabelaHash`.
    
  * **Falha adicional, achada só na Iteração 2:** `h_multiplicacao` usava máscara de 32 bits e ignorava os bits altos da chave (ver Seção 4.4).

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** não aplicável (as funções de hash não lançam exceções; o resultado sempre cai em `[0, m-1]` por causa do `% m` final em `_indice`).
    
  * **Alteração realizada:** nenhuma; o teste `test_indice_dentro_do_intervalo` verifica o intervalo para todas as funções.
    
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** `h_dobra` com baixa dispersão sobre chaves de 64 bits.
    
  * **Alteração realizada:** **mantida de propósito** no código, pois o objetivo da tarefa é comparar funções de hash. O mau resultado foi documentado e analisado (Seção 3) e a recomendação é usar divisão, multiplicação, meio-quadrado ou universal para esta chave, e reservar a dobra para chaves numéricas curtas. Na Iteração 2 a conversão para `str` foi trocada por aritmética inteira (sem mudar a distribuição).
    
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** corrigido o fatiamento para `classe.__name__[10:]`, de modo que a tabela de resultados mostre "Encadeada"/"Aberta".

#### Evidência de Testes
* **Teste 1 — Equivalência com a ordenação (`test_igual_ao_metodo_por_ordenacao`):** para as 2 estratégias × 5 funções de hash (10 combinações), o conjunto de linhas únicas obtido pela hash é igual ao da ordenação e o nº de duplicatas é `total − únicos`. Resultado: passou nas 10 combinações.
  
* **Teste 2 — Casos de borda:** nenhum duplicado (100 linhas → 100 únicas, 0 duplicatas) e tudo duplicado (50 linhas iguais → 1 única, 49 duplicatas). Resultado: passou.
  
* **Teste 3 — Benchmark em dataset sintético (28.000 linhas, 20.000 únicas), primeira entrega:** todas as combinações removeram exatamente 8.000 duplicatas. Comparativo de colisões e tempo:

  | Estratégia | Hash | Colisões | Tempo (s) |
  | :--- | :--- | ---: | ---: |
  | Encadeada | divisão | 19.858 | 0,260 |
  | Encadeada | multiplicação | 20.005 | 0,289 |
  | Encadeada | dobra | 36.910 | 0,265 |
  | Encadeada | meio-quadrado | 19.874 | 0,195 |
  | Encadeada | universal | 20.028 | 0,215 |
  | Aberta | divisão | 18.453 | 0,228 |
  | Aberta | multiplicação | 18.717 | 0,172 |
  | Aberta | dobra | 47.631 | 37,669 |
  | Aberta | meio-quadrado | 18.512 | 0,169 |
  | Aberta | universal | 18.687 | 0,190 |
  | Ordenação (referência) | — | — | 0,016 |

  *(Medidas de uma única execução; os tempos variam com a máquina. O benchmark da versão final está na Seção 4.4.)*

---

### 4.4. Iteração 2: revisão comparativa, correções e novas funcionalidades

#### Log de Iteração e Prompts
* **Prompt utilizado (Iteração 2, revisão):**
  > "estou fazendo um trabalho sobre estrutura de dados, no caso em que vou te perguntar é sobre tabela hash, vou te mandar tres codigos que voce mesmo fez para o trabalho, te mandar um pdf em que esta oq o trabalho necessita e tambem vou te mandar um terceiro codigo que esta em formato jupiter, e quero que vc analise os codigos que vc mesmo fez com os do colab para ver qual é melhor e se da pra melhorar o seu codigo" (anexos: `tabela_hash.py`, `deduplicar.py`, `test_tabela_hash.py`, enunciado em PDF e o notebook `tabela_hash_.ipynb`)

* **Prompt utilizado (Iteração 2, implementação):**
  > "me manda o seu codigo inteiro com as modificações feitas"

* **Metodologia da revisão:** em vez de apenas ler o código, os dois programas (o nosso e o notebook alternativo) foram executados nos mesmos dados e cenários: deduplicação de 66.667 linhas com cópias "sujas", ciclos de inserir/remover em tabela grande, chaves inteiras sequenciais, múltiplas de 1.000 e múltiplas de $2^{32}$. A bateria `pytest` do notebook não pôde ser executada no ambiente (o `pytest` não estava instalado), então o notebook foi avaliado pelo comportamento.

* **Código bruto retornado pela IA (Iteração 2):** (fragmento do encadeamento, antes de qualquer correção)
  ```python
  while no is not None:
      self.sondagens += 1
      if no.chave == chave:         # é duplicata!
          if substituir:
              no.dado = dado
          return False
      no = no.prox
  self._baldes[i] = _No(chave, dado, self._baldes[i])  # insere na cabeça
  self._n += 1
  return True
  ```

#### Code Review Crítico
* **Eficiência:**
  * **Lápides não contadas no fator de carga (falha real da Iteração 1).** Após 700 inserções e 30.000 ciclos de inserir+remover chaves novas, a tabela ficou com **0 posições vazias**, e 3.000 buscas por chaves ausentes levaram **0,311 s** (varredura da tabela inteira, $O(m)$). A implementação alternativa, que conta `elementos + lápides`, ficou com cerca de 590 posições vazias e 0,002 s. Os 24 testes da primeira entrega não detectaram nada, pois nenhum deles media a ocupação real da tabela.
    
* **Complexidade:**
  * O pior caso da busca por chave ausente no endereçamento aberto deixou de ser apenas teórico: com lápides acumuladas ele passou a ser o caso comum depois de muitas remoções.
    
* **Segurança e Conformidade:**
  * **`h_multiplicacao` com máscara de 32 bits.** Para 5.000 chaves da forma $i \cdot 2^{32}$, o maior balde ficou com **5.000** chaves (todas na mesma posição); a versão de 64 bits da alternativa ficou com 2. O método da multiplicação deve usar todos os bits da chave.
    
  * **Funções pedidas no enunciado e ausentes:** extração e raiz não existiam na primeira entrega, e só havia sondagem linear.
    
  * **Estatísticas inconsistentes e incompletas:** o rehash contava colisões e não havia contagem de sondagens nem do maior agrupamento, o que dificulta o estudo da "função adequada ao domínio" pedido no enunciado.
    
  * **Deduplicação limitada:** só detectava duplicatas exatas, não permitia escolher colunas-chave e devolvia a saída fora da ordem original.
    
  * **Erro da própria Iteração 2 (achado pelos testes):** a primeira versão da contagem de sondagens do encadeamento contava 0 quando a inserção caía num balde vazio, enquanto o endereçamento aberto contava 1. O teste `test_estatisticas` falhou em `TesteEncadeada` (`0 not greater than 0`).

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** nenhuma exceção nova necessária. Foi acrescentada validação dos argumentos (`sondagem` só `"linear"` ou `"duplo"`; `0 < fator_max < 1` no endereçamento aberto) e `__delitem__` lança `KeyError` para chave ausente, igual ao `dict`.
    
* **Ajustes de Desempenho e Estrutura:**
  * **Lápides:** contador `_lapides` (incrementado na remoção, decrementado ao reaproveitar uma lápide, zerado ao recriar a estrutura), `fator_carga` redefinido como `(n + lápides) / m` e `_redimensionar` que só dobra o tamanho se a tabela tiver elementos vivos suficientes; caso contrário, apenas limpa as lápides.
    
  * **Multiplicação:** troca por aritmética de 64 bits, `((k·A64) mod 2⁶⁴ · m) >> 64`, com `A64 = ⌊2⁶⁴/φ⌋`.
    
  * **Rehash fora das métricas:** `_redimensionar` salva `colisoes` e `sondagens` antes de reinserir e os restaura depois.
    
  * **Contagem de sondagens consistente:** no encadeamento, a inserção que grava o novo nó e a busca sem sucesso passaram a contar 1 acesso, como no endereçamento aberto.
    
  * **Deduplicação:** o dado guardado passou a ser `(posição, linha)`; `montar_chave` aceita colunas e normalização; `linhas_em_ordem` devolve a saída na ordem original em $O(n)$; `limite_sondagens` aborta funções de hash ruins demais.
    
* **Refinamento dos Métodos Auxiliares:**
  * Novas funções `criar_extracao` e `h_raiz`; nova sondagem por **hash duplo**; `estatisticas()`, `maior_agrupamento()`, `__iter__` e `__delitem__`; `h_dobra` sem conversão para `str`; `h_meio_quadrado` passou a usar os 64 bits da chave (e não só 32); teste de primalidade com passos de 6; interface de linha de comando em `deduplicar.py`.

#### Evidência de Testes
* **Antes e depois, nos mesmos cenários (execução única, mesma máquina):**

  | Cenário | Versão 1 | Versão final |
  | :--- | ---: | ---: |
  | Churn: posições vazias após 30.000 ciclos de inserir+remover | 0 | 3.174 |
  | Churn: 3.000 buscas por chaves ausentes | 0,311 s | 0,018 s |
  | Multiplicação com 5.000 chaves $i \cdot 2^{32}$: maior cadeia | 5.000 | 2 |

* **Testes de regressão novos:**
  * `TesteLapides.test_churn_nao_enche_a_tabela_de_lapides` (linear e duplo): após 5.000 ciclos de inserir+remover, restam posições vazias, `fator_carga <= fator_max` e as 50 chaves originais continuam acessíveis.
  * `TesteLapides.test_contador_de_lapides_consistente`: `_lapides` bate com a contagem real de lápides, inclusive após reaproveitar uma.
  * `TesteFuncoesHash.test_multiplicacao_usa_bits_altos`: chaves $i \cdot 2^{32}$ ficam com cadeia máxima ≤ 10.
  * `TesteEncadeada.test_colisoes_nao_contam_o_rehash`: com um hash em que cada par de chaves colide, o total de colisões é exatamente $n/2$ (500), mesmo com vários rehashes.
  * `TesteFuncoesHash.test_valores_conhecidos`: valores calculados à mão para dobra, extração e raiz.
  * `TesteBasico` agora também roda sobre o hash duplo (`TesteAbertaHashDuplo`), e `test_estatisticas` e `test_del_e_iteracao` rodam nas três estratégias.
  * Deduplicação: `test_preserva_ordem_original_e_primeira_ocorrencia`, `test_colunas_e_normalizacao`, `test_chave_tolera_linha_curta`, `test_resolver_colunas` e `test_limite_de_sondagens_aborta_hash_ruim`.
  * `test_igual_ao_metodo_por_ordenacao` passou a cobrir **3 estratégias × 7 funções de hash = 21 combinações**.
* **Resultado:** suíte completa de **50 testes, todos aprovados** (um deles falhou na primeira execução, pelo erro de contagem de sondagens descrito acima, e passou após a correção).
* **Benchmark da versão final** (28.000 linhas, 20.000 únicas, 30% das cópias "sujas", normalização ligada; execução única):

  | Estratégia | Hash | Colisões | Sondagens | Maior agrupamento | Tempo (s) |
  | :--- | :--- | ---: | ---: | ---: | ---: |
  | Encadeada | divisão | 16.446 | 41.609 | 7 | 0,164 |
  | Encadeada | multiplicação | 16.466 | 41.583 | 6 | 0,180 |
  | Encadeada | dobra | 24.902 | 129.566 | 20 | 0,208 |
  | Encadeada | meio-quadrado | 16.430 | 41.582 | 6 | 0,182 |
  | Encadeada | extração | 16.433 | 41.500 | 6 | 0,177 |
  | Encadeada | raiz | 16.436 | 41.655 | 6 | 0,188 |
  | Encadeada | universal | 16.546 | 41.645 | 6 | 0,187 |
  | Linear | divisão | 15.163 | 45.504 | 17 | 0,185 |
  | Linear | multiplicação | 15.031 | 45.391 | 18 | 0,198 |
  | Linear | dobra | abortada (> 5 milhões de sondagens) | — | — | — |
  | Linear | meio-quadrado | 15.003 | 44.495 | 21 | 0,227 |
  | Linear | extração | 15.142 | 45.158 | 16 | 0,223 |
  | Linear | raiz | 15.140 | 44.705 | 17 | 0,235 |
  | Linear | universal | 15.012 | 44.512 | 22 | 0,235 |
  | Duplo | divisão | 15.118 | 41.261 | 9 | 0,200 |
  | Duplo | multiplicação | 15.071 | 41.086 | 9 | 0,227 |
  | Duplo | dobra | 25.577 | 69.143 | 2.215 | 0,266 |
  | Duplo | meio-quadrado | 15.062 | 41.149 | 11 | 0,235 |
  | Duplo | extração | 15.072 | 41.292 | 12 | 0,202 |
  | Duplo | raiz | 15.160 | 41.305 | 9 | 0,223 |
  | Duplo | universal | 15.026 | 40.908 | 9 | 0,227 |
  | Ordenação (referência) | — | — | — | — | 0,084 |

  Todas as combinações que terminaram removeram exatamente 8.000 duplicatas. **Os números não são diretamente comparáveis com a tabela da primeira entrega**: o dataset agora tem cópias "sujas" e a normalização está ligada, e o contador de colisões deixou de incluir o rehash.

* **Limites conhecidos:** o caso "tabela cheia" continua sem teste dedicado (Seção 4.2); os benchmarks são de uma única execução; e o benchmark compara funções de hash em chaves-linha (texto), sem testar distribuições de chaves numéricas curtas, onde a dobra e a extração seriam mais adequadas.

---

## 5. Conclusão

A tabela hash foi implementada com função de hashing configurável (sete funções) e três estratégias de resolução de colisão (encadeamento exterior, endereçamento aberto com sondagem linear e com hash duplo), e resolveu o problema de deduplicação: nas 21 combinações testadas, o resultado foi idêntico ao da abordagem por ordenação, e os 50 testes automáticos passaram. A saída preserva a ordem original do arquivo e a deduplicação aceita colunas-chave e normalização de texto.

Os experimentos mostraram que a **qualidade da função de hash importa mais que a estratégia**: divisão, multiplicação, meio-quadrado, extração, raiz e universal tiveram desempenho parecido, enquanto a dobra (aplicada a chaves de 64 bits) teve cerca de 50% mais colisões e 3 vezes mais sondagens no encadeamento e, no endereçamento aberto com sondagem linear, uma degradação severa (37,7 s na primeira entrega; execução abortada por excesso de sondagens na versão final), por causa da aglomeração. O encadeamento mostrou-se mais tolerante a funções ruins, e o hash duplo também (69.143 sondagens contra mais de 5 milhões na sondagem linear com a mesma função). Também observamos que, em n = 28.000, a ordenação nativa (em C) foi mais rápida que a tabela hash em Python puro; a vantagem $O(n)$ vs. $O(n \log n)$ é assintótica e não apareceu neste volume, o que é uma limitação do nosso experimento.

Sobre o uso de IA: o código gerado na primeira entrega passou em todos os testes, mas a revisão crítica encontrou **cinco problemas reais** que os testes não pegavam: um bug latente no endereçamento aberto (sobrescrita silenciosa de dados com tabela cheia), código morto e variáveis de laço usadas fora dele, um erro de apresentação nos rótulos e, na segunda rodada, o **acúmulo de lápides** (que degradava a busca para $O(m)$) e a **multiplicação com máscara de 32 bits** (que colocava chaves distintas na mesma posição). Um sexto problema, a contagem inconsistente de sondagens, foi introduzido pela própria IA na segunda rodada e pego pelos testes. O principal aprendizado é que "passar nos testes" não basta: o bug de tabela cheia só foi achado lendo o código, e os dois problemas da segunda rodada só apareceram ao **executar o código em cenários de estresse e comparar com outra implementação**, pois a API pública funcionava corretamente em todos os testes originais. Pontos que permanecem como melhorias futuras: testar diretamente o caso de tabela cheia, avaliar a dobra e a extração com chaves numéricas curtas (como DRE ou CPF) e repetir o benchmark com volumes maiores, várias execuções e dados reais.
