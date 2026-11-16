# Compilador de DSL de pinagem de microcontroladores
# Disciplina de Compiladores — Etapa 1: Léxico e Sintático

import sys
from ply import lex
from ply import yacc

# ---------------------------------------------------------------------------
# LÉXICO
# ---------------------------------------------------------------------------

# Palavras reservadas: mapeadas em t_ID, seguindo o padrão do notebook 01
reserved = {
    "board":        "BOARD",
    "pin":          "PIN",
    "INPUT":        "INPUT",
    "OUTPUT":       "OUTPUT",
    "INPUT_PULLUP": "INPUT_PULLUP",
}

tokens = (
    "ID",
    "INT_CONST",
    "OPEN_CB",
    "CLOSE_CB",
    "END_CMD",
) + tuple(reserved.values())



t_OPEN_CB = r'\{'
t_CLOSE_CB = r'\}'
t_END_CMD  = r';'

# Comentário ignorado pelo lexer
t_ignore_COMMENT = r'//[^\n]*'

# Espaços, tabulações e retorno de carro ignorados
t_ignore = ' \t\r'


def t_INT_CONST(t):
    r'\d+'
    # Notebook 01 usa t_CONSTANTE_INTEIRA como string; aqui convertemos para
    # int imediatamente, conforme exigido pelo PROMPT (valor não fica como str)
    t.value = int(t.value)
    return t


def t_ID(t):
    r'[a-zA-Z_]\w*'
    # Verifica se o lexema é palavra reservada
    t.type = reserved.get(t.value, 'ID')
    return t


def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)
    # Registra posição do último '\n' para cálculo de coluna real
    t.lexer.last_newline = t.lexpos + len(t.value) - 1


def t_error(t):
    col = t.lexpos - t.lexer.last_newline
    print(f"Erro léxico: caractere inválido '{t.value[0]}' "
          f"na linha {t.lineno}, coluna {col}")
    t.lexer.skip(1)


# ---------------------------------------------------------------------------
# FUNÇÕES AUXILIARES
# ---------------------------------------------------------------------------

def _coluna(p, indice):
    """Calcula a coluna real de p[indice] usando last_newline do lexer."""
    token = p.slice[indice]
    return token.lexpos - p.lexer.last_newline


# ---------------------------------------------------------------------------
# PARSER
# ---------------------------------------------------------------------------
#
#   program    : board_decl
#   board_decl : BOARD ID '{' pin_list '}'
#   pin_list   : pin_list pin_decl | empty
#   pin_decl   : PIN ID INT_CONST mode ';'
#   mode       : INPUT | OUTPUT | INPUT_PULLUP
#

def p_program(p):
    """program : board_decl"""
    p[0] = p[1]


def p_board_decl(p):
    """board_decl : BOARD ID OPEN_CB pin_list CLOSE_CB"""
    p[0] = {"board": p[2], "pins": p[4]}


def p_pin_list_recursiva(p):
    """pin_list : pin_list pin_decl"""
    p[0] = p[1] + [p[2]]


def p_pin_list_vazia(p):
    """pin_list : empty"""
    p[0] = []


def p_pin_decl(p):
    """pin_decl : PIN ID INT_CONST mode END_CMD"""
    p[0] = {
        "name":   p[2],
        "number": p[3],   # já é int (t_INT_CONST converte)
        "mode":   p[4],
        "line":   p.lineno(2),
    }


def p_mode(p):
    """mode : INPUT
            | OUTPUT
            | INPUT_PULLUP"""
    p[0] = p[1]


def p_empty(p):
    """empty :"""
    pass


def p_error(p):
    if p is None:
        print("Erro sintático: fim de arquivo inesperado.")
    else:
        col = p.lexpos - p.lexer.last_newline
        print(f"Erro sintático: token inesperado '{p.value}' "
              f"(tipo {p.type}) na linha {p.lineno}, coluna {col}")


# ---------------------------------------------------------------------------
# ANÁLISE SEMÂNTICA — TABELA DE SÍMBOLOS
# ---------------------------------------------------------------------------

class SemanticError(Exception):
    """Erro semântico com mensagem formatada (padrão do notebook 02)."""
    pass


# Tabela de símbolos global: nome_pino -> {"numero", "modo", "linha"}
tabela_simbolos = {}

# Log de verificações semânticas
log_semantico = []

