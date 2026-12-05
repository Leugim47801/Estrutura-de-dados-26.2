## 1. Arquitetura e Divisão de Módulos

O projeto foi organizado em torno de `EstruturasLineares.py`, que reúne a hierarquia de estruturas lineares, as três aplicações práticas e uma pequena bateria de testes de vaidação com exemplos simples, acompanhado deste `POST_MORTEM.md`. A convenção de posições começa em `1` (`1` = primeiro item), e a separação em camadas isola a manipulação de ponteiros das regras de negócio de cada aplicação.

```text
Estruturas Lineares/
├── EstruturasLineares.py          # Classe base abstrata, listas (simples, dupla, circular), filas e 3 aplicações
└── POST_MORTEM.md
```

* **Decisões de design adotadas:**
  * **Hierarquia orientada a objetos com `ABC`:** `EstruturaLinear` centraliza atributos de estado (`inicio`, `fim`, `tamanho`, `capacidade`, `_ultimo_no`, `_ultima_chave`), validações de limite (`_checkOverflow`, `_checkUnderflow`, `_validaPosicao`), percurso por `_nos()` e ordenação, exigindo que as subclasses implementem apenas as operações que alteram ponteiros.
    
  * **Chave flexível (`_chave`):** Permite que os mesmos métodos de busca, remoção e ordenação funcionem tanto para objetos com atributo `.chave` (como `PalavraIndice` e `Pedido`) quanto para valores primitivos (`int`, `str`).
    
  * **Dependências mínimas:** O núcleo da biblioteca usa apenas `abc` (`ABC`, `abstractmethod`), deixando `matplotlib` para visualização opcional em `EditorGeometrico.desenhar()` e `os`/`tempfile` apenas nos testes.

---

## 2. Descrição das Estruturas, Rotinas e Complexidade (Tempo e Espaço)

### 2.1. Estruturas de Dados Implementadas
* **`EstruturaLinear` (Classe Base Abstrata):** Define o contrato de inserção e remoção (`insereNoInicio`, `insereNoFim`, `insereNaPosicao`, `deletaDoInicio`, `deletaDoFim`, `deletaPosicao`), expõe `__len__`, `__iter__`, `__getitem__` e `__setitem__`, gerencia `OverflowError` e `IndexError`, implementa `consulta` e `consultaProximo` para chaves repetidas e fornece `swap` e `ordena` (*Bubble Sort* por troca de dados de nós vizinhos).
  
* **`ListaEncadeadaSimples` (`NoSimples`):** Cada nó mantém `dado` e `prox`. Além das operações básicas, implementa `concatenar` em $O(1)$ esvaziando a lista recebida, `separar` e `separarPorChave` para dividir a lista em uma posição de corte e `inserirListaEntre` para encaixar outra lista após uma posição.
  
* **`ListaEncadeadaDupla` (`NoDuplo`):** Cada nó mantém `dado`, `prox` e `ant`, permitindo `deletaDoFim` em $O(1)$ e suporte a `circular=True` por meio de `_fecharCiclo()` e `_abrirCiclo()` para manter `fim.prox is inicio` e `inicio.ant is fim` durante inserções, remoções, concatenações e cortes.
  
* **`FilaSimples` e `FilaDupla`:** `FilaSimples` herda de `ListaEncadeadaSimples` e expõe interface FIFO (`enfileirar`, `desenfileirar`, `frente`); `FilaDupla` herda de `ListaEncadeadaDupla` e expõe interface de *deque* (`enfileirarInicio`, `enfileirarFim`, `desenfileirarInicio`, `desenfileirarFim`, `frente`, `tras`).

### 2.2. Descrição das Rotinas das Aplicações
* **Índice Invertido (`PalavraIndice` e `IndiceInvertido`):** Usa uma `ListaEncadeadaSimples` de palavras (`PalavraIndice`), onde cada palavra mantém sua própria `ListaEncadeadaSimples` de tuplas `(num_linha, pos)`. `indexarArquivo` normaliza pontuação para espaços, converte para minúsculas e registra ocorrências; `buscar` consulta a palavra; `exibirIndice` ordena as palavras com `ordena()` e imprime as ocorrências.
  
