
## 1. Arquitetura e Divisão de Módulos

O projeto está organizado na pasta "Estruturas Hierárquicas", que contém dois itens: abbsbd.py, que contém a implementação do programa; e este POST_MORTEM.md, destinado ao relatório de análise crítica do desenvolvimento.

A implementação foi concentrada no arquivo abbsbd.py, que reúne as classes e funções necessárias para o funcionamento do projeto. Apesar de estarem no mesmo arquivo, as funcionalidades foram organizadas em partes distintas, separando a implementação da Árvore Binária de Busca, o gerenciamento do arquivo de registros e o catálogo de índices do sistema.

Essa organização permite distinguir as responsabilidades de cada componente: a ABB é responsável pelas operações de busca e organização dos dados; o gerenciador de arquivos cuida do armazenamento e da recuperação dos registros; e o catálogo administra os diferentes índices associados aos campos dos registros.

A decisão de manter a implementação em um único arquivo simplificou a integração entre as estruturas e concentrou o desenvolvimento em um local, embora uma divisão em módulos separados pudesse facilitar a manutenção e a expansão do projeto.


```text
Estruturas Hierárquicas/
├── abbsdb.py          
└── POST_MORTEM.md
```
---

## 2. Descrição das Estruturas, Rotinas e Complexidade (Tempo e Espaço)

### 2.1. Estruturas de Dados Implementadas
* **Registro**: Representa os dados de uma pessoa, contendo CPF, nome e data de nascimento. Também possui o atributo campo_chave, que define qual campo será utilizado na ordenação da ABB. Os métodos __lt__ e __eq__ permitem comparar registros de acordo com essa chave.

* **NoABB**: Representa cada nó da Árvore Binária de Busca. Armazena um dado e duas referências, uma para o filho à esquerda e outra para o filho à direita.

* **ArvoreBinariaBusca**: Implementa a ABB de forma independente dos nós. Possui métodos para inserção, busca, remoção, cópia e deleção da árvore, além dos percursos em pré-ordem, em ordem, pós-ordem, largura e profundidade. A implementação utiliza operações recursivas para algumas dessas funções e não realiza balanceamento automático.

* **EntradaIndice**: Armazena uma chave de indexação e uma lista com os números das linhas do arquivo associados a ela. Essa estrutura permite que diferentes registros possuam o mesmo valor em determinado campo, sem a necessidade de criar nós separados para cada ocorrência.

* **GerenciadorArquivoSBD**: Responsável pela manipulação do arquivo de registros. Implementa operações de inserção ao final, leitura de uma linha específica, remoção lógica e iteração pelos registros sem carregar o arquivo inteiro na memória.

* **CatalogoIndicesSBD**: Gerencia os índices associados aos diferentes campos dos registros. Mantém uma ABB para cada campo indexado e oferece operações de criação de índices, inserção, busca, remoção e exportação dos registros em ordem.

### 2.2. Descrição das Rotinas das Aplicações
* **Sistema de Indexação em SBD**: A ABB é utilizada como estrutura de indexação de um arquivo de registros em formato TXT ou CSV. O GerenciadorArquivoSBD realiza a leitura e a escrita dos dados, enquanto o CatalogoIndicesSBD mantém as árvores responsáveis pela organização das chaves.

Na inserção, o registro é acrescentado ao final do arquivo e sua chave é adicionada aos índices existentes, juntamente com o número da linha correspondente. Na busca, primeiro é consultada a ABB; caso a chave seja encontrada, o número da linha é utilizado para recuperar diretamente o registro no arquivo por meio de seek().

A remoção é realizada de forma lógica: a linha correspondente é preenchida com espaços, sem deslocar os registros seguintes, e sua referência é retirada dos índices. Para campos com valores repetidos, a classe EntradaIndice mantém todas as linhas associadas à mesma chave.

Por fim, a exportação ordenada utiliza o percurso em ordem da ABB, recuperando os registros correspondentes e gravando-os em um novo arquivo.

