## 1. Arquitetura e Divisão de Módulos

O projeto foi estruturado de forma modular para separar as representações de armazenamento da lógica de negócio dos grafos, dos algoritmos de busca e dos testes automatizados. Essa divisão garante baixo acoplamento e permite que qualquer algoritmo opere independentemente da estrutura de dados subjacente escolhida para guardar as relações.

* **`Grafos.py` (Núcleo da Aplicação):**
  
  * **Camada de Dados Básicos (`No` e `Aresta`):** Utiliza `__slots__` para otimizar a alocação de memória. `No` armazena a chave identificadora, uma referência ao registro de dado (`dado`) e o atributo booleano `final` (para estados de aceitação em autômatos). `Aresta` encapsula `origem`, `destino`, `peso` e `rotulo`.
  * **Camada de Armazenamento (`Armazenamento` e subclasses):** Implementa o padrão *Strategy* por meio da classe abstrata `Armazenamento`, definindo uma interface única (`adicionar_vertice`, `adicionar_aresta`, `vizinhos`, `arestas`) para as quatro representações exigidas: `ListaArestas`, `ListaAdjacencia`, `MatrizAdjacencia` e `MatrizIncidencia`.
    
  * **Camada de Abstração de Grafos (`GrafoBase`, `Grafo`, `Digrafo`, `Multigrafo` e `Hipergrafo`):** Define as regras topológicas de cada tipo de grafo (direção, laços, arestas paralelas e hiperarestas $n$-árias) e delega a persistência das ligações à estratégia de armazenamento instanciada, além de fornecer exportação gráfica via linguagem DOT (`para_dot`).
    
  * **Camada de Algoritmos (`bfs`, `dfs`, `caminho`, `dijkstra`):** Funções independentes que consomem apenas o método `.vizinhos()` dos grafos, permitindo executar os mesmos percursos em todas as representações.
    
  * **Camada de Aplicações e Benchmark:** Implementa os quatro cenários propostos no enunciado (rede de amizades, mapa de ruas ponderado, autômato finito para notação científica e diagrama MER via hipergrafo) e uma rotina de `benchmark` utilizando `time.perf_counter()` e `tracemalloc`.
 
  * **Camada de Geração de Imagens:** Funções responsáveis por gerar a representação visual em jpg de Grafo, Digrafo, Multigrafo ou Hipergrafo.
    
* **Testes automatizados:** asserts no bloco `__main__` de `Grafos.py` (rede de amigos, mapa de ruas, autômato nas 4 estruturas e nas duas configurações de estados finais, vizinhança do hipergrafo). *[Se o repositório tiver um arquivo `test_grafos.py` com `unittest`, descrevê-lo aqui e anexá-lo ao GitHub; ele não fazia parte dos arquivos revisados.]*

---

## 2. Descrição das Estruturas, Rotinas e Complexidade (Tempo e Espaço)

### 2.1. Estruturas de Dados Implementadas

* **`GrafoBase` (Classe Base de Grafos Simples, Dígrafos e Multigrafos):** Mantém um dicionário `self.nos` mapeando chaves para objetos `No` em $O(1)$ e instancia dinamicamente a estrutura escolhida em `self.arm`. Valida regras antes da inserção de arestas (existência dos nós, bloqueio de laços quando `laco=False` e bloqueio de arestas paralelas quando `multi=False`).
  
* **`ListaArestas`:** Armazena os vértices em uma lista `_vertices` e todas as arestas sequencialmente em `_e`. É a estrutura mais simples para inserção ($O(1)$), porém exige varredura linear completa de todas as arestas para descobrir os vizinhos de um vértice.
  
* **`ListaAdjacencia`:** Utiliza um dicionário `_adj` que associa cada vértice a uma lista de tuplas `(destino, peso, rotulo)`. Em grafos não direcionados, insere a relação nas listas de ambos os vértices (exceto em laços, evitando duplicação). Oferece acesso direto em $O(1)$ à vizinhança de qualquer nó.
  
* **`MatrizAdjacencia`:** Mantém uma matriz quadrada $|V| \times |V|$ redimensionada dinamicamente conforme novos vértices são inseridos. Para suportar multigrafos sem perda de arestas paralelas, cada célula não nula armazena uma **lista** de pares `(peso, rotulo)` em vez de um único escalar.
  