* **Editor de Figuras Geométricas Planas (`FiguraPlana` e `EditorGeometrico`):** Cada `FiguraPlana` armazena seus vértices `[x, y]` em uma `ListaEncadeadaDupla` (`circular=True` quando `fechada=True`). Valida ausência de cruzamento próprio via `_temCruzamento()`, calcula `perimetro()`, aplica `transladar()` e `escalar()` sobre todos os vértices ou sobre um intervalo `inicio..fim`, une polígonos removendo duas arestas em `concatenarFigura()` e extruda lados em `sweepLado()`. `EditorGeometrico` gerencia a coleção de figuras em uma `ListaEncadeadaDupla`, oferecendo `criarFigura`, `figura`, `removerFigura`, `perimetro`, `concatenar`, `carregarArquivo` (`.txt`/`.csv`) e `desenhar`.
  
* **Fila do Bandejão (`Pedido` e `SistemaBandejao`):** mantém a fila em uma `FilaSimples` e calcula o horário previsto de retirada dinamicamente pela fórmula `horaAtual + posicao * tempoMedio`. Assim, `desistir(dre)` e `atender(atraso, faltou)` atualizam automaticamente as previsões dos demais usuários sem necessidade de recalcular campo por campo.


### 2.3. Tabela de Complexidade Assintótica (Tempo e Espaço)

| Estrutura / Operação | Complexidade de Tempo (Melhor / Pior Caso) | Complexidade de Espaço Auxiliar | Observações |
| :--- | :---: | :---: | :--- |
| `insereNoInicio` / `insereNoFim` (Simples e Dupla) | $O(1)$ / $O(1)$ | $O(1)$ | Acesso direto a `inicio` e `fim`; inclui `_fecharCiclo()` na dupla circular quando aplicável. |
| `deletaDoInicio` / `deletaDoFim` (Lista Dupla) | $O(1)$ / $O(1)$ | $O(1)$ | `fim.ant` permite remover o último nó em tempo constante; libera o nó com `del`. |
| `deletaDoFim` (Lista Simples) | $O(1)$ / $O(n)$ | $O(1)$ | $O(1)$ se vazia ou com 1 elemento; $O(n)$ nos demais casos para localizar o penúltimo nó (`_obterNo(tamanho - 1)`). |
| `consultaPosicao` / `insereNaPosicao` / `deletaPosicao` | $O(1)$ / $O(n)$ | $O(1)$ | Percorre até `pos` (ou `pos - 1`) a partir de `inicio` via `_obterNo`. |
| `consulta` / `consultaProximo` / `deleta` | $O(1)$ / $O(n)$ | $O(1)$ | Busca linear sequencial pela chave; `consultaProximo` retoma a busca a partir de `_ultimo_no`. |
| `concatenar` (Lista Simples) | $O(1)$ / $O(1)$ | $O(1)$ | Reaponta `fim.prox` para `outra.inicio` e zera os ponteiros da lista absorvida. |
| `separar` / `inserirListaEntre` (Lista Simples) | $O(1)$ / $O(n)$ | $O(1)$ | Localiza o nó de corte/alvo em $O(n)$ via `_obterNo` e religa ponteiros em $O(1)$. |
| `ordena` (*Bubble Sort* em nós vizinhos) | $O(n)$ / $O(n^2)$ | $O(1)$ | Melhor caso $O(n)$ quando já ordenada (parada por `not trocou`); pior caso $O(n^2)$ com troca via `swap`. |
| `IndiceInvertido.indexarArquivo` | $O(P \cdot V)$ / $O(P \cdot V)$ | $O(P + V)$ | Para $P$ ocorrências de palavras e $V$ palavras distintas, cada busca na lista simples custa até $O(V)$ e cada ocorrência é inserida no fim em $O(1)$. |
| `FiguraPlana.perimetro` / `transladar` / `escalar` | $O(k)$ / $O(k)$ | $O(1)$ | $k$ é o número de vértices/arestas percorridos no intervalo `inicio..fim` (ou na figura toda). |
| `FiguraPlana.concatenarFigura` / `sweepLado` | $O(1)$ / $O(n)$ | $O(1)$ (ou $O(m)$ no `sweepLado`) | Localiza as arestas em $O(n)$ e religa os ponteiros em $O(1)$; no `sweepLado`, cria $2(m-1)$ nós para uma trajetória de $m$ pontos. |
| `SistemaBandejao.consultar_espera_previa` / `entrar` | $O(1)$ / $O(1)$ | $O(1)$ | Usa `len(self.fila) * self.tempoMedio` e enfileira no fim da `FilaSimples` em $O(1)$. |
| `SistemaBandejao.contador_regressivo` / `desistir` / `registrar_entrega` | $O(1)$ / $O(n)$ | $O(1)$ | `desenfileirar` é $O(1)$; a busca por DRE (`_buscar_posicao_e_no`) e o ajuste por ponteiros (`_ajustar_a_partir_da_posicao`) percorrem os nós em $O(n)$. |
---

