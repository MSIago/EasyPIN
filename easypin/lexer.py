"""Analisador lexico da easypin, implementado com PLY Lex."""

from ply import lex

reserved = {
    "board": "BOARD", "pin": "PIN", "pwm": "PWM", "i2c": "I2C",
    "uart": "UART", "initial": "INITIAL", "frequency": "FREQUENCY",
    "resolution": "RESOLUTION", "sda": "SDA", "scl": "SCL",
    "tx": "TX", "rx": "RX", "baud": "BAUD", "INPUT": "INPUT",
    "OUTPUT": "OUTPUT", "INPUT_PULLUP": "INPUT_PULLUP",
    "HIGH": "HIGH", "LOW": "LOW",
}

tokens = ("ID", "INT_CONST", "OPEN_CB", "CLOSE_CB", "END_CMD") + tuple(reserved.values())

t_OPEN_CB = r"\{"
t_CLOSE_CB = r"\}"
t_END_CMD = r";"
t_ignore = " \t\r"
t_ignore_COMMENT = r"//[^\n]*"


def find_column(source: str, lexpos: int) -> int:
    line_start = source.rfind("\n", 0, lexpos) + 1
    return lexpos - line_start + 1


def t_INT_CONST(t):
    r"\d+"
    t.value = int(t.value)
    return t


def t_ID(t):
    r"[a-zA-Z_]\w*"
    t.type = reserved.get(t.value, "ID")
    return t


def t_newline(t):
    r"\n+"
    t.lexer.lineno += len(t.value)


def t_error(t):
    column = find_column(t.lexer.source_text, t.lexpos)
    t.lexer.errors.append(
        f"Erro lexico: caractere invalido {t.value[0]!r} "
        f"na linha {t.lineno}, coluna {column}."
    )
    t.lexer.skip(1)


def build_lexer():
    lexer = lex.lex()
    lexer.lineno = 1
    lexer.source_text = ""
    lexer.errors = []
    return lexer
