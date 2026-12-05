## 1. Arquitetura e Divisão de Módulos

O projeto foi dividido em três arquivos Python, sem dependências externas (só biblioteca padrão):

| Arquivo | Papel |
| :--- | :--- |
| `tabela_hash.py` | Núcleo: conversão de chave em inteiro, funções de hashing, classe base e as duas tabelas (encadeamento exterior e endereçamento aberto). |
| `deduplicar.py` | Aplicação: leitura/escrita de CSV, deduplicação com tabela hash, versão por ordenação (referência) e *benchmark* comparativo. |
| `test_tabela_hash.py` | Testes automáticos (`unittest`) das estruturas, das funções de hash e da deduplicação. |

**Decisões de design:**

* **Função de hashing injetável.** Toda função de hash tem a assinatura `f(k, m) -> índice`, e a tabela recebe a função no construtor. Assim o programador escolhe a função que melhor se adapta ao domínio da chave (requisito 3 do enunciado). Foram implementadas: divisão, multiplicação, dobra, meio-quadrado e universal (`FUNCOES_HASH`).
* **Chave genérica.** `chave_para_inteiro` converte `int`, `str` ou tupla em inteiro usando FNV-1a de 64 bits. Evitou-se o `hash()` nativo porque, para `str`, ele é aleatorizado a cada execução, o que tornaria os experimentos irreprodutíveis.
* **Duas estratégias de colisão** sobre uma classe base comum, com a mesma interface (`inserir`, `buscar`, `remover`, `itens`), o que permite rodar os mesmos testes nas duas.
* **Estrutura linear indexável.** O armazenamento é uma `list` do Python indexada por posição (`_baldes` / `_slots`), conforme o requisito 1.
* **Tamanho primo e redimensionamento automático.** A capacidade é sempre um número primo (favorece o método da divisão) e dobra quando o fator de carga passa do limite (0,75 no encadeamento; 0,5 no endereçamento aberto).
* **Deduplicação.** A chave é a linha inteira do CSV (como tupla). A resolução de colisão foi adaptada: ao encontrar a mesma chave, `inserir(..., substituir=False)` devolve `False` (duplicata) e mantém o registro original.

---

## 2. Descrição das Estruturas, Rotinas e Complexidade (Tempo e Espaço)

### 2.1. Estruturas de Dados Implementadas
* **`_TabelaBase`:** guarda tamanho `m` (primo), função de hash, contador de elementos `_n`, contador de `colisoes` e fator máximo de carga. Define `_indice(chave)` (chave → inteiro → índice), `inserir` (que dispara o rehash), `_redimensionar` e os atalhos `__len__`, `__contains__`, `__getitem__`, `__setitem__` e `fator_carga`.
* **`TabelaHashEncadeada` (encadeamento exterior):** o array `_baldes` guarda em cada posição a cabeça de uma lista ligada de nós `_No(chave, dado, prox)`. Inserção é na cabeça da lista, depois de percorrê-la para detectar chave repetida. A remoção usa ponteiro para o nó anterior. Inclui `maior_cadeia()` para análise de distribuição.
* **`TabelaHashAberta` (endereçamento aberto, sondagem linear):** o array `_slots` guarda tuplas `(chave, dado)`. A sequência de sondagem é `(h + passo) mod m`. A remoção deixa uma **lápide** (`_REMOVIDO`) para não interromper buscas de chaves que passaram pela posição; lápides são reaproveitadas em inserções futuras.
* **Funções de hashing:** `h_divisao` (`k mod m`), `h_multiplicacao` (Knuth, aritmética inteira de 32 bits), `h_dobra` (soma de grupos de 3 dígitos), `h_meio_quadrado` (32 bits centrais de `k²`) e `criar_hash_universal` (`((a·k+b) mod p) mod m`, `p = 2⁶¹−1`, `a` e `b` sorteados).

### 2.2. Descrição das Rotinas das Aplicações
* **Deduplicação com hash (`deduplicar_com_hash`):** percorre as linhas uma vez, monta a chave `tuple(linha)` e chama `inserir(chave, linha, substituir=False)`. Cada retorno `False` é contado como duplicata. Ao final, `tabela.itens()` é o conjunto sem repetições.
* **Deduplicação por ordenação (`deduplicar_com_ordenacao`):** linha de base. Ordena as tuplas e descarta vizinhos iguais. Também serve de **oráculo nos testes**.
* **Rotinas de apoio:** `gerar_dataset_exemplo` (CSV sintético com 20.000 linhas únicas e 8.000 repetidas, semente fixa), `ler_csv`, `escrever_csv` e `main` (roda 2 estratégias × 5 funções de hash, mede colisões e tempo e grava o CSV final).