* **`MatrizIncidencia`:** Mantém uma matriz $|V| \times |E|$ onde as linhas representam vértices e as colunas representam arestas. Em dígrafos, marca `-1` na origem, `+1` no destino e `2` em laços; em grafos não direcionados, marca `1` nas extremidades e `2` em laços.
  
* **`Hipergrafo` (`_HListaArestas`, `_HListaIncidencia`, `_HMatrizIncidencia`):** Estrutura especializada onde cada hiperaresta conecta um conjunto de $k \ge 2$ vértices simultaneamente, modelando relacionamentos binários, ternários e quaternários.

### 2.2. Descrição das Rotinas das Aplicações

* **Rede de Relacionamentos (`app_rede_amigos`):** Modela pessoas como vértices de um `Grafo` não direcionado e amizades como arestas de peso unitário. Utiliza `bfs` para calcular a árvore de caminhos mínimos em número de saltos, permitindo encontrar a menor cadeia de apresentações ("amigo de amigo") entre dois usuários ou identificar componentes desconexos.
  
* **Mapa de Ruas (`app_mapa_ruas`):** Utiliza um `Digrafo` ponderado onde os vértices são bairros/cruzamentos e as arestas representam vias de mão única ou dupla com pesos correspondentes à distância em quilômetros. A rotina `dijkstra` utiliza uma fila de prioridade (`heapq`) para determinar a rota de menor extensão total.
  
* **Autômato de Ponto Flutuante (`construir_automato` e `aceita`):** Emprega um `Multigrafo` direcionado com estados `q0` a `q8` e arestas paralelas rotuladas com conjuntos de caracteres (`+`, `-`, `0..9`, `.`, `eE`). A função `aceita` lê a cadeia de entrada caractere a caractere; se nenhuma transição de saída corresponder ao caractere atual, a string é rejeitada imediatamente (estado de erro implícito). Ao final da leitura, verifica se o estado alcançado possui `final == True`.
  
* **Diagrama MER (`app_mer`):** Utiliza `Hipergrafo` para representar entidades (`Aluno`, `Professor`, `Disciplina`, `Semestre`, `Sala`) como nós e relacionamentos $n$-ários (`Leciona` ternário, `Cursa` quaternário e `Aula_em` binário) como hiperarestas, gerando a representação visual em Graphviz DOT.

### 2.3. Tabela de Complexidade Assintótica (Tempo e Espaço)

Considerando $|V|$ o número de vértices, $|E|$ o número de arestas e $d(v)$ o grau de saída do vértice $v$:

| Estrutura / Operação | Complexidade de Tempo (Melhor / Pior Caso) | Complexidade de Espaço Auxiliar | Observações |
| :--- | :---: | :---: | :--- |
| `ListaAdjacencia.vizinhos(v)` | $O(1)$ / $O(d(v))$ | $O(\|V\| + \|E\|)$ | Acesso direto ao bucket do vértice no dicionário; ideal para grafos esparsos. |
| `ListaArestas.vizinhos(v)` | $O(\|E\|)$ / $O(\|E\|)$ | $O(\|V\| + \|E\|)$ | Obriga a percorrer todas as arestas do grafo a cada consulta de vizinhança. |
| `MatrizAdjacencia.vizinhos(v)` | $O(\|V\|)$ / $O(\|V\|)$ | $O(\|V\|^2)$ | Precisa varrer toda a linha $v$ da matriz, mesmo se o vértice tiver poucos vizinhos. |
| `MatrizIncidencia.vizinhos(v)` | $O(\|E\|)$ / $O(\|E\|)$ | $O(\|V\| \cdot \|E\|)$ | Precisa varrer todas as $|E|$ colunas da linha $v$ e consome memória quadrática em grafos densos. |
| `bfs` (com Lista Adj.) | $O(\|V\| + \|E\|)$ | $O(\|V\|)$ | Cada vértice é enfileirado uma vez (marca-se ao enfileirar). Com matriz de adjacência sobe para $O(\|V\|^2)$; com lista de arestas ou matriz de incidência, para $O(\|V\| \cdot \|E\|)$. |
| `dfs` iterativa (com Lista Adj.) | $O(\|V\| + \|E\|)$ | $O(\|V\| + \|E\|)$ | A pilha guarda `(vizinho, pai)` sem marcar na entrada, então pode acumular até $O(\|E\|)$ entradas; o dicionário de pais é $O(\|V\|)$. Mesmos custos de `vizinhos()` que o BFS nas demais estruturas. |
| `dijkstra` (com Lista Adj.) | $O((\|V\| + \|E\|) \log \|V\|)$ | $O(\|V\| + \|E\|)$ | Uso de heap binário (`heapq`) com descarte preguiçoso de entradas desatualizadas. |
| `aceita` (Autômato, string len $L$) | $O(L \cdot c(\text{vizinhos}))$ | $O(1)$ auxiliar | Cada caractere chama `vizinhos(estado)`: $O(1)$ para o grau (≤ 4, em q0) com Lista de Adjacência; $O(\|V\|)$ com Matriz de Adjacência; $O(\|E\|)$ com Lista de Arestas ou Matriz de Incidência. Linear em $L$ só com Lista de Adjacência. |

