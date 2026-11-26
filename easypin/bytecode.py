"""Geracao da representacao intermediaria da easypin."""


def generate_bytecode(ast, table):
    code = [("BOARD", ast["name"])]
    for decl in ast["declarations"]:
        d = table[decl["name"]]
        if d["type"] == "pin":
            code.append(("PINMODE", d["number"], d["mode"], d["name"], d["initial"]))
        elif d["type"] == "pwm":
            code.append(("PWM", d["number"], d["frequency"], d["resolution"], d["initial"], d["name"]))
        elif d["type"] == "i2c":
            code.append(("I2C", d["sda"], d["scl"], d["frequency"], d["name"]))
        elif d["type"] == "uart":
            code.append(("UART", d["tx"], d["rx"], d["baud"], d["name"]))
    return code