### 2.3. Tabela de Complexidade Assintótica (Tempo e Espaço)

Considere n como a quantidade de nós da ABB, h como sua altura, k como a quantidade de registros associados a uma chave e N como a quantidade de registros no arquivo. Como a árvore não possui balanceamento automático, sua altura pode variar de aproximadamente log(n) até n.

| Estrutura / Operação              | Complexidade de Tempo (Melhor / Pior Caso) | Complexidade de Espaço Auxiliar | Observações                                                                                                                             |
| --------------------------------- | ------------------------------------------ | ------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| `Busca na ABB`                    | $O(1) / O(N)$                              | $O(1)$                          | No melhor caso, a chave está na raiz; no pior, a árvore está degenerada.                                                                |
| `Inserção na ABB`                 | $O(1) / O(N)$                              | $O(h)$                          | Percorre a árvore até encontrar a posição de inserção. A implementação recursiva utiliza espaço proporcional à altura $h$.              |
| `Remoção na ABB`                  | $O(1) / O(N)$                              | $O(h)$                          | Depende da busca pelo nó e de seu caso de remoção. A implementação é recursiva.                                                         |
| `Percursos em profundidade`       | $O(N) / O(N)$                              | $O(h)$                          | Cada nó é visitado uma vez. O espaço auxiliar depende da altura da árvore.                                                              |
| `Percurso em largura (BFS)`       | $O(N) / O(N)$                              | $O(N)$                          | Cada nó é visitado uma vez; utiliza uma fila que pode armazenar vários nós simultaneamente.                                             |
| `Cópia da ABB`                    | $O(N) / O(N)$                              | $O(N)$                          | Todos os nós são percorridos e recriados na árvore copiada.                                                                             |
| `Inserção no arquivo`             | $O(1) / O(1)$                              | $O(1)$                          | Utiliza append para adicionar o registro ao final do arquivo, considerando registros de tamanho fixo.                                   |
| `Leitura de uma linha do arquivo` | $O(1) / O(1)$                              | $O(1)$                          | Utiliza acesso direto à posição correspondente, por meio de `seek`, considerando tamanho fixo dos registros.                            |
| `Remoção lógica de uma linha`     | $O(1) / O(1)$                              | $O(1)$                          | A linha é sobrescrita com espaços, sem deslocar os registros seguintes.                                                                 |
| `Criação de índice`               | $O(N \log N) / O(N^2)$                     | $O(N)$                          | Insere os registros na ABB. O pior caso ocorre quando a árvore fica degenerada.                                                         |
| `Busca por índice`                | $O(1+k) / O(N+k)$                          | $O(k)$                          | Busca a chave na ABB e recupera as $k$ linhas associadas a ela.                                                                         |
| `Exportação ordenada`             | $O(N) / O(N)$                              | $O(N)$                          | Percorre a ABB em ordem e recupera os registros correspondentes no arquivo. O percurso em ordem materializa uma lista com os elementos. |

**Observações:**

- $N$ representa o número de nós ou registros, $h$ representa a altura da ABB e $k$ representa a quantidade de linhas associadas a uma chave.
- A ABB implementada não é balanceada. Por isso, operações como busca, inserção e remoção podem chegar a $O(N)$ no pior caso.
- As complexidades de acesso ao arquivo consideram o modelo teórico em que `seek` e a leitura de um registro de tamanho fixo têm custo constante. Na prática, o tempo de I/O depende do armazenamento utilizado.

---

## 3. Problemas e Observações Durante o Desenvolvimento

* **[Problema / Observação 1]:** [Descreva o desafio técnico encontrado — ex.: manipulação de ponteiros, casos de borda, gerenciamento de memória, restrições da linguagem — e como foi contornado.]
* **[Problema / Observação 2]:** [Descreva outro ponto relevante observado durante a implementação ou integração entre módulos.]

---

## 4. Post-Mortem do Uso de Inteligência Artificial

### 4.1. [Módulo / Problema I: Nome]

