"""Dados e restricoes das placas suportadas pela easypin."""

BOARD_RESTRICTIONS = {
    "ESP32": {
        "valid_range": (0, 39),
        "reserved_pins": set(range(6, 12)),
        "input_only_pins": set(range(34, 40)),
        "pwm_pins": set(range(0, 34)) - set(range(6, 12)),
        "pwm_resolution_range": (1, 16),
        "pwm_frequency_range": (1, 40_000_000),
        "i2c_frequency_range": (10_000, 1_000_000),
        "uart_baud_range": (300, 5_000_000),
    },
    "ARDUINO_UNO": {
        "valid_range": (0, 19),
        "reserved_pins": set(),
        "input_only_pins": set(),
        "pwm_pins": {3, 5, 6, 9, 10, 11},
        "pwm_resolution_range": (8, 8),
        "pwm_frequency_range": (1, 62_500),
        "i2c_frequency_range": (10_000, 400_000),
        "uart_baud_range": (300, 2_000_000),
    },
}

CPP_RESERVED_WORDS = {
    "alignas", "alignof", "and", "asm", "auto", "bool", "break", "case",
    "catch", "char", "class", "const", "constexpr", "continue", "default",
    "delete", "do", "double", "else", "enum", "explicit", "export",
    "extern", "false", "float", "for", "friend", "goto", "if", "inline",
    "int", "long", "namespace", "new", "nullptr", "operator", "private",
    "protected", "public", "register", "return", "short", "signed",
    "sizeof", "static", "struct", "switch", "template", "this", "throw",
    "true", "try", "typedef", "typename", "union", "unsigned", "using",
    "virtual", "void", "volatile", "while",
}