### 2.3. Tabela de Complexidade Assintótica (Tempo e Espaço)

*n* = nº de elementos, *m* = tamanho da tabela, *L* = tamanho da chave (em bytes).

| Estrutura / Operação | Complexidade de Tempo (Melhor / Pior Caso) | Complexidade de Espaço Auxiliar | Observações |
| :--- | :---: | :---: | :--- |
| `chave_para_inteiro` | $O(L)$ / $O(L)$ | $O(L)$ | Percorre os bytes da chave; o custo "O(1)" do hash supõe chave de tamanho limitado. |
| `inserir` (encadeada / aberta) | $O(1)$ amortizado / $O(n)$ | $O(1)$ (rehash: $O(n)$) | Pior caso: todas as chaves no mesmo índice. O rehash custa $O(n)$, mas ocorre poucas vezes (dobra de tamanho), logo é $O(1)$ amortizado. |
| `buscar` | $O(1)$ / $O(n)$ | $O(1)$ | Esperado $O(1+\alpha)$, com $\alpha$ = fator de carga mantido ≤ 0,75 (ou ≤ 0,5). |
| `remover` | $O(1)$ / $O(n)$ | $O(1)$ | No aberto, a lápide evita reorganizar a tabela. |
| `_redimensionar` | $O(n + m)$ | $O(n)$ | Copia os itens e reinsere na tabela nova. |
| `proximo_primo` | $O(\sqrt{m}\cdot g)$ | $O(1)$ | Divisão por tentativa; $g$ = distância ao próximo primo (pequena). |
| Deduplicação por hash | $O(n)$ esperado / $O(n^2)$ | $O(n)$ | Uma passada com inserções $O(1)$ esperadas. |
| Deduplicação por ordenação | $O(n \log n)$ | $O(n)$ | Dominada pela ordenação. |

---

## 3. Problemas e Observações Durante o Desenvolvimento

* **Funções de hash ruins degradam muito o endereçamento aberto.** Na deduplicação de 28.000 linhas, `h_dobra` gerou muito mais colisões (36.910 no encadeamento; 47.631 no aberto, contra ~19–20 mil das outras). No endereçamento aberto o tempo foi de **37,7 s**, contra cerca de 0,2 s das demais. A explicação provável é que a soma de grupos de 3 dígitos de um inteiro de 64 bits produz valores concentrados numa faixa pequena, o que causa aglomeração primária na sondagem linear. O encadeamento tolera melhor (0,265 s), pois a colisão só alonga listas.
* **A ordenação foi mais rápida que a tabela hash neste volume.** `sorted()` levou ~0,016 s contra ~0,17–0,29 s da tabela hash. Apesar de $O(n\log n)$ vs. $O(n)$, o `sorted` é implementado em C, enquanto a tabela é Python puro, então a constante domina. A vantagem assintótica não apareceu em n = 28.000; seria necessário um n muito maior ou uma implementação compilada. Registramos isso como limitação da comparação, não como falha da teoria.
* **Contador de colisões é uma estatística aproximada.** Ele soma colisões também durante o rehash (reinserção) e conta tentativas de inserir duplicatas. Serve para comparar funções de hash entre si, mas não é uma contagem exata de "pares de chaves distintas em conflito".
* **Remoção no endereçamento aberto exige lápides.** Apagar a posição quebraria buscas de chaves que sondaram por ela. Foi necessário tratar lápides em `buscar`, `remover` e `inserir` (reaproveitar a primeira lápide só depois de confirmar que a chave não existe mais adiante).
* **Ordem de saída.** A tabela não preserva a ordem original das linhas; o CSV de saída sai na ordem de iteração da tabela.
* **Memória.** O CSV inteiro é carregado em memória (`ler_csv`), e a tabela guarda cópia das chaves; o espaço é $O(n)$.

---

## 4. Post-Mortem do Uso de Inteligência Artificial

> Ferramenta utilizada: Claude (Anthropic), via interface de chat. Esta seção registra o que foi pedido, o que a IA devolveu e o que foi corrigido na revisão.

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
  * Limitação identificada (não corrigida): o contador `colisoes` também é incrementado durante `_redimensionar` e em tentativas de inserção de duplicatas, o que infla a estatística (ver Seção 3).
  * Não há vazamento de nós: na remoção o nó é desligado da lista e o coletor de lixo do Python o libera.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** nenhuma falha funcional encontrada neste módulo na revisão e nos testes.
  * **Alteração realizada:** nenhuma no encadeamento. `__getitem__` já lança `KeyError` para chave ausente, igual ao `dict`.
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** nenhum desvio estrutural encontrado.
  * **Alteração realizada:** nenhuma.
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** nenhuma. Ficam como melhoria futura a separação do contador de colisões do rehash.

