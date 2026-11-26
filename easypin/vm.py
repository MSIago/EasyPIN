"""Maquina virtual simples para executar o bytecode da easypin."""

import json


def execute_bytecode(bytecode):
    state = {"board": None, "resources": {}}
    print("\n=== VM EXECUTION TRACE ===")
    print(f"  {'PC':>3}  {'Instrucao':<43} Efeito")
    print("  " + "-" * 88)
    for pc, ins in enumerate(bytecode):
        op = ins[0]
        if op == "BOARD":
            state["board"] = ins[1]; rendered = f"BOARD {ins[1]}"; effect = "placa inicializada"
        elif op == "PINMODE":
            _, number, mode, name, initial = ins
            state["resources"][name] = {"type": "pin", "number": number, "mode": mode, "initial": initial}
            rendered = f"PINMODE {number} {mode} {initial or '-'}"; effect = f"pino {name} configurado"
        elif op == "PWM":
            _, number, frequency, resolution, initial, name = ins
            state["resources"][name] = {"type": "pwm", "number": number, "frequency": frequency, "resolution": resolution, "initial": initial}
            rendered = f"PWM {number} {frequency}Hz {resolution}b init={initial}"; effect = f"PWM {name} configurado"
        elif op == "I2C":
            _, sda, scl, frequency, name = ins
            state["resources"][name] = {"type": "i2c", "sda": sda, "scl": scl, "frequency": frequency}
            rendered = f"I2C SDA={sda} SCL={scl} {frequency}Hz"; effect = f"barramento {name} configurado"
        elif op == "UART":
            _, tx, rx, baud, name = ins
            state["resources"][name] = {"type": "uart", "tx": tx, "rx": rx, "baud": baud}
            rendered = f"UART TX={tx} RX={rx} baud={baud}"; effect = f"porta {name} configurada"
        else:
            raise RuntimeError(f"Opcode desconhecido no PC {pc}: {op!r}")
        print(f"  {pc:>3}  {rendered:<43} {effect}")
    print("\n=== ESTADO FINAL DA VM ===")
    print(json.dumps(state, indent=2, ensure_ascii=False))
    return state
