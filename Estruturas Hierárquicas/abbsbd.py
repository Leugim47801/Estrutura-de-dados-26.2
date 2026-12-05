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

    # CORREÇÃO 2: a data é comparada como objeto date, não como string
    @staticmethod
    def normalizar_chave(campo, valor):
        if campo == "data_nascimento" and isinstance(valor, str):
            return datetime.strptime(valor.strip(), "%d/%m/%Y").date()
        return valor

    def obter_chave(self, campo=None):
        campo = campo if campo is not None else self.campo_chave
        return Registro.normalizar_chave(campo, getattr(self, campo))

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
    Utiliza o operador '<' (__lt__) para posicionar os elementos.
    """

    def __init__(self, iteravel=None, comparador=None):
        self.raiz = None
        self._menor_que = comparador if comparador is not None else (lambda a, b: a < b)

        if iteravel is not None:
            for item in iteravel:
                self.inserir(item)

    def copiar(self):
        """Retorna uma cópia profunda e independente da ABB."""
        nova_abb = ArvoreBinariaBusca(comparador=self._menor_que)
        nova_abb.raiz = self._clonar_no(self.raiz)
        return nova_abb

    def _clonar_no(self, no):
        if no is None:
            return None
        if isinstance(no.dado, Registro):
            dado_copia = Registro(
                no.dado.cpf, no.dado.nome, no.dado.data_nascimento, no.dado.campo_chave
            )
        elif isinstance(no.dado, EntradaIndice):
            dado_copia = EntradaIndice(
                no.dado.chave, no.dado.linhas[0] if no.dado.linhas else -1
            )
            dado_copia.linhas = list(no.dado.linhas)
        else:
            dado_copia = no.dado

        return NoABB(
            dado_copia,
            esquerda=self._clonar_no(no.esquerda),
            direita=self._clonar_no(no.direita),
        )

    def esta_vazia(self):
        return self.raiz is None

    def inserir(self, dado):
        """Insere um elemento na ABB usando o operador '<'."""
        self.raiz = self._inserir_rec(self.raiz, dado)

    def _inserir_rec(self, no, dado):
        if no is None:
            return NoABB(dado)

        if self._menor_que(dado, no.dado):
            no.esquerda = self._inserir_rec(no.esquerda, dado)
        elif self._menor_que(no.dado, dado):
            no.direita = self._inserir_rec(no.direita, dado)
        else:
            if isinstance(no.dado, EntradaIndice) and isinstance(dado, EntradaIndice):
                for linha in dado.linhas:
                    no.dado.adicionar_linha(linha)
            else:
                no.direita = self._inserir_rec(no.direita, dado)
        return no

    def _extracao_chave_busca(self, dado_ou_chave):
        if isinstance(dado_ou_chave, EntradaIndice):
            return dado_ou_chave.chave
        if isinstance(dado_ou_chave, Registro):
            return dado_ou_chave.obter_chave()
        return dado_ou_chave

    def _chave_do_no(self, no):
        return self._extracao_chave_busca(no.dado)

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
        Se o nó for EntradaIndice e 'linha_especifica' for informada, remove apenas
        aquela linha; se ainda restarem linhas, mantém a chave na árvore.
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
            if isinstance(no.dado, EntradaIndice) and linha_especifica is not None:
                if linha_especifica in no.dado.linhas:
                    no.dado.remover_linha(linha_especifica)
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
    Gerencia um arquivo de registros de tamanho fixo (um registro por linha)
    sem carregar o arquivo inteiro em memória.
    """

    TAM_CPF = 11
    TAM_NOME = 30
    TAM_DATA = 10
    TAM_FLAG = 1
    DELIMITADOR = ";"

    def __init__(self, caminho_arquivo):
        self.caminho_arquivo = caminho_arquivo
        if not os.path.exists(self.caminho_arquivo):
            with open(self.caminho_arquivo, "w", encoding="utf-8") as _:
                pass

    @property
    def tamanho_linha_bytes(self):
        return self.TAM_CPF + self.TAM_NOME + self.TAM_DATA + self.TAM_FLAG + 4

    # CORREÇÃO 1: cada campo é cortado e preenchido em BYTES, não em caracteres
    def _campo_bytes(self, texto, tam):
        b = str(texto).encode("utf-8")[:tam]
        b = b.decode("utf-8", errors="ignore").encode("utf-8")  # não corta caractere ao meio
        return b.ljust(tam)  # preenche com b" " até tam bytes

    def _formatar_linha(self, registro, deletado=False):
        d = self.DELIMITADOR.encode("utf-8")
        return (
            self._campo_bytes(registro.cpf, self.TAM_CPF) + d
            + self._campo_bytes(registro.nome, self.TAM_NOME) + d
            + self._campo_bytes(registro.data_nascimento, self.TAM_DATA) + d
            + (b"D" if deletado else b"A") + b"\n"
        )

    def _parsear_linha(self, linha_texto):
        if not linha_texto or not linha_texto.strip():
            return None
        partes = linha_texto.rstrip("\r\n").split(self.DELIMITADOR)
        if len(partes) < 4:
            return None
        cpf, nome, data_nasc, flag = partes[0], partes[1], partes[2], partes[3].strip()
        if flag == "D":
            return None
        return Registro(
            cpf=cpf.strip(), nome=nome.strip(), data_nascimento=data_nasc.strip()
        )

    def contar_linhas(self):
        tamanho_arquivo = os.path.getsize(self.caminho_arquivo)
        return tamanho_arquivo // self.tamanho_linha_bytes

    def append_registro(self, registro):
        """Insere o registro ao final do arquivo em O(1) sem deslocar linhas."""
        num_linha = self.contar_linhas() + 1
        linha_formatada = self._formatar_linha(registro, deletado=False)
        with open(self.caminho_arquivo, "ab") as f:
            f.write(linha_formatada)
        return num_linha

    def ler_linha(self, num_linha):
        """Lê diretamente a linha 'num_linha' (base 1) usando seek()."""
        if num_linha < 1 or num_linha > self.contar_linhas():
            return None
        offset = (num_linha - 1) * self.tamanho_linha_bytes
        with open(self.caminho_arquivo, "rb") as f:
            f.seek(offset)
            raw = f.read(self.tamanho_linha_bytes)
        return self._parsear_linha(raw.decode("utf-8"))

    def apagar_linha_sem_deslocar(self, num_linha):
        """Preenche a linha no arquivo com espaços em branco, sem deslocar outras."""
        if num_linha < 1 or num_linha > self.contar_linhas():
            return False
        offset = (num_linha - 1) * self.tamanho_linha_bytes
        linha_vazia = (" " * (self.tamanho_linha_bytes - 1)) + "\n"
        with open(self.caminho_arquivo, "r+b") as f:
            f.seek(offset)
            f.write(linha_vazia.encode("utf-8"))
        return True

    def iterar_linhas_com_indice(self):
        """Gera (num_linha, Registro) streaming linha a linha sem lista em memória."""
        total = self.contar_linhas()
        with open(self.caminho_arquivo, "rb") as f:
            for num_linha in range(1, total + 1):
                raw = f.read(self.tamanho_linha_bytes)
                reg = self._parsear_linha(raw.decode("utf-8"))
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
        # CORREÇÃO 1 (complemento): usa o registro como foi gravado (já truncado em bytes)
        gravado = self.arquivo.ler_linha(num_linha)
        for campo, abb in self.indices.items():
            abb.inserir(EntradaIndice(gravado.obter_chave(campo), num_linha))
        return num_linha

    def buscar_por_campo(self, campo, valor_chave):
        """Busca primeiro na ABB; se não achar, não consulta registros do arquivo."""
        if campo not in self.indices:
            raise KeyError(f"Índice para o campo '{campo}' não foi criado.")

        # CORREÇÃO 2: a chave de busca passa pela mesma normalização da inserção
        valor_chave = Registro.normalizar_chave(campo, valor_chave)

        abb = self.indices[campo]
        entrada = abb.buscar(valor_chave)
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

        # CORREÇÃO 1 (complemento): _formatar_linha agora devolve bytes -> modo "wb"
        with open(caminho_saida, "wb") as out:
            for entrada in entradas_ordenadas:
                for num_linha in entrada.linhas:
                    reg = self.arquivo.ler_linha(num_linha)
                    if reg is not None:
                        out.write(self.arquivo._formatar_linha(reg, deletado=False))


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

    # Gera o arquivo ordenado apenas se ainda não existir (ou atualiza conforme fluxo desejado)
    if not os.path.exists(arq_ordenado_nasc):
        sbd.exportar_arquivo_ordenado("data_nascimento", arq_ordenado_nasc)
        print(f"[INFO] Arquivo ordenado '{arq_ordenado_nasc}' criado.")
    else:
        print(f"[OK] Arquivo ordenado '{arq_ordenado_nasc}' já existe. Mantendo conteúdo atual.")


