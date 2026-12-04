## 1. Arquitetura e Divisão de Módulos

O projeto foi organizado em um módulo principal de estruturas de dados lineares e aplicações (`edl.py`) e uma suíte de testes automatizados (`test_edl.py`), mantendo o código coeso, autocontido e com convenção de posições iniciando em `1` (`1` = primeiro item). A separação em camadas isola a lógica de encadeamento e ponteiros da regra de negócio de cada aplicação, permitindo que filas e aplicações consumam a interface das estruturas sem manipular nós diretamente.

```text
projeto_edl/
├── edl.py          # Classe base abstrata, listas (simples, dupla, circular), filas e 3 aplicações
├── test_edl.py     # Testes de casos de borda, exceções, circularidade, filas e aplicações
└── POST_MORTEM.md
```

* **Decisões de design adotadas:**
  * **Hierarquia orientada a objetos com `ABC`:** `EstruturaLinear` centraliza atributos de estado (`inicio`, `fim`, `tamanho`, `capacidade`, `_ultimo_no`, `_ultima_chave`), validações de limite (`_checkOverflow`, `_checkUnderflow`, `_validaPosicao`), percurso por `_nos()` e ordenação, exigindo que as subclasses implementem apenas as operações que alteram ponteiros.
  * **Chave flexível (`_chave`):** permite que os mesmos métodos de busca, remoção e ordenação funcionem tanto para objetos com atributo `.chave` (como `PalavraIndice` e `Pedido`) quanto para valores primitivos (`int`, `str`).
  * **Dependências mínimas:** o núcleo da biblioteca usa apenas `abc` (`ABC`, `abstractmethod`), deixando `matplotlib` para visualização opcional em `EditorGeometrico.desenhar()` e `os`/`tempfile` apenas nos testes.

---

## 2. Descrição das Estruturas, Rotinas e Complexidade (Tempo e Espaço)

### 2.1. Estruturas de Dados Implementadas
* **`EstruturaLinear` (classe base abstrata):** define o contrato de inserção e remoção (`insereNoInicio`, `insereNoFim`, `insereNaPosicao`, `deletaDoInicio`, `deletaDoFim`, `deletaPosicao`), expõe `__len__`, `__iter__`, `__getitem__` e `__setitem__`, gerencia `OverflowError` e `IndexError`, implementa `consulta` e `consultaProximo` para chaves repetidas e fornece `swap` e `ordena` (*Bubble Sort* por troca de dados de nós vizinhos).
* **`ListaEncadeadaSimples` (`NoSimples`):** cada nó mantém `dado` e `prox`. Além das operações básicas, implementa `concatenar` em $O(1)$ esvaziando a lista recebida, `separar` e `separarPorChave` para dividir a lista em uma posição de corte e `inserirListaEntre` para encaixar outra lista após uma posição.
* **`ListaEncadeadaDupla` (`NoDuplo`):** cada nó mantém `dado`, `prox` e `ant`, permitindo `deletaDoFim` em $O(1)$ e suporte a `circular=True` por meio de `_fecharCiclo()` e `_abrirCiclo()` para manter `fim.prox is inicio` e `inicio.ant is fim` durante inserções, remoções, concatenações e cortes.
* **`FilaSimples` e `FilaDupla`:** `FilaSimples` herda de `ListaEncadeadaSimples` e expõe interface FIFO (`enfileirar`, `desenfileirar`, `frente`); `FilaDupla` herda de `ListaEncadeadaDupla` e expõe interface de *deque* (`enfileirarInicio`, `enfileirarFim`, `desenfileirarInicio`, `desenfileirarFim`, `frente`, `tras`).