## 3. Problemas e Observações Durante o Desenvolvimento

* **Preservação da circularidade durante cortes, emendas e extrusões:** Em `ListaEncadeadaDupla` com `circular=True`, métodos como `concatenar`, `separar` e `inserirListaEntre` exigem abrir o ciclo (`_abrirCiclo()`), ajustar os ponteiros das extremidades e reaplicar `_fecharCiclo()`. Em `FiguraPlana.concatenarFigura` e `sweepLado`, também foi necessário atualizar `self.vertices.fim` e `self.vertices.inicio` quando a ligação envolve o fechamento do anel.
  
* **Validação de limites e consistência de estado:** Centralizar `_validaPosicao` evitou duplicação de checagens de índice fora de faixa e garantiu mensagens consistentes de `IndexError`, enquanto `_checkOverflow` e `_checkUnderflow` isolaram as exceções de capacidade e vacuidade.
  
* **Recálculo dinâmico sem duplicação de estado no bandejão:** Em vez de armazenar um horário calculado em cada `Pedido` e varrer a fila inteira a cada mudança, calcular a retirada a partir de `horaAtual` e da posição atual na fila simplificou o tratamento de desistências, atrasos e faltas.

---

## 4. Post-Mortem do Uso de Inteligência Artificial

### 4.1. Hierarquia de Estruturas Lineares e Operações de Lista

#### Log de Iteração e Prompts
* **Prompt utilizado (Iteração 1 — Geração inicial da hierarquia em `edl.py`):**
  > *Adicionei com anexo a tarefa 05* - "Com base no arquivo que lhe envie, desenvolva um programa que cumpra os requisitos solicitados, com objetivo principal ser educativo, faça comentários onde puder, sempre priorizando explicações e motivações para cada estrutura desenvolvida."
  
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
  > Verfique a classe insereNaPosicao, prezando que limites e capacidade não fiquem incompletos ao rodar os metódos.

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
  * **Problema inicial:** Verificações de limites e de capacidade/vazio podiam ficar espalhadas ou inconsistentes entre métodos.
    
  * **Alteração realizada:** Centralizaram-se `_checkOverflow`, `_checkUnderflow`, `_validaPosicao` e `_obterNo` na classe base, levantando `OverflowError`, `IndexError` e `KeyError` de forma padronizada.
    
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** Operações de união, divisão e encaixe de listas precisavam tratar separadamente o caso de listas vazias e a circularidade.
    
  * **Alteração realizada:** Criaram-se `_anexarVazia`, `_esvaziarOutra`, `_fecharCiclo` e `_abrirCiclo`, mantendo `concatenar` em $O(1)$ e o *Bubble Sort* em $O(n^2)$ por troca direta entre nós vizinhos.
    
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
  > 

* **Código bruto retornado pela IA (fragmento representativo antes da refatoração):**
  ```python
  class SistemaBandejao:
      def __init__(self, tempoMedio=2.0, horaAtual=720.0):
          self.fila = FilaSimples()
          self.tempoMedio = tempoMedio   # minutos por atendimento
          self.horaAtual = horaAtual     # relógio da simulação (720 = 12:00)
  ```

#### Code Review Crítico
* **Eficiência:** Em `IndiceInvertido.indexarArquivo`, cada palavra tokenizada dispara uma busca linear em `self.palavras`, enquanto na `FilaSimples` cada ocorrência é inserida no fim em $O(1)$. Em `SistemaBandejao`, `horaRetirada` e `desistir` percorrem a fila até a posição do `dre`.
  
