from collections import deque
from datetime import datetime
import os


# ==============================================================================
# 1. REGISTRO, ENTRADA DE ÍNDICE, NÓ E ÁRVORE BINÁRIA DE BUSCA (ABB)
# ==============================================================================
class Registro:
    """
    Representa um registro de dados (ex.: Pessoa).
    Possui um campo designado como chave de ordenação (campo_chave)
    e implementa __lt__ (<) para comparação direta na ABB.
    """

    def __init__(self, cpf, nome, data_nascimento, campo_chave="cpf"):
        self.cpf = str(cpf).strip()
        self.nome = str(nome).strip()
        self.data_nascimento = str(data_nascimento).strip()
        self.campo_chave = campo_chave

    @staticmethod
    def normalizar_chave(campo, valor):
        if campo == "data_nascimento" and isinstance(valor, str):
            return datetime.strptime(valor.strip(), "%d/%m/%Y").date()
        return valor

    def obter_chave(self, campo=None):
        chave_alvo = campo if campo is not None else self.campo_chave
        return Registro.normalizar_chave(chave_alvo, getattr(self, chave_alvo))

    def __lt__(self, outro):
        if not isinstance(outro, Registro):
            return NotImplemented
        return self.obter_chave() < outro.obter_chave()

    def __eq__(self, outro):
        if not isinstance(outro, Registro):
            return NotImplemented
        return self.obter_chave() == outro.obter_chave()

    def __repr__(self):
        return (
            f"Registro(cpf={self.cpf!r}, nome={self.nome!r}, "
            f"nasc={self.data_nascimento!r}, chave={self.campo_chave!r})"
        )


class EntradaIndice:
    """
    Armazena uma chave de ordenação e as referências (números de linha no arquivo)
    associadas a ela. Suporta valores repetidos na mesma chave (ex.: mesma data).
    """

    def __init__(self, chave, linha):
        self.chave = chave
        self.linhas = [linha]

    def adicionar_linha(self, linha):
        if linha not in self.linhas:
            self.linhas.append(linha)

    def remover_linha(self, linha):
        if linha in self.linhas:
            self.linhas.remove(linha)

    def absorver_duplicata(self, outra):
        for linha in outra.linhas:
            self.adicionar_linha(linha)

    def __lt__(self, outro):
        if isinstance(outro, EntradaIndice):
            return self.chave < outro.chave
        return self.chave < outro

    def __eq__(self, outro):
        if isinstance(outro, EntradaIndice):
            return self.chave == outro.chave
        return self.chave == outro

    def __repr__(self):
        return f"({self.chave!r} -> linhas {self.linhas})"


class NoABB:
    """Classe independente do nó da Árvore Binária de Busca."""

    def __init__(self, dado, esquerda=None, direita=None):
        self.dado = dado
        self.esquerda = esquerda
        self.direita = direita

    def __repr__(self):
        return f"NoABB({self.dado!r})"