### 2.2. Descrição das Rotinas das Aplicações
* **Índice Invertido (`PalavraIndice` e `IndiceInvertido`):** usa uma `ListaEncadeadaSimples` de palavras (`PalavraIndice`), onde cada palavra mantém sua própria `ListaEncadeadaSimples` de tuplas `(num_linha, pos)`. `indexarArquivo` normaliza pontuação para espaços, converte para minúsculas e registra ocorrências; `buscar` consulta a palavra; `exibirIndice` ordena as palavras com `ordena()` e imprime as ocorrências.
* **Editor de Figuras Geométricas Planas (`FiguraPlana` e `EditorGeometrico`):** cada `FiguraPlana` armazena seus vértices `[x, y]` em uma `ListaEncadeadaDupla` (`circular=True` quando `fechada=True`). Valida ausência de cruzamento próprio via `_temCruzamento()`, calcula `perimetro()`, aplica `transladar()` e `escalar()` sobre todos os vértices ou sobre um intervalo `inicio..fim`, une polígonos removendo duas arestas em `concatenarFigura()` e extruda lados em `sweepLado()`. `EditorGeometrico` gerencia a coleção de figuras em uma `ListaEncadeadaDupla`, oferecendo `criarFigura`, `figura`, `removerFigura`, `perimetro`, `concatenar`, `carregarArquivo` (`.txt`/`.csv`) e `desenhar`.
* **Fila do Bandejão (`Pedido` e `SistemaBandejao`):** mantém a fila em uma `FilaSimples` e calcula o horário previsto de retirada dinamicamente pela fórmula `horaAtual + posicao * tempoMedio`. Assim, `desistir(dre)` e `atender(atraso, faltou)` atualizam automaticamente as previsões dos demais usuários sem necessidade de recalcular campo por campo.

### 2.3. Tabela de Complexidade Assintótica (Tempo e Espaço)

| Estrutura / Operação | Complexidade de Tempo (Melhor / Pior Caso) | Complexidade de Espaço Auxiliar | Observações |
| :--- | :---: | :---: | :--- |
| `insereNoInicio` / `insereNoFim` (Simples e Dupla) | $O(1)$ / $O(1)$ | $O(1)$ | Acesso direto a `inicio` e `fim`; inclui fechamento de ciclo na dupla circular quando aplicável. |
| `deletaDoInicio` / `deletaDoFim` (Lista Dupla) | $O(1)$ / $O(1)$ | $O(1)$ | `fim.ant` permite remover o último nó em tempo constante. |
| `deletaDoFim` (Lista Simples) | $O(1)$ / $O(n)$ | $O(1)$ | $O(1)$ se vazia ou com 1 elemento; $O(n)$ nos demais casos para localizar o penúltimo nó. |
| `consultaPosicao` / `insereNaPosicao` / `deletaPosicao` | $O(1)$ / $O(n)$ | $O(1)$ | Percorre até `pos` (ou `pos - 1`) a partir de `inicio`. |
| `consulta` / `consultaProximo` / `deleta` | $O(1)$ / $O(n)$ | $O(1)$ | Busca linear sequencial pela chave via `_nos()`. |
| `concatenar` (Simples e Dupla) | $O(1)$ / $O(1)$ | $O(1)$ | Reaponta `fim.prox` e `inicio.ant` e zera os ponteiros da lista absorvida. |
| `separar` / `inserirListaEntre` | $O(1)$ / $O(n)$ | $O(1)$ | Localiza o nó de corte/alvo em $O(n)$ e religa ponteiros em $O(1)$. |
| `ordena` (*Bubble Sort* em nós vizinhos) | $O(n)$ / $O(n^2)$ | $O(1)$ | Melhor caso $O(n)$ quando já ordenada (parada por `not trocou`); pior caso $O(n^2)$. |
| `IndiceInvertido.indexarArquivo` | $O(P \cdot V)$ / $O(P \cdot V)$ | $O(P + V)$ | Para $P$ ocorrências de palavras e $V$ palavras distintas, cada busca na lista simples custa até $O(V)$. |
| `FiguraPlana.perimetro` / `transladar` / `escalar` | $O(k)$ / $O(k)$ | $O(1)$ (ou $O(k)$ em `escalar`) | $k$ é o número de vértices considerados na operação. |
| `SistemaBandejao.horaRetirada` / `desistir` / `atender` | $O(1)$ / $O(n)$ | $O(1)$ | `desenfileirar` é $O(1)$; `horaRetirada` e `desistir` usam `_posicao`, que percorre até a posição do DRE em $O(n)$. |

---

## 3. Problemas e Observações Durante o Desenvolvimento

* **Preservação da circularidade durante cortes, emendas e extrusões:** em `ListaEncadeadaDupla` com `circular=True`, métodos como `concatenar`, `separar` e `inserirListaEntre` exigem abrir o ciclo (`_abrirCiclo()`), ajustar os ponteiros das extremidades e reaplicar `_fecharCiclo()`. Em `FiguraPlana.concatenarFigura` e `sweepLado`, também foi necessário atualizar `self.vertices.fim` e `self.vertices.inicio` quando a ligação envolve o fechamento do anel.
* **Validação de limites e consistência de estado:** centralizar `_validaPosicao` evitou duplicação de checagens de índice fora de faixa e garantiu mensagens consistentes de `IndexError`, enquanto `_checkOverflow` e `_checkUnderflow` isolaram as exceções de capacidade e vacuidade.
* **Recálculo dinâmico sem duplicação de estado no bandejão:** em vez de armazenar um horário calculado em cada `Pedido` e varrer a fila inteira a cada mudança, calcular a retirada a partir de `horaAtual` e da posição atual na fila simplificou o tratamento de desistências, atrasos e faltas.

