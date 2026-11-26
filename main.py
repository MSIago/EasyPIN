"""Interface de linha de comando do compilador easypin."""

import argparse
import json
import sys
from pathlib import Path
from easypin.compiler import compile_file
from easypin.vm import execute_bytecode


def build_cli():
    cli = argparse.ArgumentParser(description="Compila easypin para Arduino C++ (.ino).")
    cli.add_argument("source", type=Path, help="arquivo .dsl de entrada")
    cli.add_argument("-o", "--output", type=Path, help="arquivo .ino de saida")
    cli.add_argument("--show-ast", action="store_true", help="exibe a AST")
    cli.add_argument("--show-bytecode", action="store_true", help="exibe o bytecode")
    cli.add_argument("--trace-vm", action="store_true", help="executa a VM")
    return cli


def main(argv=None):
    args = build_cli().parse_args(argv)
    if not args.source.is_file():
        print(f"Erro: arquivo nao encontrado: {args.source}", file=sys.stderr)
        return 2
    output = args.output or args.source.with_suffix(".ino")
    if output.suffix.lower() != ".ino":
        output = output.with_suffix(".ino")
    try:
        result = compile_file(args.source, output)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Erro de arquivo: {exc}", file=sys.stderr)
        return 2
    if not result.success:
        print("=== COMPILACAO FALHOU ===", file=sys.stderr)
        for error in result.errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("=== COMPILACAO CONCLUIDA SEM ERROS ===")
    print(f"Placa: {result.ast['name']}")
    print(f"Recursos: {len(result.ast['declarations'])}")
    if args.show_ast:
        print("\n=== AST ===")
        print(json.dumps(result.ast, indent=2, ensure_ascii=False))
    print("\n=== TABELA DE SIMBOLOS ===")
    for name, data in result.symbol_table.items():
        print(f"- {name}: {data['type']} (linha {data['line']})")
    print("\n=== LOG SEMANTICO ===")
    for entry in result.semantic_log:
        print(entry)
    if args.show_bytecode:
        print("\n=== BYTECODE ===")
        for index, instruction in enumerate(result.bytecode):
            print(f"[{index:>2}] {instruction}")
    if args.trace_vm:
        execute_bytecode(result.bytecode)
    print("\n=== CODIGO ARDUINO GERADO ===")
    print(result.arduino_code)
    print(f"Arquivo salvo em: {output}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