class ArvoreBinariaBusca:
    """
    Implementação de Árvore Binária de Busca (ABB / BST).
    Utiliza o operador '<' (__lt__) ou um comparador customizado para posicionar os nós.
    """

    def __init__(
        self,
        iteravel=None,
        comparador=None,
        extrator_chave=None,
        clonador_dado=None,
    ):
        self.raiz = None
        self._menor_que = comparador if comparador is not None else (lambda a, b: a < b)
        self._extrator_chave = extrator_chave
        self._clonador_dado = clonador_dado if clonador_dado is not None else (lambda d: d)

        if iteravel is not None:
            self._popular_de_iteravel(iteravel)

    def _popular_de_iteravel(self, iteravel):
        """
        Valida o iterável e insere seus elementos de forma atômica:
        se falhar no meio, restaura a raiz anterior para não deixar estado inconsistente.
        """
        if isinstance(iteravel, (str, bytes)) or not hasattr(iteravel, "__iter__"):
            try:
                iter(iteravel)
            except TypeError as exc:
                raise TypeError(
                    "O argumento 'iteravel' deve ser um iterável ou iterator "
                    "(ex.: lista, tupla, iterator ou outra ABB), não um único elemento."
                ) from exc

        raiz_anterior = self.raiz
        try:
            for item in iteravel:
                self.inserir(item)
        except Exception:
            self.raiz = raiz_anterior
            raise

    def __iter__(self):
        """Permite iterar sobre a ABB em ordem simétrica (padrão)."""
        return iter(self.percurso_em_ordem())

    def copiar(self):
        """Retorna uma cópia profunda e independente da ABB (mesma estrutura de nós)."""
        nova_abb = ArvoreBinariaBusca(
            comparador=self._menor_que,
            extrator_chave=self._extrator_chave,
            clonador_dado=self._clonador_dado,
        )
        nova_abb.raiz = self._clonar_no(self.raiz)
        return nova_abb

    def _clonar_no(self, no):
        if no is None:
            return None
        return NoABB(
            self._clonador_dado(no.dado),
            esquerda=self._clonar_no(no.esquerda),
            direita=self._clonar_no(no.direita),
        )

    def esta_vazia(self):
        return self.raiz is None

    def inserir(self, dado):
        """Insere um elemento na ABB usando o operador '<' ou o comparador configurado."""
        self.raiz = self._inserir_rec(self.raiz, dado)

    def _inserir_rec(self, no, dado):
        if no is None:
            return NoABB(dado)

        if self._menor_que(dado, no.dado):
            no.esquerda = self._inserir_rec(no.esquerda, dado)
        elif self._menor_que(no.dado, dado):
            no.direita = self._inserir_rec(no.direita, dado)
        else:
            if hasattr(no.dado, "absorver_duplicata") and hasattr(dado, "linhas"):
                no.dado.absorver_duplicata(dado)
            elif hasattr(no.dado, "linhas") and hasattr(dado, "linhas"):
                for linha in dado.linhas:
                    if linha not in no.dado.linhas:
                        no.dado.linhas.append(linha)
            else:
                no.direita = self._inserir_rec(no.direita, dado)
        return no

    def _chave_de_valor(self, valor):
        if self._extrator_chave is not None:
            return self._extrator_chave(valor)
        if hasattr(valor, "chave"):
            return valor.chave
        if hasattr(valor, "obter_chave") and callable(valor.obter_chave):
            return valor.obter_chave()
        return valor

    def _chave_do_no(self, no):
        return self._chave_de_valor(no.dado)

    def buscar(self, chave):
        """Retorna o dado armazenado no nó correspondente à chave, ou None."""
        no = self._buscar_no(self.raiz, chave)
        return no.dado if no is not None else None

    def _buscar_no(self, no, chave):
        while no is not None:
            chave_no = self._chave_do_no(no)
            if chave == chave_no:
                return no
            if chave < chave_no:
                no = no.esquerda
            else:
                no = no.direita
        return None

    def _menor_no(self, no):
        atual = no
        while atual is not None and atual.esquerda is not None:
            atual = atual.esquerda
        return atual

    def remover(self, chave, linha_especifica=None):
        """
        Remove um registro identificado por 'chave'.
        Se o nó possuir 'linhas' e 'linha_especifica' for informada, remove apenas
        aquela linha; mantém o nó se ainda restarem linhas associadas.
        """
        removido = [False]
        self.raiz = self._remover_rec(self.raiz, chave, linha_especifica, removido)
        return removido[0]

    def _remover_rec(self, no, chave, linha_especifica, removido):
        if no is None:
            return None

        chave_no = self._chave_do_no(no)
        if chave < chave_no:
            no.esquerda = self._remover_rec(no.esquerda, chave, linha_especifica, removido)
        elif chave > chave_no:
            no.direita = self._remover_rec(no.direita, chave, linha_especifica, removido)
        else:
            if hasattr(no.dado, "linhas") and linha_especifica is not None:
                if linha_especifica in no.dado.linhas:
                    no.dado.linhas.remove(linha_especifica)
                    removido[0] = True
                if len(no.dado.linhas) > 0:
                    return no

            removido[0] = True
            if no.esquerda is None:
                return no.direita
            if no.direita is None:
                return no.esquerda

            sucessor = self._menor_no(no.direita)
            no.dado = sucessor.dado
            no.direita = self._remover_rec(
                no.direita, self._chave_do_no(sucessor), None, [False]
            )
        return no

    def deletar(self):
        """Remove todos os nós da ABB em pós-ordem e zera a raiz."""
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

    # --- Percursos exigidos ---
    def percurso_pre_ordem(self):
        """Visita: Raiz -> Esquerda -> Direita."""
        resultado = []
        self._pre_ordem(self.raiz, resultado)
        return resultado

    def _pre_ordem(self, no, resultado):
        if no is not None:
            resultado.append(no.dado)
            self._pre_ordem(no.esquerda, resultado)
            self._pre_ordem(no.direita, resultado)

    def percurso_em_ordem(self):
        """Visita: Esquerda -> Raiz -> Direita (ordem simétrica / crescente)."""
        resultado = []
        self._em_ordem(self.raiz, resultado)
        return resultado

    def _em_ordem(self, no, resultado):
        if no is not None:
            self._em_ordem(no.esquerda, resultado)
            resultado.append(no.dado)
            self._em_ordem(no.direita, resultado)

    def percurso_pos_ordem(self):
        """Visita: Esquerda -> Direita -> Raiz."""
        resultado = []
        self._pos_ordem(self.raiz, resultado)
        return resultado

    def _pos_ordem(self, no, resultado):
        if no is not None:
            self._pos_ordem(no.esquerda, resultado)
            self._pos_ordem(no.direita, resultado)
            resultado.append(no.dado)

    def percurso_largura(self):
        """Percurso em largura (BFS nível a nível) usando fila."""
        if self.raiz is None:
            return []
        resultado = []
        fila = deque([self.raiz])
        while fila:
            atual = fila.popleft()
            resultado.append(atual.dado)
            if atual.esquerda is not None:
                fila.append(atual.esquerda)
            if atual.direita is not None:
                fila.append(atual.direita)
        return resultado

    def percurso_profundidade(self):
        """Percurso em profundidade (DFS iterativo com pilha)."""
        if self.raiz is None:
            return []
        resultado = []
        pilha = [self.raiz]
        while pilha:
            atual = pilha.pop()
            resultado.append(atual.dado)
            if atual.direita is not None:
                pilha.append(atual.direita)
            if atual.esquerda is not None:
                pilha.append(atual.esquerda)
        return resultado