---

## 4. Post-Mortem do Uso de Inteligência Artificial

### 4.1. Hierarquia de Estruturas Lineares e Operações de Lista

#### Log de Iteração e Prompts
* **Prompt utilizado (Iteração 1 — Geração inicial da hierarquia em `edl.py`):**
  > *(Geração inicial da estrutura base `edl.py` com `EstruturaLinear`, `ListaEncadeadaSimples`, `ListaEncadeadaDupla`, filas e aplicações; o arquivo completo inicial foi omitido deste relatório por extensão e preservado no histórico do repositório)*

* **Código bruto retornado pela IA (Iteração 1 — fragmento representativo antes da refatoração):**
  ```python
  # Fragmento representativo da versão inicial antes da centralização de _validaPosicao
  # e do fechamento consistente de ciclo em insereNaPosicao:
  def insereNaPosicao(self, dado, pos):
      if pos < 1 or pos > self.tamanho + 1:
          raise IndexError("Posição fora dos limites (out of bound).")
      if pos == 1:
          return self.insereNoInicio(dado)
      if pos == self.tamanho + 1:
          return self.insereNoFim(dado)
      self._checkOverflow()
      atual = self._obterNo(pos)
      novo = NoDuplo(dado)
      novo.ant, novo.prox = atual.ant, atual
      atual.ant.prox = novo
      atual.ant = novo
      self.tamanho += 1
  ```

* **Prompt utilizado (Iteração 2 — Verificação, simplificação e comentários):**
  > verefique estes códigos, retorne em código pronto oque é possivel simplificar e se possível com todo o código comentado

* **Código bruto / resultado de referência (Iteração 2 — fragmento refatorado correspondente):**
  ```python
  def insereNaPosicao(self, dado, pos):
      self._validaPosicao(pos, self.tamanho + 1)
      if pos == 1:
          return self.insereNoInicio(dado)
      if pos == self.tamanho + 1:
          return self.insereNoFim(dado)
      self._checkOverflow()
      atual = self._obterNo(pos)
      novo = NoDuplo(dado)
      novo.ant, novo.prox = atual.ant, atual
      atual.ant.prox = novo
      atual.ant = novo
      self.tamanho += 1
      self._fecharCiclo()
  ```

#### Code Review Crítico
* **Eficiência:**
  * Acessos repetidos por índice em listas encadeadas percorrem os nós desde `self.inicio`; além disso, métodos como `deletaDoFim` na lista simples exigem percorrer a estrutura até o penúltimo nó.
* **Complexidade:**
  * Caso o método `ordena()` utilize acesso por índice (`self[j]`) dentro de laços aninhados em vez de avançar diretamente pelos ponteiros (`no` e `no.prox`), o custo degrada de $O(n^2)$ para $O(n^3)$.
* **Segurança e Conformidade:**
  * É indispensável validar posições (base 1), impedir `OverflowError` quando `capacidade` é atingida, impedir `IndexError` em estruturas vazias e manter os ponteiros `inicio`, `fim`, `prox` e `ant` íntegros após `concatenar`, `separar` e `inserirListaEntre`.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** verificações de limites e de capacidade/vazio podiam ficar espalhadas ou inconsistentes entre métodos.
  * **Alteração realizada:** centralizaram-se `_checkOverflow`, `_checkUnderflow`, `_validaPosicao` e `_obterNo` na classe base, levantando `OverflowError`, `IndexError` e `KeyError` de forma padronizada.
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** operações de união, divisão e encaixe de listas precisavam tratar separadamente o caso de listas vazias e a circularidade.
  * **Alteração realizada:** criaram-se `_anexarVazia`, `_esvaziarOutra`, `_fecharCiclo` e `_abrirCiclo`, mantendo `concatenar` em $O(1)$ e o *Bubble Sort* em $O(n^2)$ por troca direta entre nós vizinhos.
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** `_nos()` passou a iterar `self.tamanho` vezes para funcionar tanto em listas lineares quanto circulares, e `consultaProximo()` passou a rastrear `_ultima_chave` e `_ultimo_no`.

