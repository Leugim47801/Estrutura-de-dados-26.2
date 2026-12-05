
## 1. Arquitetura e Divisão de Módulos

O projeto está organizado na pasta "Estruturas Hierárquicas", que contém dois itens: abbsbd.py, que contém a implementação do programa; e este POST_MORTEM.md, destinado ao relatório de análise crítica do desenvolvimento.

Apesar de concentrar o código em um único arquivo para facilitar a execução, os testes e eventuais alterações durante as atividades presenciais em sala, a implementação foi estruturada em três camadas bem definidas:

1. **Núcleo da Árvore Binária de Busca (`Registro`, `NoABB`, `ArvoreBinariaBusca`):** modelagem dos registros com campo de ordenação configurável e operador `<` (`__lt__`), classe independente para o nó (`NoABB`) e classe para a árvore (`ArvoreBinariaBusca`) com construtores, cópia profunda, inserção, remoção, deleção em pós-ordem e percursos.
2. **Gerenciamento de Arquivo em Disco (`GerenciadorArquivoSBD`):** manipulação de registros em arquivo `.TXT` ou `.CSV` de tamanho fixo por linha, com inserção ao final em $O(1)$, remoção sem deslocamento de linhas e leitura direta por deslocamento (`seek`), sem carregar o arquivo inteiro na memória principal.
3. **Catálogo de Índices (`EntradaIndice`, `CatalogoIndicesSBD`):** gerenciamento de múltiplas ABBs indexando diferentes campos dos registros, com suporte a chaves repetidas e exportação ordenada via percurso em ordem simétrica.