# ==============================================================================
# 2. GERENCIADOR DE ARQUIVO E CATÁLOGO DE ÍNDICES EM SBD
# ==============================================================================
class GerenciadorArquivoSBD:
    """
    Gerencia um arquivo de registros (.TXT ou .CSV) de tamanho fixo por linha
    (um registro por linha, campos separados por delimitador) sem carregar o
    arquivo inteiro na memória principal.
    """

    TAM_CPF = 11
    TAM_NOME = 30
    TAM_DATA = 10
    TAM_FLAG = 1

    def __init__(self, caminho_arquivo, delimitador=";"):
        if not caminho_arquivo.lower().endswith((".txt", ".csv")):
            raise ValueError("O arquivo de registro deve ter extensão .TXT ou .CSV.")
        if not delimitador or len(delimitador) != 1 or delimitador in ("\r", "\n"):
            raise ValueError(
                "O delimitador deve ser um único caractere válido (ex.: ';' ou ',')."
            )

        self.caminho_arquivo = caminho_arquivo
        self.delimitador = delimitador
        self.delim_bytes = delimitador.encode("utf-8")

        # 4 campos + 3 delimitadores entre eles + 1 '\n'
        self.tamanho_linha_bytes = (
            self.TAM_CPF
            + self.TAM_NOME
            + self.TAM_DATA
            + self.TAM_FLAG
            + 3 * len(self.delim_bytes)
            + 1
        )

        if not os.path.exists(self.caminho_arquivo):
            with open(self.caminho_arquivo, "wb"):
                pass

    @staticmethod
    def _ajustar_campo_bytes(valor, tam_bytes, preenchimento=b" "):
        """Ajusta um campo para exatamente 'tam_bytes' sem quebrar caracteres UTF-8."""
        texto = str(valor).strip()
        raw = texto.encode("utf-8")
        if len(raw) > tam_bytes:
            raw = raw[:tam_bytes]
            while raw:
                try:
                    raw.decode("utf-8")
                    break
                except UnicodeDecodeError:
                    raw = raw[:-1]
        if len(raw) < tam_bytes:
            raw = raw + (preenchimento * (tam_bytes - len(raw)))
        return raw

    def _formatar_linha_bytes(self, registro, deletado=False):
        """Formata o registro em uma linha de tamanho fixo exato em bytes."""
        campos = [
            str(registro.cpf).strip(),
            str(registro.nome).strip(),
            str(registro.data_nascimento).strip(),
        ]
        for campo in campos:
            if self.delimitador in campo:
                raise ValueError(
                    f"O valor '{campo}' contém o delimitador '{self.delimitador}'."
                )

        cpf_b = self._ajustar_campo_bytes(campos[0], self.TAM_CPF)
        nome_b = self._ajustar_campo_bytes(campos[1], self.TAM_NOME)
        data_b = self._ajustar_campo_bytes(campos[2], self.TAM_DATA)
        flag_b = b"D" if deletado else b"A"

        return (
            cpf_b
            + self.delim_bytes
            + nome_b
            + self.delim_bytes
            + data_b
            + self.delim_bytes
            + flag_b
            + b"\n"
        )

    def _parsear_linha_bytes(self, raw_bytes):
        """Converte uma linha de tamanho fixo em Registro, ou retorna None se vazia/deletada."""
        if not raw_bytes or len(raw_bytes) < self.tamanho_linha_bytes:
            return None

        texto = raw_bytes.rstrip(b"\r\n").decode("utf-8", errors="replace")
        if not texto.strip():
            return None

        partes = texto.split(self.delimitador)
        if len(partes) < 4:
            return None

        cpf, nome, data_nasc, flag = (
            partes[0].strip(),
            partes[1].strip(),
            partes[2].strip(),
            partes[3].strip(),
        )
        if flag == "D" or not cpf:
            return None

        return Registro(cpf=cpf, nome=nome, data_nascimento=data_nasc)

    def contar_linhas(self):
        """Retorna o número total de slots/linhas no arquivo em O(1) via tamanho em disco."""
        if not os.path.exists(self.caminho_arquivo):
            return 0
        tamanho_arquivo = os.path.getsize(self.caminho_arquivo)
        return tamanho_arquivo // self.tamanho_linha_bytes

    def append_registro(self, registro):
        """
        Acrescenta o registro ao final do arquivo em O(1) sem deslocar linhas existentes.
        Retorna o número da linha (base 1) gravada.
        """
        num_linha = self.contar_linhas() + 1
        linha_b = self._formatar_linha_bytes(registro, deletado=False)
        with open(self.caminho_arquivo, "ab") as f:
            f.write(linha_b)
        return num_linha

    def ler_linha(self, num_linha):
        """Lê diretamente a linha 'num_linha' (base 1) usando seek()."""
        total = self.contar_linhas()
        if num_linha < 1 or num_linha > total:
            return None
        offset = (num_linha - 1) * self.tamanho_linha_bytes
        with open(self.caminho_arquivo, "rb") as f:
            f.seek(offset)
            raw = f.read(self.tamanho_linha_bytes)
        return self._parsear_linha_bytes(raw)

    def apagar_linha_sem_deslocar(self, num_linha):
        """
        Apaga a linha preenchendo com espaços em branco (mantendo '\n' no final),
        sem deslocar as demais linhas do arquivo.
        """
        total = self.contar_linhas()
        if num_linha < 1 or num_linha > total:
            return False
        offset = (num_linha - 1) * self.tamanho_linha_bytes
        linha_vazia = (b" " * (self.tamanho_linha_bytes - 1)) + b"\n"
        with open(self.caminho_arquivo, "r+b") as f:
            f.seek(offset)
            f.write(linha_vazia)
        return True

    def iterar_linhas_com_indice(self):
        """Gera (num_linha, Registro) de forma incremental, sem carregar tudo em lista."""
        total = self.contar_linhas()
        with open(self.caminho_arquivo, "rb") as f:
            for num_linha in range(1, total + 1):
                raw = f.read(self.tamanho_linha_bytes)
                reg = self._parsear_linha_bytes(raw)
                if reg is not None:
                    yield num_linha, reg


