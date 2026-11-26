"""Back-end: geracao de sketch Arduino C++ a partir da AST validada."""


def generate_arduino_code(ast, table, source_name=""):
    board = ast["name"]
    decls = [table[d["name"]] for d in ast["declarations"]]
    lines = ["// Codigo gerado automaticamente pelo compilador easypin.", f"// Placa selecionada: {board}"]
    if source_name:
        lines.append(f"// Arquivo-fonte: {source_name}")
    lines.extend(["", "#include <Arduino.h>"])
    if any(d["type"] == "i2c" for d in decls):
        lines.append("#include <Wire.h>")
    lines.append("")

    uart_objects, uart_index = {}, 1
    for d in decls:
        name, kind = d["name"], d["type"]
        if kind in {"pin", "pwm"}:
            lines.append(f"constexpr uint8_t {name} = {d['number']};")
        elif kind == "i2c":
            lines += [f"constexpr uint8_t {name}_SDA = {d['sda']};", f"constexpr uint8_t {name}_SCL = {d['scl']};", f"constexpr uint32_t {name}_FREQUENCY = {d['frequency']};"]
        elif kind == "uart":
            lines += [f"constexpr uint8_t {name}_TX = {d['tx']};", f"constexpr uint8_t {name}_RX = {d['rx']};", f"constexpr uint32_t {name}_BAUD = {d['baud']};"]
            if board == "ESP32":
                uart_objects[name] = f"{name}_SERIAL"
                lines.append(f"HardwareSerial {uart_objects[name]}({uart_index});")
                uart_index += 1
    if decls:
        lines.append("")

    lines.append("void setup() {")
    for d in decls:
        name, kind = d["name"], d["type"]
        if kind == "pin":
            if d["initial"] is not None:
                lines.append(f"    digitalWrite({name}, {d['initial']});")
            lines.append(f"    pinMode({name}, {d['mode']});")
        elif kind == "pwm":
            if board == "ESP32":
                lines += [f"    ledcAttach({name}, {d['frequency']}, {d['resolution']});", f"    ledcWrite({name}, {d['initial']});"]
            else:
                lines += [f"    pinMode({name}, OUTPUT);", f"    analogWrite({name}, {d['initial']});"]
        elif kind == "i2c":
            if board == "ESP32":
                lines.append(f"    Wire.begin({name}_SDA, {name}_SCL, {name}_FREQUENCY);")
            else:
                lines += ["    Wire.begin();", f"    Wire.setClock({name}_FREQUENCY);"]
        elif kind == "uart":
            if board == "ESP32":
                lines.append(f"    {uart_objects[name]}.begin({name}_BAUD, SERIAL_8N1, {name}_RX, {name}_TX);")
            else:
                lines.append(f"    Serial.begin({name}_BAUD);")
    lines += ["}", "", "void loop() {", "    // Logica principal da aplicacao.", "}", ""]
    return "\n".join(lines)