#### Evidência de Testes
* **Teste 1 — Inserções, remoções, chaves repetidas e ordenação (`testa_lista`):** validou criação a partir de iterador, inserção/remoção nas extremidades e por posição/chave, `consulta` e `consultaProximo` em chaves repetidas, `swap` e `ordena` em `ListaEncadeadaSimples`, `ListaEncadeadaDupla` e `ListaEncadeadaDupla(..., circular=True)`.
* **Teste 2 — Concatenação, separação e circularidade (`testa_lista` e `testa_circular`):** comprovou que `concatenar`, `separar`, `separarPorChave` e `inserirListaEntre` atualizam `tamanho`, `inicio` e `fim` e preservam `fim.prox is inicio` e `inicio.ant is fim`.
* **Teste 3 — Casos de borda e exceções (`testa_abstrata` e `testa_lista`):** confirmou `TypeError` ao instanciar `EstruturaLinear`, `OverflowError` ao exceder `capacidade` e `IndexError`/`KeyError` para posições inválidas, estruturas vazias e chaves inexistentes.

---

### 4.2. Índice Invertido e Fila do Bandejão

#### Log de Iteração e Prompts
* **Prompt utilizado:**
  > *(Mesmo fluxo de geração inicial de `edl.py` e revisão: "verefique estes códigos, retorne em código pronto oque é possivel simplificar e se possível com todo o código comentado", aplicado a `IndiceInvertido` e `SistemaBandejao`)*

* **Código bruto retornado pela IA (fragmento representativo antes da refatoração):**
  ```python
  class SistemaBandejao:
      def __init__(self, tempoMedio=2.0, horaAtual=720.0):
          self.fila = FilaSimples()
          self.tempoMedio = tempoMedio   # minutos por atendimento
          self.horaAtual = horaAtual     # relógio da simulação (720 = 12:00)
  ```

#### Code Review Crítico
* **Eficiência:** em `IndiceInvertido.indexarArquivo`, cada palavra tokenizada dispara uma busca linear em `self.palavras`, enquanto na `FilaSimples` cada ocorrência é inserida no fim em $O(1)$. Em `SistemaBandejao`, `horaRetirada` e `desistir` percorrem a fila até a posição do `dre`.
* **Complexidade:** a indexação tem custo de tempo proporcional ao número de palavras multiplicado pelo tamanho do vocabulário na lista simples, e espaço auxiliar linear em relação às palavras distintas e ocorrências registradas.
* **Segurança e Conformidade:** caracteres de pontuação colados a palavras (como `listas.Python-ama`) precisam ser convertidos em espaços para não fundir termos, e consultas a `dre` ou chaves inexistentes devem sinalizar erro de forma explícita.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** parâmetros inválidos no simulador (como `tempoMedio <= 0`) ou buscas/desistências de `dre` ausentes poderiam gerar estados inconsistentes ou erros pouco claros.
  * **Alteração realizada:** validou-se `tempoMedio > 0` em `SistemaBandejao.__init__` e manteve-se o propagamento de `KeyError` via `_posicao`/`deleta` quando o `dre` não está na fila.
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** o recálculo manual de horários para cada aluno a cada evento seria redundante e propenso a dessincronia.
  * **Alteração realizada:** o horário de retirada passou a ser calculado sob demanda a partir de `horaAtual` e da posição na `FilaSimples`, refletindo automaticamente desistências, atrasos e faltas.
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** `fmtHora` converte minutos acumulados para o formato `HH:MM` módulo 24h, e `indexarArquivo` separa tokens por caracteres não alfanuméricos antes de aplicar `.lower().split()`.

#### Evidência de Testes
* **Teste 1 — Indexação e busca insensível a maiúsculas/pontuação (`testa_indice`):** verificou que `"python"` e `"LISTAS"` retornam as exatas posições `(linha, coluna)` em arquivo temporário com pontuação e múltiplas linhas, e que palavra ausente retorna `None`.
* **Teste 2 — Fluxo FIFO, desistência, atraso e falta (`testa_bandejao`):** comprovou `tempoEspera()`, antecipação de `horaRetirada` após `desistir("222")`, avanço do relógio em `atender(atraso=5.0)` e ausência de avanço do relógio quando `atender(faltou=True)`.

---

### 4.3. Editor Geométrico (`FiguraPlana` e `EditorGeometrico`)