class CatalogoIndicesSBD:
    """
    Gerencia múltiplos índices ABB para o mesmo arquivo de dados,
    permitindo indexar qualquer campo de Registro (ex.: 'cpf', 'nome', 'data_nascimento').
    """

    CAMPOS_VALIDOS = {"cpf", "nome", "data_nascimento"}

    def __init__(self, caminho_arquivo):
        if not caminho_arquivo.lower().endswith((".txt", ".csv")):
            raise ValueError("O arquivo de registro deve ser .TXT ou .CSV.")
        self.arquivo = GerenciadorArquivoSBD(caminho_arquivo)
        self.indices = {}
        self.criar_indice("cpf")

    def criar_indice(self, campo):
        if campo not in self.CAMPOS_VALIDOS:
            raise ValueError(f"Campo '{campo}' inválido. Use um de: {self.CAMPOS_VALIDOS}")

        abb = ArvoreBinariaBusca(comparador=lambda a, b: a.chave < b.chave)
        for num_linha, reg in self.arquivo.iterar_linhas_com_indice():
            chave_val = reg.obter_chave(campo)
            abb.inserir(EntradaIndice(chave_val, num_linha))

        self.indices[campo] = abb
        return abb

    def inserir_registro(self, registro):
        """Insere no final do arquivo em O(1) e atualiza todas as ABBs ativas."""
        num_linha = self.arquivo.append_registro(registro)
        gravado = self.arquivo.ler_linha(num_linha)
        reg_ref = gravado if gravado is not None else registro
        for campo, abb in self.indices.items():
            chave_val = reg_ref.obter_chave(campo)
            abb.inserir(EntradaIndice(chave_val, num_linha))
        return num_linha

    def buscar_por_campo(self, campo, valor_chave):
        """Busca primeiro na ABB; se não achar, não consulta registros do arquivo."""
        if campo not in self.indices:
            raise KeyError(f"Índice para o campo '{campo}' não foi criado.")

        chave_busca = Registro.normalizar_chave(campo, valor_chave)
        abb = self.indices[campo]
        entrada = abb.buscar(chave_busca)
        if entrada is None or len(entrada.linhas) == 0:
            print(
                f"[INFO] Chave '{valor_chave}' não encontrada no índice '{campo}' "
                f"(arquivo de dados não consultado)."
            )
            return []

        encontrados = []
        for linha in entrada.linhas:
            reg = self.arquivo.ler_linha(linha)
            if reg is not None:
                encontrados.append((linha, reg))
        return encontrados

    def remover_por_cpf(self, cpf):
        """Remove o registro identificado pelo CPF das ABBs e zera a linha no arquivo."""
        abb_cpf = self.indices["cpf"]
        entrada_cpf = abb_cpf.buscar(str(cpf).strip())
        if entrada_cpf is None or not entrada_cpf.linhas:
            return False

        num_linha = entrada_cpf.linhas[0]
        reg = self.arquivo.ler_linha(num_linha)

        for campo, abb in self.indices.items():
            chave_val = reg.obter_chave(campo) if reg is not None else str(cpf).strip()
            abb.remover(chave_val, linha_especifica=num_linha)

        return self.arquivo.apagar_linha_sem_deslocar(num_linha)

    def exportar_arquivo_ordenado(self, campo, caminho_saida):
        """Gera um novo arquivo ordenado pelo campo via percurso em ordem na ABB."""
        if campo not in self.indices:
            self.criar_indice(campo)

        abb = self.indices[campo]
        entradas_ordenadas = abb.percurso_em_ordem()

        with open(caminho_saida, "wb") as out:
            for entrada in entradas_ordenadas:
                for num_linha in entrada.linhas:
                    reg = self.arquivo.ler_linha(num_linha)
                    if reg is not None:
                        out.write(self.arquivo._formatar_linha_bytes(reg, deletado=False))