```text
Estruturas Hierárquicas/
├── abbsbd.py          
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
* **Inserção em $O(1)$ e atualização de índices:** cada novo registro é anexado ao final do arquivo de dados (preservando os números de linha já existentes) e seu par `(chave, numero_linha)` é inserido em todas as ABBs ativas.
* **Remoção sem deslocamento de linhas:** ao apagar um registro, sua referência é removida das ABBs e a linha correspondente no arquivo é sobrescrita com espaços em branco (ou marcada como deletada), mantendo os índices das demais linhas intactos.
* **Consulta indexada com memória reduzida:** a busca consulta primeiro a ABB do campo selecionado. Caso a chave não esteja presente na árvore, informa imediatamente que o registro não existe sem consultar registros no arquivo de dados. Quando encontrada, recupera apenas a(s) linha(s) apontada(s) na ABB via `seek()`.
* **Exportação ordenada:** percorre a ABB do campo desejado em ordem simétrica (`percurso_em_ordem`), recupera os registros correspondentes no arquivo e grava um novo arquivo ordenado pela chave selecionada.
* **Múltiplos índices e tratamento de chaves repetidas:** permite criar índices distintos para qualquer campo do registro e agrupa múltiplas linhas sob a mesma chave na `EntradaIndice` quando há valores repetidos.


### 2.3. Tabela de Complexidade Assintótica (Tempo e Espaço)

Considere $n$ o número de nós na ABB, $h$ a altura da árvore (variando de $\approx \log n$ quando equilibrada até $n$ em árvore degenerada), $k$ a quantidade de linhas associadas a uma chave repetida e $N$ o número total de registros/linhas no arquivo.

| Estrutura / Operação | Complexidade de Tempo (Melhor / Pior Caso) | Complexidade de Espaço Auxiliar | Observações |
| :--- | :---: | :---: | :--- |
| `Busca na ABB` (`buscar`) | $O(1)$ / $O(h)$ até $O(n)$ | $O(1)$ | $O(1)$ na raiz; $O(h)$ em geral (percurso iterativo sem pilha auxiliar). |
| `Inserção na ABB` (`inserir`) | $O(1)$ / $O(h)$ até $O(n)$  | $O(h)$ | Posiciona o nó via `<`; a recursão utiliza pilha proporcional à altura $h$. |
| `Remoção na ABB` (`remover`) | $O(1)$ / $O(h)$ até $O(n)$ | $O(h)$ | Trata 0, 1 e 2 filhos, substituindo pelo sucessor em ordem quando há 2 filhos. |
| `Deleção da ABB` (`deletar`) | $O(n)$ / $O(n)$ | $O(h)$ | Percorre os nós em pós-ordem de forma iterativa com pilha, evitando `RecursionError`. |
| `Percursos` (pré, em ordem, pós, profundidade) | $O(n)$ / $O(n)$ | $O(h)$ | Visita cada nó exatamente uma vez; espaço proporcional à altura $h$. |
| `Percurso em largura` (`percurso_largura`) | $O(n)$ / $O(n)$ | $O(n)$ | Utiliza fila (`deque`) para percorrer a árvore nível a nível. |
| `Cópia da ABB` (`copiar`) | $O(n)$ / $O(n)$ | $O(h)$ | Clona nós e dados de maneira independente da árvore original. |
| `Inserção no arquivo` (`append_registro`) | $O(1)$ / $O(1)$ | $O(1)$ | Acrescenta o registro formatado ao final do arquivo sem deslocar linhas. |
| `Leitura de linha` (`ler_linha`) | $O(1)$ / $O(1)$ | $O(1)$ | Calcula o deslocamento a partir do tamanho fixo da linha e lê via `seek()`. |
| `Remoção sem deslocar linha` | $O(1)$ / $O(1)$ | $O(1)$ | Sobrescreve a linha no lugar com espaços/flag sem mover as demais linhas. |
| `Criação de índice` (`criar_indice`) | $O(N \log N)$ / $O(N^2)$ | $O(N)$ | Lê o arquivo em *streaming* e insere cada chave na ABB. |
| `Busca por índice` (`buscar_por_campo`) | $O(1 + k)$ / $O(h + k)$ | $O(k)$ | Se a chave não existe na ABB, encerra sem ler registros do arquivo de dados. |
| `Exportação ordenada` (`exportar_arquivo_ordenado`) | $O(N + k)$ / $O(N^2)$ | $O(N)$ | Percorre a ABB em ordem simétrica e grava o arquivo ordenado linha a linha. |

---


**Observações:**

- $N$ representa o número de nós ou registros, $h$ representa a altura da ABB e $k$ representa a quantidade de linhas associadas a uma chave.
- A ABB implementada não é balanceada. Por isso, operações como busca, inserção e remoção podem chegar a $O(N)$ no pior caso.
- As complexidades de acesso ao arquivo consideram o modelo teórico em que `seek` e a leitura de um registro de tamanho fixo têm custo constante. Na prática, o tempo de I/O depende do armazenamento utilizado.

---

## 3. Problemas e Observações Durante o Desenvolvimento

* **Tamanho fixo em caracteres vs. bytes em UTF-8:** ao fixar a largura de campos textuais como `nome` e utilizar caracteres acentuados em UTF-8, cada acento ocupa 2 bytes, o que pode ultrapassar a soma simples de caracteres da linha e desalinhar o cálculo de `offset` no `seek()`. A solução foi calcular e ajustar a linha diretamente em bytes exatos (`tamanho_linha_bytes`) sem quebrar caracteres multibyte no truncamento.
* **Preservação dos números de linha após remoções:** deslocar fisicamente as linhas seguintes após uma remoção invalidaria os números de linha armazenados nas ABBs de índice. Preencher a linha apagada com espaços em branco mantém os índices das demais linhas válidos sem reindexar todo o arquivo.
* **Chaves repetidas em índices secundários:** campos como `data_nascimento` podem se repetir em registros distintos. Agrupar as linhas na `EntradaIndice` evita nós duplicados de chave idêntica e permite recuperar todas as ocorrências.
* **Proteção contra sobrescrita de arquivos `.CSV`/`.TXT` existentes e restrição de memória:** verificou-se previamente a existência do arquivo antes de gerar registros padrão, e todas as leituras/escritas operam pontualmente por linha sem carregar o arquivo inteiro para uma lista em memória.

---

## 4. Post-Mortem do Uso de Inteligência Artificial

### 4.1. [Módulo / Problema I: Nome]

#### Log de Iteração e Prompts
* **Prompt utilizado (Iteração 1):**
  > Implemente em Python a Árvore Binária de Busca (ABB) separada da classe Nó, com classe Registro implementando `__lt__`, construtor vazio e via iteradores, cópia profunda, inserção, remoção, deleção em pós-ordem e os 5 percursos exigidos na Tarefa 06.
  
* **Código bruto retornado pela IA (Iteração 1 — fragmento representativo):**
  ```python
  class NoABB:
    def __init__(self, dado, esquerda=None, direita=None):
        self.dado = dado
        self.esquerda = esquerda
        self.direita = direita


  class ArvoreBinariaBusca:
    def __init__(self, iteravel=None):
        self.raiz = None
        if iteravel is not None:
            for item in iteravel:
                self.inserir(item)

    def deletar(self):
        self.raiz = self._deletar_pos_ordem(self.raiz)

    def _deletar_pos_ordem(self, no):
        if no is None:
            return None
        no.esquerda = self._deletar_pos_ordem(no.esquerda)
        no.direita = self._deletar_pos_ordem(no.direita)
        no.esquerda = None
        no.direita = None
        no.dado = None
        return None
  ```

* **Prompt utilizado (Iteração 2 — Refinamento de iteradores, docstrings e recursão):**
  > Aprimore a `ArvoreBinariaBusca` validando se `iteravel` é realmente iterável/iterator, evitando mutação parcial se falhar no meio, adicionando `__iter__`, esclarecendo os docstrings entre `percurso_profundidade()` e `percurso_pre_ordem()`, e substituindo `_deletar_pos_ordem` recursivo por limpeza iterativa para evitar `RecursionError`.


* **Código bruto retornado pela IA (Iteração 2):**
  ```python
  def deletar(self):
    """Remove todos os nós em pós-ordem de forma iterativa para evitar RecursionError."""
    self._deletar_pos_ordem_iterativo()
    self.raiz = None

  def _deletar_pos_ordem_iterativo(self):
      if self.raiz is None:
          return
      pilha = [(self.raiz, False)]
      while pilha:
          no, visitado = pilha.pop()
          if no is None:
              continue
          if not visitado:
              pilha.append((no, True))
              if no.direita is not None:
                  pilha.append((no.direita, False))
              if no.esquerda is not None:
                  pilha.append((no.esquerda, False))
          else:
              no.esquerda = no.direita = no.dado = None
  ```

#### Code Review Crítico
* **Eficiência:** a versão inicial utilizava recursão em `_deletar_pos_ordem`, o que pode causar `RecursionError` em Python caso a ABB fique muito profunda/degenerada.
* **Complexidade:** como a ABB não possui balanceamento automático, operações como busca, inserção e remoção operam em $O(h)$, podendo degradar para $O(n)$ no pior caso.
* **Segurança e Conformidade:** no construtor inicial, passar acidentalmente um único objeto `Registro` (não iterável) gerava um `TypeError` genérico, e uma falha no meio da iteração deixava a árvore parcialmente populada. Além disso, faltava distinguir explicitamente nos *docstrings* a travessia recursiva em pré-ordem da busca em profundidade iterativa com pilha.

#### Justificativa de Refatoração
* **Tratamento de Exceções e Validações:** adicionou-se `_popular_de_iteravel` validando iterabilidade com mensagem clara e restaurando `self.raiz` caso ocorra erro durante a inserção.
* **Ajustes de Desempenho e Estrutura:** substituiu-se a deleção recursiva por `_deletar_pos_ordem_iterativo` (usando pilha explícita) e implementou-se `__iter__` na `ArvoreBinariaBusca`.
* **Refinamento dos Métodos Auxiliares:** atualizaram-se os *docstrings* de `percurso_pre_ordem` e `percurso_profundidade` para deixar explícita a diferença entre a recursão clássica e o DFS iterativo com pilha.

#### Evidência de Testes
* **Teste 1 — Construtores, iteradores e cópia independente:** validou-se a criação de ABB vazia (`raiz is None`), inicialização a partir de listas/iteradores, rejeição de objetos não iteráveis com `TypeError` e independência após remover nós em `abb.copiar()`.
* **Teste 2 — Remoção (0, 1 e 2 filhos) e deleção em pós-ordem:** confirmou-se a reorganização correta da ABB nos três casos de remoção e a limpeza completa de referências em `deletar()`.
* **Teste 3 — Os 5 percursos:** conferiram-se as saídas de pré-ordem, em ordem (crescente pela chave), pós-ordem, largura e profundidade.

---

### 4.2. Índice em SBD, Múltiplos Índices e Exportação Ordenada

#### Log de Iteração e Prompts
* **Prompt utilizado (Iteração 1):**
  > Implemente o gerenciador de arquivo `.TXT`/`.CSV` de tamanho fixo e o catálogo de múltiplos índices ABB para a Tarefa 06, com inserção em $O(1)$, remoção sem deslocar linhas, busca via ABB sem carregar o arquivo inteiro em memória e exportação ordenada.
* **Código bruto retornado pela IA (Iteração 1):**
  ```python
  @property
  def tamanho_linha_bytes(self):
      return self.TAM_CPF + self.TAM_NOME + self.TAM_DATA + self.TAM_FLAG + 4

  def _formatar_linha(self, registro, deletado=False):
      cpf_fmt = str(registro.cpf)[: self.TAM_CPF].ljust(self.TAM_CPF)
      nome_fmt = str(registro.nome)[: self.TAM_NOME].ljust(self.TAM_NOME)
      data_fmt = str(registro.data_nascimento)[: self.TAM_DATA].ljust(self.TAM_DATA)
      flag_fmt = "D" if deletado else "A"
      return (
          f"{cpf_fmt}{self.DELIMITADOR}"
          f"{nome_fmt}{self.DELIMITADOR}"
          f"{data_fmt}{self.DELIMITADOR}"
          f"{flag_fmt}\n"
      )
  ```
* **Prompt utilizado (Iteração 2 — Verificação de CSV existente e alinhamento em bytes):**
  > Adicione a verificação prévia para não sobrescrever arquivos CSV existentes antes de criar com valores padrão e corrija o alinhamento de tamanho fixo da linha em bytes UTF-8.
  
* **Código bruto retornado pela IA (Iteração 2):**
  ```python
  @property
  caminho_txt = "texto.txt"

  # Verifica se o arquivo já existe sem usar 'import os':
  try:
      # Tenta abrir apenas para leitura; se existir, não altera nada
      with open(caminho_txt, "r", encoding="utf-8"):
          pass
  except FileNotFoundError:
      # Só entra aqui se o arquivo NÃO existir: cria o texto padrão inicial
      with open(caminho_txt, "w", encoding="utf-8") as f:
          f.write("Estrutura de dados em Python.\nPython usa listas encadeadas.")
  ```
#### Code Review Crítico
* **Eficiência:** o código evita carregar o arquivo inteiro em memória ao usar `seek()` e leitura pontual por linha, além de evitar consultar registros no arquivo quando a chave não existe na ABB.
* **Complexidade:** a busca por índice reduz o acesso ao disco de $O(N)$ para leitura direta $O(1)$ por linha encontrada após localizar a chave na ABB em $O(h)$.
* **Segurança e Conformidade:** na primeira versão, `.ljust()` contava caracteres em vez de bytes UTF-8; nomes com acentos ocupavam mais bytes que o previsto em `tamanho_linha_bytes`, podendo desalinhar leituras subsequentes com `seek()`. Também não havia verificação para evitar que o caractere delimitador aparecesse dentro dos dados.

#### Justificativa de Refatoração
* **Tratamento de Exceções e Validações:** adicionaram-se validações para extensão `.TXT`/`.CSV`, delimitador válido (sem conflito dentro dos valores dos campos) e checagem prévia de existência do arquivo (`preparar_arquivo_csv_padrao`) antes de gravar registros iniciais.
* **Ajustes de Desempenho e Estrutura:** criou-se `_ajustar_campo_bytes` para garantir largura fixa exata em bytes UTF-8 sem cortar caracteres multibyte no meio.
* **Refinamento dos Métodos Auxiliares:** consolidaram-se `apagar_linha_sem_deslocar` (preenchendo a linha com espaços em branco sem mover registros seguintes) e `exportar_arquivo_ordenado` via `percurso_em_ordem()`.

#### Evidência de Testes
* **Teste 1 — Busca inexistente e chaves repetidas:** verificou-se que buscar um CPF ausente retorna vazio sem ler registros no arquivo de dados, enquanto buscar uma data de nascimento compartilhada retorna todas as linhas associadas.
* **Teste 2 — Remoção sem deslocar linhas e preservação de CSV:** comprovou-se que apagar um registro preserva os números de linha dos registros posteriores, que o arquivo CSV existente não é sobrescrito em reexecuções e que o arquivo exportado sai ordenado pela chave escolhida.

---

## 5. Conclusão

A implementação da Árvore Binária de Busca desacoplada da classe de nó e sua aplicação como estrutura de indexação para arquivos de registros em `.TXT`/`.CSV` atenderam aos objetivos da Tarefa 06, evidenciando o ganho de consulta indexada frente à busca linear em disco e os cuidados necessários para lidar com múltiplos índices, chaves repetidas, remoção sem deslocamento de linhas e memória reduzida.

O uso de assistentes de IA acelerou a geração inicial das classes e rotinas de teste, mas a revisão crítica e a refatoração manual foram indispensáveis para corrigir falhas sutis — como o alinhamento de bytes UTF-8 no acesso direto via `seek()`, a prevenção de `RecursionError` na deleção em pós-ordem e a validação de entradas — consolidando o domínio técnico da equipe sobre a solução.
