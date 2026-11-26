"""Analisador sintatico e construcao da AST da easypin."""

from typing import Any
from ply import yacc
from .lexer import build_lexer, find_column, tokens


def _location(p, index: int) -> dict[str, int]:
    return {
        "line": p.lineno(index),
        "column": find_column(p.lexer.source_text, p.lexpos(index)),
    }


def p_program(p):
    """program : board_decl"""
    p[0] = p[1]


def p_board_decl(p):
    """board_decl : BOARD ID OPEN_CB declaration_list CLOSE_CB"""
    p[0] = {"type": "board", "name": p[2], **_location(p, 1), "declarations": p[4]}


def p_declaration_list_recursive(p):
    """declaration_list : declaration_list declaration"""
    p[0] = p[1] + [p[2]]


def p_declaration_list_empty(p):
    """declaration_list : empty"""
    p[0] = []


def p_declaration(p):
    """declaration : pin_decl
                   | pwm_decl
                   | i2c_decl
                   | uart_decl"""
    p[0] = p[1]


def p_pin_decl(p):
    """pin_decl : PIN ID INT_CONST mode pin_initial_opt END_CMD"""
    p[0] = {
        "type": "pin", "name": p[2], "number": p[3], "mode": p[4],
        "initial": p[5], **_location(p, 1),
    }


def p_pin_initial(p):
    """pin_initial_opt : INITIAL level"""
    p[0] = p[2]


def p_pin_initial_empty(p):
    """pin_initial_opt : empty"""
    p[0] = None


def p_mode(p):
    """mode : INPUT
            | OUTPUT
            | INPUT_PULLUP"""
    p[0] = p[1]


def p_level(p):
    """level : HIGH
             | LOW"""
    p[0] = p[1]


def p_pwm_decl(p):
    """pwm_decl : PWM ID INT_CONST OPEN_CB property_list CLOSE_CB"""
    p[0] = {"type": "pwm", "name": p[2], "number": p[3], "properties": p[5], **_location(p, 1)}


def p_i2c_decl(p):
    """i2c_decl : I2C ID OPEN_CB property_list CLOSE_CB"""
    p[0] = {"type": "i2c", "name": p[2], "properties": p[4], **_location(p, 1)}


def p_uart_decl(p):
    """uart_decl : UART ID OPEN_CB property_list CLOSE_CB"""
    p[0] = {"type": "uart", "name": p[2], "properties": p[4], **_location(p, 1)}


def p_property_list_recursive(p):
    """property_list : property_list property"""
    p[0] = p[1] + [p[2]]


def p_property_list_empty(p):
    """property_list : empty"""
    p[0] = []


def _property(p, key: str, value: Any) -> dict[str, Any]:
    return {"key": key, "value": value, **_location(p, 1)}


def p_property_frequency(p):
    """property : FREQUENCY INT_CONST END_CMD"""
    p[0] = _property(p, "frequency", p[2])


def p_property_resolution(p):
    """property : RESOLUTION INT_CONST END_CMD"""
    p[0] = _property(p, "resolution", p[2])


def p_property_initial(p):
    """property : INITIAL INT_CONST END_CMD"""
    p[0] = _property(p, "initial", p[2])


def p_property_sda(p):
    """property : SDA INT_CONST END_CMD"""
    p[0] = _property(p, "sda", p[2])


def p_property_scl(p):
    """property : SCL INT_CONST END_CMD"""
    p[0] = _property(p, "scl", p[2])


def p_property_tx(p):
    """property : TX INT_CONST END_CMD"""
    p[0] = _property(p, "tx", p[2])


def p_property_rx(p):
    """property : RX INT_CONST END_CMD"""
    p[0] = _property(p, "rx", p[2])


def p_property_baud(p):
    """property : BAUD INT_CONST END_CMD"""
    p[0] = _property(p, "baud", p[2])


def p_empty(p):
    """empty :"""
    p[0] = None


def p_error(p):
    if p is None:
        _parser.syntax_errors.append(
            "Erro sintatico: fim de arquivo inesperado. Verifique chaves e pontos e virgulas."
        )
        return
    column = find_column(p.lexer.source_text, p.lexpos)
    _parser.syntax_errors.append(
        f"Erro sintatico: token inesperado {p.value!r} (tipo {p.type}) "
        f"na linha {p.lineno}, coluna {column}."
    )


_lexer = build_lexer()
_parser = yacc.yacc(debug=False, write_tables=False)
_parser.syntax_errors = []


def parse_source(source: str):
    _lexer.lineno = 1
    _lexer.source_text = source
    _lexer.errors = []
    _parser.syntax_errors = []
    ast = _parser.parse(source, lexer=_lexer, tracking=True)
    errors = [*_lexer.errors, *_parser.syntax_errors]
    return (None, errors) if errors else (ast, [])