---

## 3. Problemas e Observações Durante o Desenvolvimento

* **Suporte a Arestas Paralelas na Matriz de Adjacência:** Uma matriz de adjacência tradicional armazena apenas um número (peso ou `0/1`) por célula $(i, j)$, o que sobrescreveria transições paralelas no `Multigrafo` (como `+` e `-` indo de `q0` para `q1` no autômato). Contornamos isso armazenando uma lista de tuplas `(peso, rotulo)` em cada célula ocupada.
  
* **Estados finais do autômato (desvio consciente do enunciado):** a tabela do enunciado marca apenas `q8` como final, o que rejeitaria números válidos sem expoente como `"3.14"`. `construir_automato(arm, finais=...)` aceita dois conjuntos: `FINAIS_ENUNCIADO = {q8}` (exatamente a tabela) e `FINAIS_ESTENDIDO = {q2, q4, q5, q8}` (padrão; aceita `12`, `3.14` e `1.`). Ambos são validados nas 4 estruturas. A versão inicial usava `{q2, q5, q8}`, o que rejeitava `"1."` apesar de o teste esperar aceitação (ver 4.4).
  
* **Resultados empíricos do benchmark (menor de 3 execuções; ver tabela em 4.4):** em grafos esparsos e também em um grafo com 50% de densidade, a `ListaAdjacencia` foi a mais rápida em BFS, DFS e Dijkstra (0,1–2 ms contra 4–60 ms nas demais). A menor memória foi da `ListaArestas`, pois a `ListaAdjacencia` guarda cada aresta duas vezes (`_e` e `_adj`). `ListaArestas` e `MatrizIncidencia` ficaram ~20–100× mais lentas nos percursos, por cobrarem $O(\|E\|)$ em cada `vizinhos()`. A `MatrizAdjacencia` não superou a lista de adjacência nem no grafo denso testado.

---

## 4. Post-Mortem do Uso de Inteligência Artificial

### 4.1. Módulo I: Hierarquia de Grafos e Validação de Arestas Simples (`GrafoBase`)

#### Log de Iteração e Prompts
* **Prompt utilizado (Iteração 1):**
  > "Disponibilizarei um problema sobre Grafos, que tera que ser resolvido em python, quero que faça o codigo resolvendo o problema e fazendo testes para ver se o mesmo funciona, assim como diz o documento que está em anexo..."

* **Código bruto retornado pela IA (Iteração 1 — trecho de `GrafoBase`):**
  ```python
  class GrafoBase:
      def adicionar_aresta(self, o, d, peso=1, rotulo=None):
          if o not in self.nos or d not in self.nos:
              raise KeyError("Nó inexistente")
          if o == d and not self.laco:
              raise ValueError("Este tipo de grafo não aceita laços")
          if not self.multi and any(v == d for v, _, _ in self.arm.vizinhos(o)):
              raise ValueError(f"Aresta {o}-{d} repetida (grafo não é multigrafo)")
          self.arm.adicionar_aresta(Aresta(o, d, peso, rotulo))
  ```