#### Evidência de Testes
* **Teste 1 — Comparação com `dict` (`test_contra_dict_aleatorio`):** 5.000 operações aleatórias de inserção e remoção; ao final `dict(t.itens()) == dict_de_referencia`. Resultado: passou.
* **Teste 2 — Colisões forçadas (`test_colisoes_forcadas`):** hash que devolve sempre 0 (tudo na mesma lista); 50 inserções, buscas e remoções alternadas; todos os dados corretos. Resultado: passou.
* **Teste 3 — Redimensionamento (`test_redimensiona`):** 1.000 inserções a partir de capacidade 5; `m` cresce, o fator de carga fica < 1 e todas as chaves continuam acessíveis. Resultado: passou.

*(Suíte completa: 24 testes, todos aprovados.)*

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
* **Limite conhecido:** o caso "tabela cheia" corrigido não tem teste dedicado, porque o rehash impede chegar a ele pela API pública. Fica como melhoria futura (forçar `_n` alto manualmente para testar o `RuntimeError`).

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

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** não aplicável (as funções de hash não lançam exceções; o resultado sempre cai em `[0, m-1]` por causa do `% m` final em `_indice`).
  * **Alteração realizada:** nenhuma; o teste `test_indice_dentro_do_intervalo` verifica o intervalo para todas as funções.
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** `h_dobra` com baixa dispersão sobre chaves de 64 bits.
  * **Alteração realizada:** **mantida de propósito** no código, pois o objetivo da tarefa é comparar funções de hash. O mau resultado foi documentado e analisado (Seção 3) e a recomendação é usar divisão, multiplicação, meio-quadrado ou universal para esta chave, e reservar a dobra para chaves numéricas curtas.
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** corrigido o fatiamento para `classe.__name__[10:]`, de modo que a tabela de resultados mostre "Encadeada"/"Aberta".

#### Evidência de Testes
* **Teste 1 — Equivalência com a ordenação (`test_igual_ao_metodo_por_ordenacao`):** para as 2 estratégias × 5 funções de hash (10 combinações), o conjunto de linhas únicas obtido pela hash é igual ao da ordenação e o nº de duplicatas é `total − únicos`. Resultado: passou nas 10 combinações.
* **Teste 2 — Casos de borda:** nenhum duplicado (100 linhas → 100 únicas, 0 duplicatas) e tudo duplicado (50 linhas iguais → 1 única, 49 duplicatas). Resultado: passou.
* **Teste 3 — Benchmark em dataset sintético (28.000 linhas, 20.000 únicas):** todas as combinações removeram exatamente 8.000 duplicatas. Comparativo de colisões e tempo:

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

  *(Medidas de uma única execução; os tempos variam com a máquina.)*

---

## 5. Conclusão

A tabela hash foi implementada com função de hashing configurável e duas estratégias de resolução de colisão (encadeamento exterior e endereçamento aberto), e resolveu o problema de deduplicação: nas 10 combinações testadas, o resultado foi idêntico ao da abordagem por ordenação, e os 24 testes automáticos passaram.

Os experimentos mostraram que a **qualidade da função de hash importa mais que a estratégia**: divisão, multiplicação, meio-quadrado e universal tiveram desempenho parecido, enquanto a dobra (aplicada a chaves de 64 bits) teve cerca do dobro de colisões e, no endereçamento aberto, uma degradação severa (37,7 s), por causa da aglomeração na sondagem linear. O encadeamento mostrou-se mais tolerante a funções ruins. Também observamos que, em n = 28.000, a ordenação nativa (em C) foi mais rápida que a tabela hash em Python puro; a vantagem $O(n)$ vs. $O(n \log n)$ é assintótica e não apareceu neste volume, o que é uma limitação do nosso experimento.

Sobre o uso de IA: o código gerado estava correto e foi aprovado nos testes, mas a revisão crítica encontrou um **bug latente no endereçamento aberto** (sobrescrita silenciosa de dados com tabela cheia), código morto e variáveis de laço usadas fora dele, além de um erro de apresentação nos rótulos. Eles foram corrigidos na refatoração. O principal aprendizado é que "passar nos testes" não basta: o bug de tabela cheia só foi achado lendo o código, pois a API pública nunca chega àquele caminho. Pontos que permanecem como melhorias futuras: contar colisões sem incluir o rehash, testar diretamente o caso de tabela cheia, usar uma função de dobra adequada a chaves numéricas curtas e repetir o benchmark com volumes maiores e com dados reais.
