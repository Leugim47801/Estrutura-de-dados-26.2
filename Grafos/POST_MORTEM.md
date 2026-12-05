## 1. Arquitetura e Divisão de Módulos

O projeto foi estruturado de forma modular para separar as representações de armazenamento da lógica de negócio dos grafos, dos algoritmos de busca e dos testes automatizados. Essa divisão garante baixo acoplamento e permite que qualquer algoritmo opere independentemente da estrutura de dados subjacente escolhida para guardar as relações.

* **`testegrafos_melhorado.py` (Núcleo da Aplicação):**
  
  * **Camada de Dados Básicos (`No` e `Aresta`):** Utiliza `__slots__` para otimizar a alocação de memória. `No` armazena a chave identificadora, uma referência ao registro de dado (`dado`) e o atributo booleano `final` (para estados de aceitação em autômatos). `Aresta` encapsula `origem`, `destino`, `peso` e `rotulo`.
  * **Camada de Armazenamento (`Armazenamento` e subclasses):** Implementa o padrão *Strategy* por meio da classe abstrata `Armazenamento`, definindo uma interface única (`adicionar_vertice`, `adicionar_aresta`, `vizinhos`, `arestas`) para as quatro representações exigidas: `ListaArestas`, `ListaAdjacencia`, `MatrizAdjacencia` e `MatrizIncidencia`.
    
  * **Camada de Abstração de Grafos (`GrafoBase`, `Grafo`, `Digrafo`, `Multigrafo` e `Hipergrafo`):** Define as regras topológicas de cada tipo de grafo (direção, laços, arestas paralelas e hiperarestas $n$-árias) e delega a persistência das ligações à estratégia de armazenamento instanciada, além de fornecer exportação gráfica via linguagem DOT (`para_dot`).
    
  * **Camada de Algoritmos (`bfs`, `dfs`, `caminho`, `dijkstra`):** Funções independentes que consomem apenas o método `.vizinhos()` dos grafos, permitindo executar os mesmos percursos em todas as representações.
    
  * **Camada de Aplicações e Benchmark:** Implementa os quatro cenários propostos no enunciado (rede de amizades, mapa de ruas ponderado, autômato finito para notação científica e diagrama MER via hipergrafo) e uma rotina de `benchmark` utilizando `time.perf_counter()` e `tracemalloc`.
    
* **`test_grafos.py` (Suíte de Testes Automatizados):** Módulo dedicado construído com `unittest`, responsável por validar regras de restrição estrutural, tratamento de exceções, consistência entre armazenamentos e casos de borda das aplicações.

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
| `bfs` / `dfs` (com Lista Adj.) | $O(\|V\| + \|E\|)$ | $O(\|V\|)$ | Cada vértice e cada aresta são visitados no máximo uma vez; com matrizes sobe para $O(\|V\|^2)$ ou $O(\|V\| \cdot \|E\|)$. |
| `dijkstra` (com Lista Adj.) | $O((\|V\| + \|E\|) \log \|V\|)$ | $O(\|V\| + \|E\|)$ | Uso de heap binário (`heapq`) com descarte preguiçoso de entradas desatualizadas. |
| `aceita` (Autômato, string len $L$) | $O(L)$ / $O(L \cdot d_{\max})$ | $O(1)$ auxiliar | Como o grau de saída por estado é constante ($\le 3$), a validação ocorre em tempo linear $O(L)$. |

---

## 3. Problemas e Observações Durante o Desenvolvimento

* **Suporte a Arestas Paralelas na Matriz de Adjacência:** Uma matriz de adjacência tradicional armazena apenas um número (peso ou `0/1`) por célula $(i, j)$, o que sobrescreveria transições paralelas no `Multigrafo` (como `+` e `-` indo de `q0` para `q1` no autômato). Contornamos isso armazenando uma lista de tuplas `(peso, rotulo)` em cada célula ocupada.
  