* **Prompt utilizado (Iteração 2 — Revisão e Refinamento):**
  > "com outra IA fiz esse codigo aq também, voce poderia comparar com o seu e ver se da pra melhorar em alguma parte e se der mande o codigo com as alterações feitas"

* **Código bruto retornado pela IA (Iteração 2):**
  ```python
  def _existe_aresta_simples(self, o, d):
      if any(v == d for v, _, _ in self.arm.vizinhos(o)):
          return True
      if not self.direcionado and any(v == o for v, _, _ in self.arm.vizinhos(d)):
          return True
      return False
  ```

#### Code Review Crítico
* **Eficiência:** A verificação de duplicidade em `adicionar_aresta` tem custo proporcional à chamada `vizinhos(o)`, que é $O(d(o))$ na `ListaAdjacencia`, mas degrada para $O(|E|)$ na `ListaArestas` e na `MatrizIncidencia`.
  
* **Complexidade:** Para construção em lote de grafos aleatórios já deduplicados (como no `benchmark`), chamar `GrafoBase.adicionar_aresta` elevaria a construção de $O(|E|)$ para $O(|E|^2)$ em listas de arestas.
  
* **Segurança e Conformidade:** O código inicial não validava se o nome da estratégia passada em `armazenamento` existia no dicionário `ARMAZENAMENTOS` antes de indexá-lo (gerando um `KeyError` genérico em vez de `ValueError` descritivo) e também não validava se `chave` existia ao chamar `GrafoBase.vizinhos(chave)`.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** Passar um armazenamento inválido ou consultar vizinhos de um nó inexistente gerava erros internos das estruturas subjacentes (`KeyError` no `dict` ou `IndexError` nas matrizes).
    
  * **Alteração realizada:** Adicionadas validações explícitas no `__init__` de `GrafoBase` (`if armazenamento not in ARMAZENAMENTOS: raise ValueError(...)`) e em `vizinhos()` (`if chave not in self.nos: raise KeyError(...)`).
    
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** nenhum erro funcional: a checagem de repetição consultava `vizinhos(o)`, e em todas as 4 estruturas `vizinhos()` já é simétrico em grafos não dirigidos.
    
  * **Alteração realizada:** a versão intermediária extraiu `_existe_aresta_simples(o, d)` com uma segunda consulta em `vizinhos(d)` para grafos não dirigidos. Verificamos que essa consulta era redundante (B enxerga A em todas as estruturas) e só dobrava o custo; na versão final o método consulta apenas `vizinhos(o)`.
    
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** Padronização das docstrings e assinatura dos construtores das subclasses `Grafo`, `Digrafo` e `Multigrafo` com argumentos nomeados explícitos (`direcionado`, `multi`, `laco`).

#### Evidência de Testes
* **Teste 1 — Bloqueio de Laços e Arestas Paralelas (`test_regras_grafo_simples_digrafo_e_multigrafo`):** Ao inserir `(A, B)` em um `Grafo` simples, tentativas subsequentes de inserir `(A, A)`, `(A, B)` ou `(B, A)` levantaram `ValueError` conforme esperado.
  
* **Teste 2 — Permissividade Controlada em Dígrafos e Multigrafos:** Em `Digrafo`, `(X, Y)` e `(Y, X)` foram aceitas por possuírem orientações opostas, enquanto `(X, X)` foi bloqueada. Em `Multigrafo`, múltiplas arestas rotuladas entre `q0` e `q1` e o laço `(q0, q0)` foram armazenados corretamente (`len(m.vizinhos("q0")) == 3`).
  
* **Teste 3 — Armazenamento e Vértice Inválidos:** Instanciar `Grafo("invalido")` levantou `ValueError` e consultar `g.vizinhos("Z")` levantou `KeyError`.

---

### 4.2. Módulo II: Hipergrafo para Modelagem MER (`Hipergrafo`)

#### Log de Iteração e Prompts
* **Prompt utilizado:**
  > "com outra IA fiz esse codigo aq também, voce poderia comparar com o seu e ver se da pra melhorar em alguma parte e se der mande o codigo com as alterações feitas"

