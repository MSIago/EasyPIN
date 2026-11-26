"""Orquestracao das etapas do compilador easypin."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from .parser import parse_source
from .semantic import analyze_semantics
from .bytecode import generate_bytecode
from .codegen import generate_arduino_code

@dataclass
class CompilationResult:
    ast: dict[str, Any] | None = None
    symbol_table: dict[str, dict[str, Any]] = field(default_factory=dict)
    semantic_log: list[str] = field(default_factory=list)
    bytecode: list[tuple[Any, ...]] = field(default_factory=list)
    arduino_code: str | None = None
    errors: list[str] = field(default_factory=list)

    @property
    def success(self):
        return not self.errors and self.arduino_code is not None


def compile_source(source: str, source_name: str = "") -> CompilationResult:
    ast, errors = parse_source(source)
    if errors or ast is None:
        return CompilationResult(errors=errors)
    table, log, errors = analyze_semantics(ast)
    if errors:
        return CompilationResult(ast=ast, symbol_table=table, semantic_log=log, errors=errors)
    bytecode = generate_bytecode(ast, table)
    code = generate_arduino_code(ast, table, source_name)
    return CompilationResult(ast, table, log, bytecode, code, [])


def compile_file(source_path: Path, output_path: Path | None = None) -> CompilationResult:
    source = source_path.read_text(encoding="utf-8")
    result = compile_source(source, source_path.name)
    if result.success:
        output = output_path or source_path.with_suffix(".ino")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(result.arduino_code, encoding="utf-8", newline="\n")
    return result