# Restrições por placa em estrutura de dados — fácil estender com novas placas
# (padrão "tabela de dados" do PROMPT, sem ifs espalhados)
#
#   range_valido   : (min, max) inclusive de pinos físicos da placa
#   pinos_reservados: números bloqueados (ex.: flash do ESP32)
#   somente_input  : números que só aceitam modo INPUT
#
RESTRICOES_PLACA = {
    "ESP32": {
        "range_valido":      (0, 39),
        "pinos_reservados":  list(range(6, 12)),   # pinos 6-11: flash interna
        "somente_input":     list(range(34, 40)),  # pinos 34-39: apenas entrada
    },
    "ARDUINO_UNO": {
        "range_valido":      (0, 13),
        "pinos_reservados":  [],
        "somente_input":     [],
    },
}


def sa_insert_symbol(nome, numero, modo, linha):
    """
    Insere pino na tabela de símbolos.
    Lança SemanticError se nome ou número já estiver declarado
    (reporta a linha da primeira ocorrência — padrão do notebook 02).
    """
    global tabela_simbolos

    # Verifica nome de pino repetido
    if nome in tabela_simbolos:
        linha_orig = tabela_simbolos[nome]["linha"]
        raise SemanticError(
            f"Erro semântico (linha {linha}): pino '{nome}' já declarado "
            f"na linha {linha_orig}."
        )

    # Verifica número de pino repetido
    for nome_existente, dados in tabela_simbolos.items():
        if dados["numero"] == numero:
            linha_orig = dados["linha"]
            raise SemanticError(
                f"Erro semântico (linha {linha}): número de pino {numero} "
                f"já usado por '{nome_existente}' (linha {linha_orig})."
            )

    tabela_simbolos[nome] = {"numero": numero, "modo": modo, "linha": linha}
    log_semantico.append(
        f"[OK] '{nome}': pino={numero}, modo={modo} (linha {linha})"
    )


def sa_lookup_symbol(nome):
    """
    Busca pino na tabela de símbolos.
    Lança SemanticError se não encontrado (padrão do notebook 02).
    """
    if nome in tabela_simbolos:
        return tabela_simbolos[nome]
    raise SemanticError(f"Pino '{nome}' não declarado.")


def sa_verificar_restricoes_placa(board, nome, numero, modo, linha):
    """
    Verifica restrições físicas da placa consultando RESTRICOES_PLACA.
    Sem ifs espalhados: toda a lógica lê a tabela de dados.
    """
    if board not in RESTRICOES_PLACA:
        log_semantico.append(
            f"[AVISO] Placa '{board}' sem restrições cadastradas; "
            f"verificações de intervalo ignoradas."
        )
        return

    restricoes = RESTRICOES_PLACA[board]
    min_pino, max_pino = restricoes["range_valido"]

    # Número fora do intervalo válido da placa
    if not (min_pino <= numero <= max_pino):
        raise SemanticError(
            f"Erro semântico (linha {linha}): pino {numero} fora do "
            f"intervalo válido para {board} ({min_pino}–{max_pino})."
        )

    # Pino reservado pelo sistema (ex.: flash)
    if numero in restricoes["pinos_reservados"]:
        raise SemanticError(
            f"Erro semântico (linha {linha}): pino {numero} é reservado "
            f"em {board} (flash interna) e não pode ser usado."
        )

    # Pino somente INPUT
    if numero in restricoes["somente_input"] and modo != "INPUT":
        raise SemanticError(
            f"Erro semântico (linha {linha}): pino {numero} no {board} "
            f"só aceita modo INPUT (declarado como '{modo}')."
        )


def analisar_semantica(ast):
    """
    Percorre a AST e preenche a tabela de símbolos aplicando todas as
    verificações semânticas. Segue o padrão sa_* do notebook 02.
    Retorna True se sem erros, False caso contrário.
    """
    global tabela_simbolos, log_semantico
    tabela_simbolos.clear()
    log_semantico.clear()

    board = ast["board"]

    try:
        for pino in ast["pins"]:
            nome   = pino["name"]
            numero = pino["number"]
            modo   = pino["mode"]
            linha  = pino["line"]

            # 1. Restrições da placa (intervalo, reservados, somente_input)
            sa_verificar_restricoes_placa(board, nome, numero, modo, linha)

            # 2. Unicidade de nome e número na tabela
            sa_insert_symbol(nome, numero, modo, linha)

        return True

    except SemanticError as e:
        print(e)
        return False