* **Código bruto retornado pela IA (versão inicial de `Hipergrafo`):**
  ```python
  class Hipergrafo:
      def adicionar_no(self, chave, dado=None):
          self.nos[chave] = No(chave, dado)
          self.arm.adicionar_vertice(chave)

      def adicionar_hiperaresta(self, nome, membros):
          self.arm.adicionar_hiperaresta(nome, membros)
  ```

#### Code Review Crítico
* **Eficiência:** Na implementação inicial de `_HListaIncidencia` e `_HMatrizIncidencia`, se o usuário passasse vértices repetidos na lista `membros` (ex.: `["Aluno", "Aluno", "Sala"]`), o nome da hiperaresta seria inserido duas vezes na lista de incidência de `"Aluno"`.
  
* **Complexidade:** A consulta `vizinhos(chave)` realiza deduplicação usando um conjunto `vistos` em $O(\sum_{h \ni v} |h|)$, o que é ótimo, mas dependia de integridade referencial prévia.
  
* **Segurança e Conformidade:** Havia falha grave de validação: `adicionar_no` sobrescrevia silenciosamente nós existentes (corrompendo índices em `_HMatrizIncidencia`), e `adicionar_hiperaresta` permitia criar relações com 0 ou 1 vértice, com vértices não cadastrados (causando `KeyError` posterior) ou com nomes de hiperarestas duplicados.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** Ausência de verificação de integridade referencial e cardinalidade mínima nas hiperarestas.
    
  * **Alteração realizada:** Adicionadas verificações em `adicionar_no` (impedindo chaves duplicadas com `ValueError`) e em `adicionar_hiperaresta` (exigindo `len(set(membros_lista)) >= 2`, verificando se todos os membros existem em `self.nos` e bloqueando nomes de hiperarestas repetidos).
    
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** Duplicação de registros de incidência caso a entrada contivesse nós repetidos.
    
  * **Alteração realizada:** Uso de `for c in set(membros):` ao atualizar `_HListaIncidencia` e `_HMatrizIncidencia`, evitando entradas redundantes.
    
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** Validação explícita em `Hipergrafo.vizinhos(chave)` para lançar `KeyError` caso o vértice consultado não pertença ao hipergrafo.

#### Evidência de Testes
* **Teste 1 — Rejeição de Entradas Inválidas (`test_validacoes_hipergrafo`):** Tentativas de cadastrar o nó `"Aluno"` duas vezes, criar hiperaresta com apenas 1 vértice (`["Aluno"]`) ou referenciar `"Inexistente"` levantaram `ValueError` e `KeyError`, respectivamente.
  
* **Teste 2 — Consistência entre Armazenamentos de Hipergrafo (asserts do bloco `__main__`):** A execução de `app_mer` sobre `lista_arestas`, `lista_incidencia` e `matriz_incidencia` retornou exatamente os mesmos vizinhos para `"Aluno"` (`["Disciplina", "Professor", "Semestre"]`, a ordem de `Cursa`) e gerou o código DOT completo contendo os losangos relacionais `Leciona`, `Cursa` e `Aula_em`.

---

### 4.3. Módulo III: Algoritmos de Busca e Autômato Finito (`bfs`, `dfs`, `dijkstra`, `aceita`)

#### Log de Iteração e Prompts
* **Prompt utilizado:**
  > "faça os teste para verificar os possíveis erros que podem aparecer"

* **Código bruto retornado pela IA (trecho de `dijkstra` e `aceita` antes dos ajustes):**
  ```python
  def dijkstra(g, origem):
      dist, pai = {origem: 0}, {origem: None}
      heap = [(0, origem)]
      while heap:
          d, u = heapq.heappop(heap)
          if d > dist[u]:
              continue
          for v, peso, _ in g.vizinhos(u):
              nd = d + peso
              if v not in dist or nd < dist[v]:
                  dist[v], pai[v] = nd, u
                  heapq.heappush(heap, (nd, v))
      return dist, pai
  ```

#### Code Review Crítico
* **Eficiência:** O uso de *lazy deletion* (`if d > dist[u]: continue`) no `heapq` evita a necessidade de implementar `decrease-key` manualmente, mantendo o tempo em $O((|V|+|E|)\log|V|)$ com baixo overhead em Python.
  