#### Log de Iteração e Prompts
* **Prompt utilizado:**
  > *(Mesmo fluxo de geração inicial de `edl.py` e revisão: "verefique estes códigos, retorne em código pronto oque é possivel simplificar e se possível com todo o código comentado", aplicado a `FiguraPlana` e `EditorGeometrico`)*

* **Código bruto retornado pela IA (fragmento representativo antes da refatoração):**
  ```python
  def concatenarFigura(self, aresta1, outra, aresta2):
      if not (self.fechada and outra.fechada):
          raise ValueError("Concatenação exige figuras fechadas.")
      no1_a = self.vertices._obterNo(aresta1)
      no1_b = no1_a.prox
      no2_a = outra.vertices._obterNo(aresta2)
      no2_b = no2_a.prox

      no1_a.prox, no2_b.ant = no2_b, no1_a
      no2_a.prox, no1_b.ant = no1_b, no2_a

      self.vertices.tamanho += len(outra.vertices)
      self.vertices.fim = self.vertices.inicio.ant
      outra.vertices.inicio = outra.vertices.fim = None
      outra.vertices.tamanho = 0
  ```

#### Code Review Crítico
* **Eficiência:** transformações sobre intervalos (`transladar` e `escalar`) percorrem apenas os nós solicitados em `inicio..fim`, enquanto `concatenarFigura` religa os ponteiros diretamente sem copiar a estrutura.
* **Complexidade:** a verificação de cruzamentos `_temCruzamento` avalia pares de arestas não adjacentes em tempo quadrático no número de lados, enquanto `perimetro`, `transladar` e `escalar` operam em tempo linear no número de vértices.
* **Segurança e Conformidade:** figuras com autointerseção (`_temCruzamento`) devem levantar `ValueError`; concatenação exige figuras fechadas e não deve unir uma figura a ela mesma; `sweepLado` exige trajetória com ao menos dois pontos; e leitura de arquivo deve descartar o vértice repetido quando o último ponto coincide com o primeiro em figura fechada.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** polígonos autointersectantes, figuras abertas em concatenação, trajetórias degeneradas em `sweepLado` ou índices fora do intervalo em transformações parciais podiam passar despercebidos.
  * **Alteração realizada:** adicionaram-se verificações de `ValueError` para cruzamentos, figuras abertas em `concatenarFigura`, `outra is self` e `len(trajetoria) < 2`, além de validação de limites via `_obterNo` em `_pontos`.
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** unir duas figuras fechadas e extrudar uma aresta ao longo de uma trajetória exigiam atualizar encadeamentos duplos sem perder a referência do início/fim do ciclo.
  * **Alteração realizada:** `concatenarFigura` reconecta os quatro ponteiros das arestas removidas e atualiza `tamanho`, `inicio`, `fim` e o estado de `outra`; `sweepLado` insere os vértices de ida e volta em sequência mantendo o anel.
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** `_orient` e `_seCruzam` implementam o teste de interseção própria de segmentos, `_arestas` trata figuras abertas e fechadas, e `carregarArquivo` identifica e remove o ponto repetido final quando a figura fecha.

#### Evidência de Testes
* **Teste 1 — Concatenação e extrusão de aresta (`testa_figuras`):** confirmou a união de dois quadrados em um polígono de 8 vértices com perímetro esperado, a concatenação pela aresta de fechamento do anel e a geração dos vértices de ida e volta em `sweepLado`.
* **Teste 2 — Transformações, figuras abertas, cruzamento e leitura de arquivo (`testa_figuras`):** validou `transladar` (total e parcial), `escalar`, indexação direta de vértices (`e.vertices[1] = [5, 5]`), cálculo de perímetro de figura aberta, `ValueError` em figura em formato de gravata e leitura de `.txt`.

---

## 5. Conclusão

A hierarquia construída em `edl.py` e validada em `test_edl.py` cumpriu os requisitos de modelagem orientada a objetos, reaproveitamento de código e aplicação prática em três cenários distintos (índice invertido, editor geométrico e fila do bandejão). A centralização de invariantes e validações na classe base `EstruturaLinear` reduziu duplicação de código e facilitou o suporte a listas simples, duplas e duplas circulares, bem como às filas derivadas.

O principal aprendizado do processo foi que a geração de código com apoio de IA acelera a estruturação inicial, mas exige revisão crítica sistemática de casos de borda, invariantes de ponteiros em estruturas circulares, regras de domínio (como autointerseção geométrica ou recálculo de horários) e testes automatizados que cubram tanto caminhos felizes quanto falhas esperadas.