def imprimir_relatorio():
    """Exibe tabela de símbolos final e log de verificações no terminal."""
    print("\n=== TABELA DE SÍMBOLOS ===")
    print(f"  {'Nome':<15} {'Pino':>5}  {'Modo':<15} {'Linha':>5}")
    print("  " + "-" * 44)
    for nome, dados in tabela_simbolos.items():
        print(
            f"  {nome:<15} {dados['numero']:>5}  "
            f"{dados['modo']:<15} {dados['linha']:>5}"
        )

    print("\n=== LOG DE VERIFICAÇÕES ===")
    for entrada in log_semantico:
        print(" ", entrada)


# ---------------------------------------------------------------------------
# INICIALIZAÇÃO DO LEXER E PARSER
# ---------------------------------------------------------------------------

lexer  = lex.lex()
parser = yacc.yacc(debug=False, write_tables=False)


# ---------------------------------------------------------------------------
# GERAÇÃO DE BYTECODE E MÁQUINA VIRTUAL
# ---------------------------------------------------------------------------

def gerar_bytecode(ast):
    """
    Percorre a AST e gera uma lista linear de instruções.
    Padrão do notebook 03: o parser (aqui a AST) produz a sequência
    de instruções que a VM vai consumir.

    Formato:
        ("BOARD",   nome_da_placa)
        ("PINMODE", numero_int, modo_str, nome_str)
    """
    bytecode = [("BOARD", ast["board"])]
    for pino in ast["pins"]:
        bytecode.append(
            ("PINMODE", pino["number"], pino["mode"], pino["name"])
        )
    return bytecode


def vm_execute_bytecode(bytecode):
    """
    Executa o bytecode com um PC explícito e imprime rastreio passo a passo.
    Segue o 'VM Execution Trace' do notebook 03: PC | instrução | estado atual.
    Ao final, mostra o estado consolidado de todos os pinos configurados.
    """
    estado_pinos = {}   # numero -> {"name", "mode"}
    pc = 0

    print("\n=== VM EXECUTION TRACE ===")
    print(f"  {'PC':>3}  {'Instrução':<30}  Efeito")
    print("  " + "-" * 60)

    while pc < len(bytecode):
        instrucao = bytecode[pc]
        op = instrucao[0]

        if op == "BOARD":
            board = instrucao[1]
            linha_inst = f"BOARD {board}"
            efeito     = f"placa inicializada: {board}"

        elif op == "PINMODE":
            numero, modo, nome = instrucao[1], instrucao[2], instrucao[3]
            estado_pinos[numero] = {"name": nome, "mode": modo}
            linha_inst = f"PINMODE {numero} {modo}"
            efeito     = f"{nome} (pino {numero}) configurado como {modo}"

        else:
            linha_inst = str(instrucao)
            efeito     = "instrução desconhecida"

        print(f"  {pc:>3}  {linha_inst:<30}  {efeito}")
        pc += 1

    print("\n=== ESTADO FINAL DOS PINOS ===")
    print(f"  {'Pino':>5}  {'Nome':<15}  Modo")
    print("  " + "-" * 36)
    for numero in sorted(estado_pinos):
        d = estado_pinos[numero]
        print(f"  {numero:>5}  {d['name']:<15}  {d['mode']}")


# ---------------------------------------------------------------------------
# INTERFACE PÚBLICA
# ---------------------------------------------------------------------------

def parse(source: str):
    """Analisa source (string) e devolve a AST ou None em caso de erro."""
    lexer.lineno     = 1          # reseta contador de linhas (notebook 01)
    lexer.last_newline = 0        # reseta referência de coluna
    return parser.parse(source, lexer=lexer)


# ---------------------------------------------------------------------------
# PONTO DE ENTRADA
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python main.py <arquivo.dsl>")
        sys.exit(1)

    caminho = sys.argv[1]
    with open(caminho, encoding="utf-8") as f:   # with + encoding, sem abrir raw
        fonte = f.read()

    ast = parse(fonte)

    if ast:
        print("=== AST ===")
        print(f"Board : {ast['board']}")
        print("Pinos :")
        for p in ast["pins"]:
            print(f"  {p['name']:15s} pino={p['number']:>3d}  modo={p['mode']}"
                  f"  (linha {p['line']})")

        ok = analisar_semantica(ast)
        imprimir_relatorio()

        if not ok:
            print("\nAnálise semântica falhou — veja os erros acima.")
            sys.exit(1)

        bytecode = gerar_bytecode(ast)

        print("\n=== BYTECODE GERADO ===")
        for i, instrucao in enumerate(bytecode):
            print(f"  [{i:>2}] {instrucao}")

        vm_execute_bytecode(bytecode)
    else:
        print("Análise falhou — veja os erros acima.")
        sys.exit(1)