# ==============================================================================
# 3. VERIFICAÇÃO DE ARQUIVOS CSV EXISTENTES E EXECUÇÃO
# ==============================================================================
def preparar_arquivo_csv_padrao(caminho_arquivo, registros_padrao):
    """
    Verifica primeiro se o arquivo CSV/TXT já existe.
    - Se já existir: mantém o arquivo intacto sem sobrescrever.
    - Se não existir: cria o arquivo e grava os registros padrão.
    """
    if os.path.exists(caminho_arquivo):
        print(f"[OK] Arquivo '{caminho_arquivo}' já existe. Mantendo conteúdo atual.")
        return False

    print(
        f"[INFO] Arquivo '{caminho_arquivo}' não encontrado. Criando com valores padrão..."
    )
    gerenciador = GerenciadorArquivoSBD(caminho_arquivo)
    for reg in registros_padrao:
        gerenciador.append_registro(reg)
    return True


if __name__ == "__main__":
    print("=== 1. TESTES DA ABB (CONSTRUTORES, CÓPIA, REMOÇÃO E PERCURSOS) ===")
    r1 = Registro("33333333333", "Carlos Souza", "10/05/1999")
    r2 = Registro("11111111111", "Ana Lima", "22/01/2000")
    r3 = Registro("55555555555", "Beatriz Melo", "10/05/1999")
    r4 = Registro("22222222222", "Diego Reis", "03/11/1998")

    abb_original = ArvoreBinariaBusca([r1, r2, r3, r4])
    abb_copia = abb_original.copiar()
    abb_copia.remover("11111111111")

    print("Original tem 11111111111?", abb_original.buscar("11111111111") is not None)
    print("Cópia tem 11111111111? ", abb_copia.buscar("11111111111") is not None)

    print("Pré-ordem:   ", [r.cpf for r in abb_original.percurso_pre_ordem()])
    print("Em ordem:    ", [r.cpf for r in abb_original.percurso_em_ordem()])
    print("Pós-ordem:   ", [r.cpf for r in abb_original.percurso_pos_ordem()])
    print("Largura:     ", [r.cpf for r in abb_original.percurso_largura()])
    print("Profundidade:", [r.cpf for r in abb_original.percurso_profundidade()])

    print("\n=== 2. ÍNDICE EM SBD COM VERIFICAÇÃO DE CSV EXISTENTE ===")
    arq_dados = "registros_pessoas.csv"
    arq_ordenado_nasc = "pessoas_ordenadas_nascimento.csv"

    registros_iniciais = [r1, r2, r3, r4]

    # Verifica se o CSV principal já existe; só cria com valores padrão se não existir
    preparar_arquivo_csv_padrao(arq_dados, registros_iniciais)

    sbd = CatalogoIndicesSBD(arq_dados)
    sbd.criar_indice("data_nascimento")
    sbd.criar_indice("nome")

    # Busca inexistente: não consulta registros no arquivo de dados
    sbd.buscar_por_campo("cpf", "99999999999")

    # Busca por campo com valores repetidos
    print("Busca por data_nascimento '10/05/1999':")
    for linha, reg in sbd.buscar_por_campo("data_nascimento", "10/05/1999"):
        print(f"  Linha {linha}: {reg}")

    # Gera o arquivo ordenado apenas se ainda não existir
    if not os.path.exists(arq_ordenado_nasc):
        sbd.exportar_arquivo_ordenado("data_nascimento", arq_ordenado_nasc)
        print(f"[INFO] Arquivo ordenado '{arq_ordenado_nasc}' criado.")
    else:
        print(
            f"[OK] Arquivo ordenado '{arq_ordenado_nasc}' já existe. Mantendo conteúdo atual."
        )