* **Complexidade:** A indexação tem custo de tempo proporcional ao número de palavras multiplicado pelo tamanho do vocabulário na lista simples, e espaço auxiliar linear em relação às palavras distintas e ocorrências registradas.
  
* **Segurança e Conformidade:** Caracteres de pontuação colados a palavras (como `listas.Python-ama`) precisam ser convertidos em espaços para não fundir termos, e consultas a `dre` ou chaves inexistentes devem sinalizar erro de forma explícita.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** Parâmetros inválidos no simulador (como `tempoMedio <= 0`) ou buscas/desistências de `dre` ausentes poderiam gerar estados inconsistentes ou erros pouco claros.
    
  * **Alteração realizada:** Validou-se `tempoMedio > 0` em `SistemaBandejao.__init__` e manteve-se o propagamento de `KeyError` via `_posicao`/`deleta` quando o `dre` não está na fila.
    
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** O recálculo manual de horários para cada aluno a cada evento seria redundante e propenso a dessincronia.
    
  * **Alteração realizada:** O horário de retirada passou a ser calculado sob demanda a partir de `horaAtual` e da posição na `FilaSimples`, refletindo automaticamente desistências, atrasos e faltas.
    
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:** `fmtHora` converte minutos acumulados para o formato `HH:MM` módulo 24h, e `indexarArquivo` separa tokens por caracteres não alfanuméricos antes de aplicar `.lower().split()`.

#### Evidência de Testes
* **Teste 1 — Indexação e busca insensível a maiúsculas/pontuação (`testa_indice`):** Verificou que `"python"` e `"LISTAS"` retornam as exatas posições `(linha, coluna)` em arquivo temporário com pontuação e múltiplas linhas, e que palavra ausente retorna `None`.
* 
* **Teste 2 — Fluxo FIFO, desistência, atraso e falta (`testa_bandejao`):** Comprovou `tempoEspera()`, antecipação de `horaRetirada` após `desistir("222")`, avanço do relógio em `atender(atraso=5.0)` e ausência de avanço do relógio quando `atender(faltou=True)`.

---

### 4.3. Editor Geométrico (`FiguraPlana`, `EditorGeometrico` e `renderAscii`)

#### Log de Iteração e Prompts
* **Prompt utilizado (Iteração 1 — Edição de figuras, translação, escala e concatenação):**
  > Para as funções de edição das figuras, permitir tanto a alteração de um ponto (vértice) individual, como de uma subsequência de pontos (vértices consecutivos), ou da figura toda. Permita ao menos: a. Translações, ou deslocamento, por um “vetor” de translação (xv,yv) dado b. Escala (ampliação e redução) da figura por um dado fator de escala. c. Concatenação de duas figuras planas por um par de vértices consecutivo... A parte de edição de figuras está realizando bem estas funções definidas?

* **Código bruto retornado pela IA (Iteração 1 — fragmento representativo antes da refatoração):**
  ```python
  def transladar(self, xv, yv, inicio=1, fim=None):
      fim = fim or len(self.vertices)
      for i in range(inicio, fim + 1):
          p = self.vertices[i]
          p[0] += xv
          p[1] += yv

  def concatenarFigura(self, aresta1, outra, aresta2):
      no1_a = self.vertices._obterNo(aresta1)
      no1_b = no1_a.prox
      no2_a = outra.vertices._obterNo(aresta2)
      no2_b = no2_a.prox

      no1_a.prox, no2_b.ant = no2_b, no1_a
      no2_a.prox, no1_b.ant = no1_b, no2_a

      self.vertices.inicio, self.vertices.fim = no1_a, no1_b
      self.vertices.tamanho += len(outra.vertices)
      self.vertices._fecharCiclo()
  ```

* **Prompt utilizado (Iteração 2 — Visualização 2D no terminal e traçado ortogonal):**
  > implemente uma visualização bidimensional com o modelo de renderização ASCII