#### Log de Iteração e Prompts
* **Prompt utilizado (Iteração 1):**
  > [Cole aqui o prompt exato enviado à IA]

* **Código bruto retornado pela IA (Iteração 1):**
  ```python
  # Cole aqui o fragmento de código bruto devolvido pela IA antes de qualquer modificação manual
  ```

* **Prompt utilizado (Iteração 2 — se houver):**
  > [Cole aqui o prompt de ajuste/refinamento enviado à IA]

* **Código bruto retornado pela IA (Iteração 2 — se houver):**
  ```python
  # Cole aqui o fragmento de código bruto da segunda iteração
  ```

#### Code Review Crítico
* **Eficiência:**
  * [Identifique gargalos de desempenho, loops desnecessários, overhead de I/O ou uso inadequado das estruturas.]
* **Complexidade:**
  * [Analise a complexidade do código gerado pela IA e aponte onde ela ficou pior do que o esperado.]
* **Segurança e Conformidade:**
  * [Aponte falhas lógicas, vazamentos de referência/memória, falta de validação de índices/entradas ou descumprimento de restrições do enunciado.]

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** [Descreva o que faltava ou falhava no código bruto.]
  * **Alteração realizada:** [Explique as exceções e validações adicionadas manualmente.]
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** [Descreva a ineficiência ou desvio estrutural.]
  * **Alteração realizada:** [Explique como a estrutura ou algoritmo foi reescrito.]
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** [Detalhe melhorias em métodos de apoio, ponteiros ou legibilidade.]

#### Evidência de Testes
* **Teste 1 — [Nome do Caso de Teste]:** [Descreva o cenário testado e o resultado obtido comprovando a correção.]
* **Teste 2 — [Nome do Caso de Teste]:** [Descreva o cenário testado e o resultado obtido comprovando a correção.]
* **Teste 3 — [Nome do Caso de Teste]:** [Descreva o cenário de erro/borda testado e o comportamento esperado.]

---

### 4.2. [Módulo / Problema II: Nome]

#### Log de Iteração e Prompts
* **Prompt utilizado:**
  > [Cole aqui o prompt exato enviado à IA]

* **Código bruto retornado pela IA:**
  ```python
  # Cole aqui o fragmento de código bruto devolvido pela IA antes de qualquer modificação manual
  ```

#### Code Review Crítico
* **Eficiência:** [Análise]
* **Complexidade:** [Análise]
* **Segurança e Conformidade:** [Análise]

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** [Descrição]
  * **Alteração realizada:** [Descrição]
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** [Descrição]
  * **Alteração realizada:** [Descrição]
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** [Descrição]

#### Evidência de Testes
* **Teste 1 — [Nome do Caso de Teste]:** [Descrição e resultado]
* **Teste 2 — [Nome do Caso de Teste]:** [Descrição e resultado]

---

### 4.3. [Módulo / Problema III: Nome]

#### Log de Iteração e Prompts
* **Prompt utilizado:**
  > [Cole aqui o prompt exato enviado à IA]

* **Código bruto retornado pela IA:**
  ```python
  # Cole aqui o fragmento de código bruto devolvido pela IA antes de qualquer modificação manual
  ```

#### Code Review Crítico
* **Eficiência:** [Análise]
* **Complexidade:** [Análise]
* **Segurança e Conformidade:** [Análise]

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** [Descrição]
  * **Alteração realizada:** [Descrição]
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** [Descrição]
  * **Alteração realizada:** [Descrição]
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** [Descrição]

#### Evidência de Testes
* **Teste 1 — [Nome do Caso de Teste]:** [Descrição e resultado]
* **Teste 2 — [Nome do Caso de Teste]:** [Descrição e resultado]

---

## 5. Conclusão

[Apresente uma síntese dos resultados alcançados, avaliando o desempenho das estruturas implementadas, os principais aprendizados técnicos da equipe e o impacto da revisão crítica sobre o código gerado com apoio de IA.]
