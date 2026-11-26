"""Analise semantica, tabela de simbolos e conflitos de hardware."""

from typing import Any
from .boards import BOARD_RESTRICTIONS, CPP_RESERVED_WORDS


class SemanticError(Exception):
    pass


def _error(line: int, message: str) -> SemanticError:
    return SemanticError(f"Erro semantico (linha {line}): {message}")


def _properties(decl, allowed, required):
    values, errors = {}, []
    for prop in decl["properties"]:
        key = prop["key"]
        if key not in allowed:
            errors.append(str(_error(prop["line"], f"propriedade {key!r} nao permitida em {decl['type']}.")))
        elif key in values:
            errors.append(str(_error(prop["line"], f"propriedade {key!r} repetida em {decl['name']!r}.")))
        else:
            values[key] = prop["value"]
    for key in sorted(required - values.keys()):
        errors.append(str(_error(decl["line"], f"{decl['type']} {decl['name']!r} nao declarou {key!r}.")))
    return values, errors


def analyze_semantics(ast: dict[str, Any]):
    errors, table, log = [], {}, []
    board = ast["name"]
    if board not in BOARD_RESTRICTIONS:
        available = ", ".join(sorted(BOARD_RESTRICTIONS))
        return {}, [], [str(_error(ast["line"], f"placa {board!r} nao suportada. Placas: {available}."))]

    rules = BOARD_RESTRICTIONS[board]
    names = {}
    used_pins = {}

    def reserve_name(decl):
        name, line = decl["name"], decl["line"]
        if name in CPP_RESERVED_WORDS:
            raise _error(line, f"{name!r} e palavra reservada de C++.")
        if name in names:
            old_type, old_line = names[name]
            raise _error(line, f"nome {name!r} ja usado por {old_type} na linha {old_line}.")
        names[name] = (decl["type"], line)

    def reserve_pin(number, owner, role, line):
        minimum, maximum = rules["valid_range"]
        if not minimum <= number <= maximum:
            raise _error(line, f"pino {number} fora do intervalo de {board} ({minimum}-{maximum}).")
        if number in rules["reserved_pins"]:
            raise _error(line, f"pino {number} e reservado em {board}.")
        if number in used_pins:
            old_owner, old_role, old_line = used_pins[number]
            raise _error(line, f"pino {number}, usado como {role} de {owner!r}, ja pertence a {old_role} de {old_owner!r} na linha {old_line}.")
        used_pins[number] = (owner, role, line)

    for decl in ast["declarations"]:
        try:
            reserve_name(decl)
            kind = decl["type"]
            values, local_errors = {}, []

            if kind == "pin":
                reserve_pin(decl["number"], decl["name"], "pin", decl["line"])
                if decl["number"] in rules["input_only_pins"] and decl["mode"] != "INPUT":
                    raise _error(decl["line"], f"pino {decl['number']} aceita somente INPUT em {board}.")
                if decl["initial"] is not None and decl["mode"] != "OUTPUT":
                    raise _error(decl["line"], "initial HIGH/LOW exige modo OUTPUT.")

            elif kind == "pwm":
                values, local_errors = _properties(decl, {"frequency", "resolution", "initial"}, {"frequency", "resolution", "initial"})
                if not local_errors:
                    reserve_pin(decl["number"], decl["name"], "PWM", decl["line"])
                    if decl["number"] not in rules["pwm_pins"]:
                        raise _error(decl["line"], f"pino {decl['number']} nao suporta PWM em {board}.")
                    rmin, rmax = rules["pwm_resolution_range"]
                    if not rmin <= values["resolution"] <= rmax:
                        raise _error(decl["line"], f"resolucao PWM deve estar entre {rmin} e {rmax} bits.")
                    fmin, fmax = rules["pwm_frequency_range"]
                    if not fmin <= values["frequency"] <= fmax:
                        raise _error(decl["line"], f"frequencia PWM deve estar entre {fmin} e {fmax} Hz.")
                    vmax = (2 ** values["resolution"]) - 1
                    if not 0 <= values["initial"] <= vmax:
                        raise _error(decl["line"], f"valor PWM inicial fora do intervalo 0-{vmax}.")

            elif kind == "i2c":
                values, local_errors = _properties(decl, {"sda", "scl", "frequency"}, {"sda", "scl", "frequency"})
                if not local_errors:
                    if values["sda"] == values["scl"]:
                        raise _error(decl["line"], "SDA e SCL devem usar pinos diferentes.")
                    reserve_pin(values["sda"], decl["name"], "SDA", decl["line"])
                    reserve_pin(values["scl"], decl["name"], "SCL", decl["line"])
                    fmin, fmax = rules["i2c_frequency_range"]
                    if not fmin <= values["frequency"] <= fmax:
                        raise _error(decl["line"], f"frequencia I2C deve estar entre {fmin} e {fmax} Hz.")

            elif kind == "uart":
                values, local_errors = _properties(decl, {"tx", "rx", "baud"}, {"tx", "rx", "baud"})
                if not local_errors:
                    if values["tx"] == values["rx"]:
                        raise _error(decl["line"], "TX e RX devem usar pinos diferentes.")
                    reserve_pin(values["tx"], decl["name"], "TX", decl["line"])
                    reserve_pin(values["rx"], decl["name"], "RX", decl["line"])
                    bmin, bmax = rules["uart_baud_range"]
                    if not bmin <= values["baud"] <= bmax:
                        raise _error(decl["line"], f"baud deve estar entre {bmin} e {bmax}.")

            errors.extend(local_errors)
            if local_errors:
                continue
            table[decl["name"]] = {**decl, **values}
            log.append(f"[OK] {kind} {decl['name']!r} validado na linha {decl['line']}")
        except SemanticError as exc:
            errors.append(str(exc))

    return table, log, errors