* **Código bruto retornado pela IA (Iteração 2 — fragmento representativo antes do ajuste final):**
  ```python
  def renderAscii(self, titulo=None, largura=40, altura=12, cor="verde", destaques=None):
    pts = [[p[0], p[1]] for p in self.vertices]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    dx = (max_x - min_x) if max_x != min_x else 1.0
    dy = (max_y - min_y) if max_y != min_y else 1.0
    grade = [[" " for _ in range(largura)] for _ in range(altura)]
    # ... interpolação independente em dx e dy com traço único "·" ...

#### Code Review Crítico
* **Eficiência:**
  * Aplicar `transladar` e `escalar` apenas no intervalo `inicio..fim` evita percorrer vértices fora da região editada, enquanto a visualização em grade 2D percorre apenas as arestas e vértices da figura atual.
    
* **Complexidade:**
  * `transladar`, `escalar` e `perimetro` executam em tempo linear no número de vértices/arestas envolvidos, enquanto `concatenarFigura` religa ponteiros em tempo constante após localizar os nós das arestas indicadas.
    
* **Segurança e Conformidade:**
  * A versão inicial tinha `fim = fim or len(self.vertices)` (tratando `fim=0` como `None` em vez de validar limites), não tinha método dedicado para editar um único vértice nem suporte a intervalo em `escalar`, atribuía `self.vertices.fim = no1_b` em vez de `inicio.ant` na concatenação, não limpava `outra.vertices` e não validava figuras abertas ou auto-concatenação; além disso, a primeira grade 2D distorcia a proporção dos eixos.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** Faltavam validações de quantidade mínima de pontos, de intervalos `inicio..fim`, de `fator <= 0` na escala, de figuras fechadas e distintas (`outra is not self`) na concatenação, além de posições fora dos limites.
    
  * **Alteração realizada:** Adicionaram-se `_no_na_posicao`, `_validar_intervalo`, `editarVertice(pos, x, y)` e verificações de `IndexError` e `ValueError` em `FiguraPlana` e `EditorGeometrico`.
    
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** `concatenarFigura` deixava `self.vertices.fim` inconsistente com o ciclo e mantinha referências ativas em `outra.vertices`, enquanto `EditorGeometrico` não encapsulava as operações por nome da figura nem removia a figura absorvida.
    
  * **Alteração realizada:** Corrigiu-se `fim = self.vertices.inicio.ant` após `_fecharCiclo()`, zerou-se `outra.vertices` (`inicio = fim = None`, `tamanho = 0`) e adicionaram-se métodos no `EditorGeometrico` (`figura`, `removerFigura`, `editarVertice`, `transladar`, `escalar`, `concatenar`).
* **Refinamento dos Métodos Auxiliares:**
  
  * **Alteração realizada:** Refinou-se `transladar` e `escalar` para suportar vértice único (`inicio == fim`), subsequência e figura inteira (`fim is None`), e ajustou-se `renderAscii` para compensar a proporção da grade, usar traços `-` e `|` em segmentos alinhados e destacar em `'O'` os vértices vindos da segunda figura na concatenação.

#### Evidência de Testes
* **Teste 1 — Edição de vértice individual e intervalos em translação/escala:** Verificou-se a alteração de um ponto via `editarVertice`, o deslocamento parcial (`inicio..fim`) em `transladar`, a escala da figura inteira com variação proporcional do perímetro em `escalar` e o disparo de `IndexError`/`ValueError` em entradas inválidas.
  
* **Teste 2 — Concatenação, integridade circular e remoção no editor:** Confirmou-se que unir dois quadrados resulta em 8 vértices, preserva `fim.prox is inicio` e `inicio.ant is fim`, e remove a figura absorvida do `EditorGeometrico` bloqueando auto-concatenação.
  
* **Teste 3 — Visualização 2D em ASCII/ANSI:** Validou-se a renderização de `renderAscii` antes e depois de `concatenarFigura` e `sweepLado`, conferindo os traços ortogonais, o destaque `'O'` nos vértices da segunda figura e a saída sem cores quando `cor="nenhuma"`.

---
---

### 4.4. Fila do Bandejão (`Pedido` e `SistemaBandejao`)

#### Log de Iteração e Prompts
* **Prompt utilizado (Iteração 1 — Implementação inicial da fila com `FilaSimples`):**
  > Resolva o problema da fila do bandejão usando `FilaSimples`, permitindo estimativa de espera antes da entrada, entrada na fila, desistência com atualização dos posteriores e atendimento com atraso ou falta.

* **Código bruto retornado pela IA (Iteração 1 — antes da refatoração):**
  ```python
  class Pedido:
      def __init__(self, dre, nome, retiradaMin):
          self.chave = dre
          self.nome = nome
          self.retirada = retiradaMin

      def __str__(self):
          h, m = int(self.retirada // 60) % 24, int(self.retirada % 60)
          return f"[{self.chave} - {self.nome} | Retirada: {h:02d}:{m:02d}]"


  class SistemaBandejao:
      def __init__(self, tempoMedio=2.0, horaAtual=720.0):
          self.fila = FilaSimples()
          self.tempoMedio = tempoMedio
          self.horaAtual = horaAtual

      def _ajustar(self, delta, inicio=1):
          for i in range(inicio, len(self.fila) + 1):
              self.fila[i].retirada += delta

      def desistir(self, dre):
          pos = next((i for i in range(1, len(self.fila) + 1) if self.fila[i].chave == dre), -1)
          if pos == -1:
              raise KeyError("Usuário não está na fila.")
          self.fila.deleta(dre)
          self._ajustar(-self.tempoMedio, pos)
  ```

* **Prompt utilizado (Iteração 2 — Refatoração de `Pedido` e `SistemaBandejao` para atender todos os requisitos):**
  > Implemente estimativa prévia antes de entrar, contador regressivo com minutos restantes, hora atual e hora para retirada, atualização após desistência e ajuste em atraso/adiantamento na entrega ou falta do usuário.

* **Código refatorado (`Pedido` e `SistemaBandejao`):**
  ```python
  def contador_regressivo(self, dre):
      pos, no = self._buscar_posicao_e_no(dre)
      if no is None:
          raise KeyError(f"Usuário com DRE '{dre}' não está na fila.")

      pedido = no.dado
      minutos_restantes = max(0.0, pedido.retirada - self.horaAtual)
      return {
          "dre": pedido.chave,
          "nome": pedido.nome,
          "posicao": pos,
          "minutos_restantes": round(minutos_restantes, 2),
          "hora_atual": Pedido._formatar_hora(self.horaAtual),
          "hora_retirada": Pedido._formatar_hora(pedido.retirada),
      }
  ```

#### Code Review Crítico
* **Eficiência:**
  * Inserir no fim (`enfileirar`) e remover no início (`desenfileirar`) na `FilaSimples` ocorrem em $O(1)$. Porém, na versão inicial, `_ajustar` chamava `self.fila[i]` dentro de um laço `for`, percorrendo a lista encadeada desde `inicio` a cada índice ($O(n^2)$).
    
* **Complexidade:**
  * Após a refatoração, `consultar_espera_previa()` opera em $O(1)$ usando `len(self.fila) * self.tempoMedio`, enquanto `_buscar_posicao_e_no` e `_ajustar_a_partir_da_posicao` percorrem os nós diretamente via ponteiros `prox` em $O(n)$.
    
* **Segurança e Conformidade:**
  * A versão inicial não disponibilizava o contador regressivo completo exigido no enunciado (`minutos_restantes`, `hora_atual` e `hora_retirada`), não validava `tempoMedio <= 0`, não impedia DRE duplicado na fila e não modelava a comparação entre horário previsto e `hora_real_entrega` para calcular atrasos e adiantamentos. Conforme o item 2 da especificação, a configuração de diferentes pratos foi mantida fora do escopo desta solução.

#### Justificativa de Refatoração
* **Tratamento de Exceções Obrigatórias:**
  * **Problema inicial:** Faltavam verificações para `tempoMedio <= 0` na criação do sistema, tentativa de enfileirar DRE já presente na fila e atendimento quando a fila está vazia.
    
  * **Alteração realizada:** Adicionaram-se `ValueError` para `tempoMedio <= 0` ou DRE duplicado, `KeyError` em `contador_regressivo` e `desistir` para DRE ausente, e `IndexError` em `registrar_entrega` quando a fila está vazia.
    
* **Ajustes de Desempenho e Estrutura:**
  * **Problema inicial:** O recálculo de horários usava indexação repetida `self.fila[i]` ($O(n^2)$) após remover o desistente.
    
  * **Alteração realizada:** Implementou-se `_ajustar_a_partir_da_posicao(delta_min, pos_inicial)`, que percorre a `FilaSimples` diretamente pelos ponteiros (`aux = aux.prox`) em um único passe $O(n)$, garantindo que todos os usuários posteriores à posição removida tenham seus horários antecipados.
    
* **Refinamento dos Métodos Auxiliares:**
  * **Alteração realizada:**
    * Em `Pedido`: padronizou-se `_formatar_hora(minutos)` (aritmética inteira `HH:MM` sem dependências externas) e adicionou-se `contador_texto(hora_atual)` para exibir minutos restantes, hora atual e hora prevista de retirada.
      
    * Em `SistemaBandejao`: criaram-se `consultar_espera_previa()` (estimativa antes da entrada), `contador_regressivo(dre)` (estado completo do contador após enfileirar), `registrar_entrega(hora_real_entrega, faltou=False)` (calculando `diferenca = hora_real - pedido_atual.retirada` para atrasos/adiantamentos e antecipando em `-tempoMedio` quando `faltou=True`) e `exibir_contadores()`.

#### Evidência de Testes
* **Teste 1 — Consulta prévia antes da entrada (`consultar_espera_previa`):** Com `tempoMedio=3.0` e `horaAtual=720.0` (`12:00`), a consulta retornou `{'tamanho_fila': 0, 'tempo_espera_min': 0.0, 'hora_atual': '12:00', 'hora_retirada_estimada': '12:03'}`.
  
* **Teste 2 — Enfileiramento e contador regressivo (`entrar` e `contador_regressivo`):** Após enfileirar Ana (`101`), Bruno (`102`) e Carla (`103`), a consulta de Bruno retornou `{'dre': '102', 'nome': 'Bruno', 'posicao': 2, 'minutos_restantes': 6.0, 'hora_atual': '12:00', 'hora_retirada': '12:06'}`.
  
* **Teste 3 — Desistência de usuário na fila (`desistir`):** Após Ana (`101`) desistir, Bruno passou para a `1ª` posição (`Hora atual: 12:00 | Retirada: 12:03 | Restam: 3.0 min`) e Carla para a `2ª` (`Hora atual: 12:00 | Retirada: 12:06 | Restam: 6.0 min`).
  
* **Teste 4 — Falta do usuário e atraso na entrega real (`registrar_entrega`):** Na simulação com `faltou=True`, o sistema avançou para `12:03` e antecipou Carla para `Retirada: 12:03` (`Restam: 0.0 min`); em seguida, registrando a entrega real `4.0` minutos após o horário previsto, `horaAtual` foi atualizada para `12:07`.

---

## 5. Discussões, Melhorias Futuras e Conclusão

### 5.1. Discussões e Melhorias para a Fila do Bandejão
* **Configuração de pratos distintos (fora do escopo atual):** Em uma evolução futura, cada `Pedido` pode armazenar o tipo de prato escolhido, associando tempos médios específicos por preparo em vez de um `tempoMedio` único para toda a fila.
* 
* **Política de tolerância e notificações:** Para evitar oscilações constantes no aplicativo em pequenos atrasos ou adiantamentos, pode-se adotar uma margem de tolerância (por exemplo, $\pm 2$ minutos) antes de disparar o recálculo e a notificação aos usuários.

## 5. Conclusão

A hierarquia construída em `edl.py` e validada em `test_edl.py` cumpriu os requisitos de modelagem orientada a objetos, reaproveitamento de código e aplicação em três cenários distintos (índice invertido, editor geométrico e fila do bandejão). A centralização de invariantes e validações na classe base `EstruturaLinear` reduziu duplicação de código e facilitou o suporte a listas simples, duplas e duplas circulares, bem como às filas derivadas.

O principal aprendizado do processo foi que a geração de código com apoio de IA até acelera a estruturação inicial, mas exige uma revisão crítica de casos limites, como invariantes de ponteiros em estruturas circulares, regras de domínio (como autointerseção geométrica ou recálculo de horários) e dos testes automatizados, para que cubram tanto caminhos corretos quanto falhas esperadas.