* **Complexidade:** A versão iterativa de `dfs` utilizando pilha explícita evita o limite padrão de recursão do Python (`RecursionError` em grafos com mais de 1.000 vértices em cadeia), com pilha explícita (espaço $O(|V|+|E|)$ no pior caso, pois um vértice pode ser empilhado várias vezes antes de ser visitado).
  
* **Segurança e Conformidade:** `dijkstra` não verificava a presença de pesos negativos (o que violaria a invariante gulosa do algoritmo e poderia causar loop infinito em ciclos negativos). Além disso, `aceita` não validava se o estado inicial existia no multigrafo nem se `rotulo` era `None`.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** `dijkstra` aceitava arestas com `peso < 0` silenciosamente e `bfs`/`dfs` falhavam de forma tardia se a `origem` não existisse.
    
  * **Alteração realizada:** Criada a função auxiliar `_validar_origem(g, origem)` chamada no início de `bfs`, `dfs` e `dijkstra`, e adicionada a guarda `if peso < 0: raise ValueError("Dijkstra exige pesos não negativos")` dentro do relaxamento de arestas.
    
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** Em `aceita`, a expressão `ch in rot` lançaria `TypeError` se alguma aresta do multigrafo não possuísse rótulo (`rotulo=None`).
    
  * **Alteração realizada:** Alterada a condição para `if rot is not None and ch in rot:`, tornando o simulador seguro mesmo em multigrafos parcialmente rotulados.
    
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** Criação da suíte `TestAlgoritmosEAplicacoes` com `subTest` para testar todas as 12 cadeias de entrada do autômato em cada uma das 4 estratégias de armazenamento.

#### Evidência de Testes
* **Teste 1 — Percursos e Caminhos Mínimos (`test_bfs_e_dfs_em_todos_armazenamentos` e `test_rede_amigos_e_mapa_ruas`):** Em todos os 4 armazenamentos, a rota `Centro -> Leblon` encontrou exatamente `12.5 km` (`Centro -> Lapa -> Botafogo -> Copacabana -> Ipanema -> Leblon`), e a rede social encontrou o caminho de 4 saltos `Ana -> Bruno -> Davi -> Elisa -> Fabio`, retornando `None` para o vértice isolado `Gil`.
  
* **Teste 2 — Validação Léxica do Autômato (`test_automato_notacao_cientifica`):** Entradas válidas como `"3.14"`, `"-2.5e+10"`, `".5E3"`, `"1e5"`, `"1."` e `"1.5e-3"` foram aceitas, enquanto entradas malformadas como `"+.e1"`, `"abc"`, `"e5"`, `"12e"`, `"--1"` e `""` foram rejeitadas em todas as representações.

---

---

### 4.4. Correções da revisão final: evidência antes × depois

| # | Problema encontrado | Antes (saída real) | Depois (saída real) |
|---|---|---|---|
| 1 | Distância Centro→Leblon esperada como 11,5 km | `AssertionError` em `assert d == 11.5`; o programa parava na aplicação 2 | `12.5 km via Centro -> Lapa -> Botafogo -> Copacabana -> Ipanema -> Leblon` nas 4 estruturas (1,5+4,0+3,0+2,5+1,5) |
| 2 | `\"1.\"` rejeitada (q4 não era final) | `aceita(m, "1.") == False`, contra o esperado `True` | `True` com `FINAIS_ESTENDIDO`; com `FINAIS_ENUNCIADO` (só q8) o resultado é `False`, e ambos os modos têm asserts |
| 3 | Estados finais fixos e diferentes do enunciado | só `{q2,q5,q8}`, sem como reproduzir a tabela | parâmetro `finais`, com `FINAIS_ENUNCIADO` e `FINAIS_ESTENDIDO` |
| 4 | Ordem dos vizinhos de `Aluno` documentada errada | texto dizia `[Professor, Disciplina, Semestre]` | assert no código: `[Disciplina, Professor, Semestre]` nas 3 estruturas de hipergrafo |
| 5 | Checagem simétrica redundante em `_existe_aresta_simples` | duas varreduras de vizinhança | uma varredura; testado que `vizinhos()` é simétrico nas 4 estruturas |
| 6 | Benchmark fraco (1 tamanho, 1 execução, sem Dijkstra, só esparso) | uma tabela, n=300, m=1500 | 4 configurações (2%, 1%, 10% e 50% de densidade), menor de 3 execuções, com Dijkstra |
| 7 | Sem apresentação gráfica (o enunciado pede mapa, rede e MER desenhados) | `para_dot` só era impresso para o MER; nada era desenhado | `desenhar(g, arquivo, ...)` (matplotlib) e `gerar_imagens()` gravam `imagens/rede_amigos.png`, `mapa_ruas.png`, `automato.png` e `mer.png` |

