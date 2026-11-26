# EasyPIN — Compilador de DSL de Pinagem de Microcontroladores

Trabalho prático final da disciplina **Teoria da Computação e Compiladores**.  
Implementa um compilador completo para uma DSL de configuração de pinos de microcontroladores, cobrindo as fases de **análise léxica**, **sintática**, **semântica** e **geração de bytecode + máquina virtual**.

---

## Sumário

- [Visão Geral](#visão-geral)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Uso](#uso)
- [A Linguagem (DSL)](#a-linguagem-dsl)
  - [Gramática](#gramática)
  - [Tokens](#tokens)
  - [Exemplo de Entrada](#exemplo-de-entrada)
- [Arquitetura do Compilador](#arquitetura-do-compilador)
- [Verificações Semânticas](#verificações-semânticas)
- [Saída do Compilador](#saída-do-compilador)
- [Casos de Erro](#casos-de-erro)
- [Estrutura do Projeto](#estrutura-do-projeto)

---

## Visão Geral

A **EasyPIN** é uma linguagem de domínio específico para descrição da pinagem de microcontroladores. Em vez de configurar pinos manualmente em C/C++ (onde erros de número de pino ou modo inválido só aparecem em tempo de execução), a DSL valida estaticamente:

- Nomes e números de pinos duplicados
- Pinos fora do intervalo físico da placa
- Pinos reservados pelo sistema (ex.: pinos de flash no ESP32)
- Modos incompatíveis com o hardware (ex.: pinos 34–39 do ESP32 são somente leitura)

---

## Requisitos

- Python 3.10+
- [PLY](https://github.com/dabeaz/ply) (Python Lex-Yacc)

---

## Instalação

```bash
# Clone o repositório
git clone https://github.com/MSIago/EasyPIN.git
cd EasyPIN

# Crie e ative o ambiente virtual
python3 -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows

# Instale a dependência
pip install ply
```

---

## Uso

```bash
python main.py <arquivo.dsl> <arquivo_gerado.ino>
```

**Exemplo:**

```bash
python main.py entrada.dsl pinagem.ino
```

O compilador executa o pipeline completo e imprime:

1. **AST** — representação interna da estrutura
2. **Tabela de Símbolos** — pinos validados com número, modo e linha
3. **Log de Verificações** — resultado de cada verificação semântica
4. **Bytecode gerado** — instruções lineares
5. **VM Execution Trace** — execução passo a passo com PC
6. **Estado Final dos Pinos** — configuração resultante

---

## A Linguagem (DSL)

### Gramática

```
program    : board_decl
board_decl : BOARD ID '{' pin_list '}'
pin_list   : pin_list pin_decl
           | empty
pin_decl   : PIN ID INT_CONST mode ';'
mode       : INPUT
           | OUTPUT
           | INPUT_PULLUP
```

### Tokens

| Token | Descrição | Exemplo |
|---|---|---|
| `BOARD` | Palavra-chave de declaração de placa | `board` |
| `PIN` | Palavra-chave de declaração de pino | `pin` |
| `ID` | Identificador (nome da placa ou do pino) | `ESP32`, `LED` |
| `INT_CONST` | Número inteiro do pino | `2`, `34` |
| `INPUT` | Modo de entrada digital | `INPUT` |
| `OUTPUT` | Modo de saída digital | `OUTPUT` |
| `INPUT_PULLUP` | Entrada com resistor pull-up interno | `INPUT_PULLUP` |
| `//` | Comentário de linha (descartado pelo lexer) | `// texto` |

### Exemplo de Entrada

```dsl
board ESP32 {
    pin LED      2  OUTPUT;
    pin BUTTON   4  INPUT_PULLUP;
    pin SENSOR  34  INPUT;    // pino somente leitura
}
```

---

## Arquitetura do Compilador

```
Arquivo .dsl
     │
     ▼
┌─────────────┐
│  Léxico     │  ply.lex — tokenização, descarte de comentários,
│  (t_*)      │  cálculo de linha e coluna reais
└──────┬──────┘
       │ tokens
       ▼
┌─────────────┐
│  Sintático  │  ply.yacc LALR(1) — validação gramatical,
│  (p_*)      │  construção da AST como dicionário Python
└──────┬──────┘
       │ AST: {"board": str, "pins": [...]}
       ▼
┌─────────────┐
│  Semântico  │  sa_insert_symbol, sa_lookup_symbol,
│  (sa_*)     │  sa_verificar_restricoes_placa, SemanticError
└──────┬──────┘
       │ AST validada
       ▼
┌─────────────┐
│  Bytecode   │  gerar_bytecode — lista linear de instruções
│             │  ("BOARD", nome) | ("PINMODE", num, modo, nome)
└──────┬──────┘
       │ bytecode
       ▼
┌─────────────┐
│  VM         │  vm_execute_bytecode — PC explícito,
│             │  rastreio instrução a instrução, estado final
└─────────────┘
```

---

## Verificações Semânticas

As restrições de cada placa são definidas em uma **tabela de dados** (`RESTRICOES_PLACA`), facilitando a adição de novas placas:

| Placa | Intervalo válido | Pinos reservados | Somente INPUT |
|---|---|---|---|
| ESP32 | 0 – 39 | 6 – 11 (flash interna) | 34 – 39 |
| ARDUINO_UNO | 0 – 13 | — | — |

**Erros detectados:**

| Verificação | Mensagem de exemplo |
|---|---|
| Nome de pino duplicado | `Erro semântico (linha 3): pino 'LED' já declarado na linha 2.` |
| Número de pino duplicado | `Erro semântico (linha 3): número de pino 2 já usado por 'LED' (linha 2).` |
| Pino fora do intervalo | `Erro semântico (linha 2): pino 99 fora do intervalo válido para ESP32 (0–39).` |
| Pino reservado (flash) | `Erro semântico (linha 2): pino 8 é reservado em ESP32 (flash interna).` |
| Pino somente INPUT | `Erro semântico (linha 2): pino 36 no ESP32 só aceita modo INPUT.` |

---

## Saída do Compilador

Executando `python main.py entrada.dsl`:

```
=== AST ===
Board : ESP32
Pinos :
  LED             pino=  2  modo=OUTPUT  (linha 2)
  BUTTON          pino=  4  modo=INPUT_PULLUP  (linha 3)
  SENSOR          pino= 34  modo=INPUT  (linha 4)

=== TABELA DE SÍMBOLOS ===
  Nome             Pino  Modo            Linha
  --------------------------------------------
  LED                 2  OUTPUT              2
  BUTTON              4  INPUT_PULLUP        3
  SENSOR             34  INPUT               4

=== LOG DE VERIFICAÇÕES ===
  [OK] 'LED': pino=2, modo=OUTPUT (linha 2)
  [OK] 'BUTTON': pino=4, modo=INPUT_PULLUP (linha 3)
  [OK] 'SENSOR': pino=34, modo=INPUT (linha 4)

=== BYTECODE GERADO ===
  [ 0] ('BOARD', 'ESP32')
  [ 1] ('PINMODE', 2, 'OUTPUT', 'LED')
  [ 2] ('PINMODE', 4, 'INPUT_PULLUP', 'BUTTON')
  [ 3] ('PINMODE', 34, 'INPUT', 'SENSOR')

=== VM EXECUTION TRACE ===
   PC  Instrução                       Efeito
  ------------------------------------------------------------
    0  BOARD ESP32                     placa inicializada: ESP32
    1  PINMODE 2 OUTPUT                LED (pino 2) configurado como OUTPUT
    2  PINMODE 4 INPUT_PULLUP          BUTTON (pino 4) configurado como INPUT_PULLUP
    3  PINMODE 34 INPUT                SENSOR (pino 34) configurado como INPUT

=== ESTADO FINAL DOS PINOS ===
   Pino  Nome             Modo
  ------------------------------------
      2  LED              OUTPUT
      4  BUTTON           INPUT_PULLUP
     34  SENSOR           INPUT
```

---

## Casos de Erro

Erros sintáticos e semânticos são reportados com **linha e coluna** precisas:

```
# Falta ';'
Erro sintático: token inesperado '}' (tipo CLOSE_CB) na linha 3, coluna 1

# Fim de arquivo inesperado
Erro sintático: fim de arquivo inesperado.

# Modo inválido
Erro sintático: token inesperado 'ANALOGICO' (tipo ID) na linha 2, coluna 15
```

---

## Estrutura do Projeto

```
EasyPIN/
├── main.py              # Interface de linha de comando (argparse)
├── requirements.txt     # Dependências (ply==3.11)
├── .gitignore
├── README.md
├── easypin/             # Pacote do compilador
│   ├── __init__.py      # Exporta compile_file, compile_source e CompilationResult
│   ├── compiler.py      # Orquestra as etapas e reúne o resultado da compilação
│   ├── lexer.py         # Análise léxica (PLY Lex)
│   ├── parser.py        # Análise sintática (PLY Yacc) e construção da AST
│   ├── semantic.py      # Análise semântica, tabela de símbolos e conflitos de hardware
│   ├── boards.py        # Restrições por placa (ESP32, ARDUINO_UNO) e palavras reservadas do C++
│   ├── bytecode.py      # Geração do bytecode (representação intermediária)
│   ├── vm.py            # Máquina virtual: executa o bytecode com rastreio
│   └── codegen.py       # Geração do sketch Arduino C++ (.ino)
└── examples/            # Programas de exemplo em DSL
    ├── exemplo.dsl           # Exemplo mínimo (ESP32)
    ├── exemplo_completo.dsl  # ESP32 com pin, pwm, i2c e uart
    └── exemplo_uno.dsl       # Arduino Uno
```