* **Inconsistência Tipográfica na Tabela do Autômato no Enunciado:** Na extração textual do PDF da tarefa, os caracteres de ponto decimal (`.`) apareceram corrompidos como `?` ou `!!` em algumas transições, e apenas `q8` estava marcado explicitamente como final na tabela resumida (o que rejeitaria números sem expoente como `"3.14"`). Durante os testes, ajustamos o símbolo de transição para `.` e definimos os estados finais como `{"q2", "q5", "q8"}` para aceitar tanto decimais simples quanto notação científica completa.
  
* **Resultados Empíricos do Benchmark ($n = 300$, $m = 1500$):** Nos experimentos de desempenho, a `ListaAdjacencia` apresentou o menor tempo de execução em `BFS` e `DFS` e o menor consumo de memória. A `MatrizIncidencia` apresentou o pior desempenho tanto em tempo de construção/busca quanto em alocação de memória devido ao redimensionamento contínuo de $|V| \times |E|$ colunas.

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
  * **Problema inicial:** A checagem de arestas repetidas considerava apenas a lista de saída de `o`.
    
  * **Alteração realizada:** Extraído o método auxiliar `_existe_aresta_simples(o, d)` que verifica ambos os sentidos quando `self.direcionado` é `False`, garantindo simetria semântica para grafos simples não direcionados.
    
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
  
* **Teste 2 — Consistência entre Armazenamentos de Hipergrafo (`test_mer_e_benchmark`):** A execução de `app_mer` sobre `lista_arestas`, `lista_incidencia` e `matriz_incidencia` retornou exatamente os mesmos vizinhos para `"Aluno"` (`["Professor", "Disciplina", "Semestre"]`) e gerou o código DOT completo contendo os losangos relacionais `Leciona`, `Cursa` e `Aula_em`.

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
  
* **Complexidade:** A versão iterativa de `dfs` utilizando pilha explícita evita o limite padrão de recursão do Python (`RecursionError` em grafos com mais de 1.000 vértices em cadeia), mantendo espaço $O(|V|)$.
  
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
* **Teste 1 — Percursos e Caminhos Mínimos (`test_bfs_e_dfs_em_todos_armazenamentos` e `test_rede_amigos_e_mapa_ruas`):** Em todos os 4 armazenamentos, a rota `Centro -> Leblon` encontrou exatamente `11.5 km` (`Centro -> Lapa -> Botafogo -> Copacabana -> Ipanema -> Leblon`), e a rede social encontrou o caminho de 4 saltos `Ana -> Bruno -> Davi -> Elisa -> Fabio`, retornando `None` para o vértice isolado `Gil`.
  
* **Teste 2 — Validação Léxica do Autômato (`test_automato_notacao_cientifica`):** Entradas válidas como `"3.14"`, `"-2.5e+10"`, `".5E3"`, `"1e5"`, `"1."` e `"1.5e-3"` foram aceitas, enquanto entradas malformadas como `"+.e1"`, `"abc"`, `"e5"`, `"12e"`, `"--1"` e `""` foram rejeitadas em todas as representações.

---

## 5. Conclusão

A implementação cumpriu integralmente os objetivos propostos pela disciplina, demonstrando na prática como a escolha da estrutura de dados impacta diretamente o desempenho temporal e espacial dos algoritmos em grafos. Tanto pela análise assintótica quanto pelos benchmarks empíricos, confirmou-se que a **Lista de Adjacência** oferece o melhor equilíbrio geral para grafos esparsos (como redes sociais e malhas viárias), enquanto a **Matriz de Adjacência** justifica seu custo $O(|V|^2)$ apenas em grafos densos ou consultas frequentes de adjacência pontual, e a **Matriz de Incidência** revela seu valor estrutural na modelagem natural de **Hipergrafos**.

O processo de revisão crítica (*Code Review*) sobre o código inicialmente gerado por IA foi determinante para elevar a robustez do sistema: sem a inspeção manual, falhas silenciosas — como a ausência de validação de arestas repetidas em grafos não direcionados, a aceitação de hiperarestas degeneradas e a falta de proteção contra pesos negativos no algoritmo de Dijkstra — passariam despercebidas. A construção de uma suíte de testes automatizados (`unittest`) validando todas as combinações entre tipos de grafos e armazenamentos consolidou a confiabilidade e a autoria das decisões de projeto da equipe.