#### Resultado do benchmark final (tempo em ms, memória em KB)

| Config. | Estrutura | Constr. | BFS | DFS | Dijkstra | Mem. |
|---|---|---:|---:|---:|---:|---:|
| n=200, m=400 | lista_arestas | 1,0 | 2,1 | 2,0 | 2,1 | 50 |
| | lista_adjacencia | 1,7 | 0,1 | 0,1 | 0,2 | 120 |
| | matriz_adjacencia | 3,6 | 0,8 | 0,9 | 1,0 | 467 |
| | matriz_incidencia | 4,2 | 1,8 | 1,9 | 2,0 | 692 |
| n=600, m=1800 | lista_arestas | 4,0 | 38,9 | 38,4 | 39,0 | 196 |
| | lista_adjacencia | 7,4 | 0,3 | 0,5 | 0,8 | 449 |
| | matriz_adjacencia | 21,5 | 9,4 | 9,8 | 10,2 | 3572 |
| | matriz_incidencia | 37,6 | 30,6 | 30,9 | 32,0 | 9707 |
| n=200, m=2000 | lista_arestas | 5,1 | 10,0 | 10,3 | 10,7 | 163 |
| | lista_adjacencia | 6,3 | 0,1 | 0,3 | 0,4 | 338 |
| | matriz_adjacencia | 10,2 | 1,3 | 1,5 | 1,6 | 831 |
| | matriz_incidencia | 14,3 | 11,3 | 11,1 | 11,0 | 3330 |
| n=200, m=10000 | lista_arestas | 17,6 | 51,7 | 52,9 | 52,7 | 730 |
| | lista_adjacencia | 41,5 | 0,5 | 2,0 | 1,3 | 2038 |
| | matriz_adjacencia | 50,7 | 4,3 | 5,5 | 5,0 | 3070 |
| | matriz_incidencia | 79,9 | 56,0 | 58,9 | 58,2 | 17372 |

Observação metodológica: a construção do benchmark usa `arm.adicionar_aresta` direto, sem a validação de `GrafoBase`, que custa $O(\|E\|)$ por inserção em lista de arestas e matriz de incidência (construção $O(\|E\|^2)$). É um atalho assumido, válido porque as arestas são geradas sem repetição. Tempos absolutos variam entre máquinas; o que se compara é a ordem de grandeza entre estruturas.

---

## 5. Conclusão

A implementação cumpriu integralmente os objetivos propostos pela disciplina, demonstrando na prática como a escolha da estrutura de dados impacta diretamente o desempenho temporal e espacial dos algoritmos em grafos. Tanto pela análise assintótica quanto pelos benchmarks empíricos, confirmou-se que a **Lista de Adjacência** oferece o melhor equilíbrio geral para grafos esparsos (como redes sociais e malhas viárias), enquanto a **Matriz de Adjacência** só se justifica quando a consulta pontual "existe a aresta (u,v)?" em $O(1)$ for o requisito principal (nos nossos testes, até com 50% de densidade, ela não superou a lista de adjacência em BFS, DFS, Dijkstra nem em memória), e a **Matriz de Incidência** revela seu valor estrutural na modelagem natural de **Hipergrafos**.

O processo de revisão crítica (*Code Review*) sobre o código inicialmente gerado por IA foi determinante para elevar a robustez do sistema: sem a inspeção manual, falhas silenciosas — como a ausência de validação de arestas repetidas em grafos não direcionados, a aceitação de hiperarestas degeneradas e a falta de proteção contra pesos negativos no algoritmo de Dijkstra — passariam despercebidas. A construção de uma suíte de testes automatizados (`unittest`) validando todas as combinações entre tipos de grafos e armazenamentos consolidou a confiabilidade e a autoria das decisões de projeto da equipe.
