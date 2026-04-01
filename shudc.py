#!/usr/bin/env python3
from __future__ import annotations

import argparse
import copy
import sys

from shudlang.codegen import AssemblyEmitter, Evaluator
from shudlang.c_transpiler import CTranspiler
from shudlang.ir import IRGenerator
from shudlang.lexer import LexError, Lexer
from shudlang.optimizer import Optimizer
from shudlang.parser import ParseError, Parser
from shudlang.semantic import SemanticAnalyzer, SemanticError
from shudlang.tree_printer import render

import os
import subprocess
import tempfile


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="shudc",
        description="ShudLang mini compiler with GCC-style phase flags.",
    )
    phase = parser.add_mutually_exclusive_group()
    phase.add_argument("-lex", action="store_true", help="Show lexical tokens")
    phase.add_argument("-parse", action="store_true", help="Show parse tree")
    phase.add_argument("-ast", action="store_true", help="Alias of -parse")
    phase.add_argument("-sem", action="store_true", help="Show semantic analysis and promotions")
    phase.add_argument("-ir", action="store_true", help="Show three-address code")
    phase.add_argument("-opt", action="store_true", help="Show optimized three-address code")
    phase.add_argument("-code", action="store_true", help="Show final pseudo-assembly and run")
    phase.add_argument("-c", action="store_true", help="Show generated C code")
    parser.add_argument("-exec-c", action="store_true", help="Compile C code with gcc and run")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show full pipeline report")
    parser.add_argument("input", help="Input .shud source file")
    return parser.parse_args()


def format_tokens(tokens) -> str:
    filtered = [str(t) for t in tokens if t.kind not in {"NEWLINE", "EOF"}]
    return ", ".join(filtered)


def compile_source(source: str):
    tokens = Lexer(source).tokenize()
    program = Parser(tokens).parse()

    sem_program = copy.deepcopy(program)
    sem = SemanticAnalyzer()
    sem_report = sem.analyze(sem_program)

    ir_program = IRGenerator().generate(sem_program)

    opt_program = copy.deepcopy(sem_program)
    Optimizer().optimize(opt_program)
    opt_ir_program = IRGenerator().generate(opt_program)

    result = Evaluator().execute(opt_program)
    asm = AssemblyEmitter().emit(opt_ir_program.instructions)

    # Generate C code
    c_code = CTranspiler().transpile(opt_ir_program.instructions)

    return {
        "tokens": tokens,
        "parse_tree": render(program),
        "semantic_tree": render(sem_program),
        "semantic_report": sem_report,
        "ir": ir_program.instructions,
        "opt_ir": opt_ir_program.instructions,
        "assembly": asm,
        "c_code": c_code,
        "result": result,
    }


def print_semantic(report) -> None:
    print("[Semantic]")
    if report.symbols:
        for name, typ in sorted(report.symbols.items()):
            print(f"{name}: {typ}")
    else:
        print("No symbols declared")
    if report.conversion_logs:
        print("Promotions:")
        for line in report.conversion_logs:
            print(f"- {line}")
    else:
        print("Promotions: none")
    print(f"Conversions: {report.conversions}")


def print_lines(header: str, lines) -> None:
    print(header)
    if not lines:
        print("<empty>")
        return
    for line in lines:
        print(line)


def compile_and_run_c(c_code: str) -> tuple[list[str], int]:
    """
    Compile C code with gcc and run it.
    
    Returns:
        Tuple of (output_lines, return_code)
    """
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as f:
            f.write(c_code)
            c_file = f.name
        
        exe_file = c_file.replace('.c', '')
        
        # Compile
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, c_file],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if compile_result.returncode != 0:
            raise RuntimeError(f"Compilation failed:\n{compile_result.stderr}")
        
        # Run
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        output_lines = run_result.stdout.strip().split('\n') if run_result.stdout else []
        
        # Clean up
        os.unlink(c_file)
        os.unlink(exe_file)
        
        return output_lines, run_result.returncode
    except subprocess.TimeoutExpired:
        raise RuntimeError("Execution timeout")
    except FileNotFoundError:
        raise RuntimeError("gcc not found. Install it to use -exec-c flag")
    except Exception as e:
        raise RuntimeError(f"Execution error: {e}")


def print_lines(header: str, lines) -> None:
    print(header)
    if not lines:
        print("<empty>")
        return
    for line in lines:
        print(line)


def main() -> int:
    args = parse_args()
    try:
        with open(args.input, "r", encoding="utf-8") as f:
            source = f.read()
        out = compile_source(source)
    except (OSError, LexError, ParseError, SemanticError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.lex:
        print("[Lexical]")
        print(format_tokens(out["tokens"]))
        return 0
    if args.parse or args.ast:
        print("[Parse Tree]")
        print(out["parse_tree"])
        return 0
    if args.sem:
        print_semantic(out["semantic_report"])
        return 0
    if args.ir:
        print_lines("[Intermediate Code]", out["ir"])
        return 0
    if args.opt:
        print_lines("[Optimized Intermediate Code]", out["opt_ir"])
        return 0
    if args.code:
        print_lines("[Final Code]", out["assembly"])
        print_lines("[Program Output]", out["result"].outputs)
        print(f"[Stats]\nConversions: {out['semantic_report'].conversions}")
        return 0
    if args.c:
        print_lines("[Generated C Code]", out["c_code"].split('\n'))
        return 0
    if args.exec_c:
        try:
            output, return_code = compile_and_run_c(out["c_code"])
            print("[C Compilation & Execution]")
            if output:
                for line in output:
                    if line:
                        print(line)
            print(f"[Stats]\nConversions: {out['semantic_report'].conversions}")
            return 0
        except RuntimeError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1

    if args.verbose:
        print("[Lexical]")
        print(format_tokens(out["tokens"]))
        print()
        print("[Parse Tree]")
        print(out["parse_tree"])
        print()
        print_semantic(out["semantic_report"])
        print()
        print_lines("[Intermediate Code]", out["ir"])
        print()
        print_lines("[Optimized Intermediate Code]", out["opt_ir"])
        print()
        print_lines("[Generated C Code]", out["c_code"].split('\n'))
        print()
        print_lines("[Final Code]", out["assembly"])
        print_lines("[Program Output]", out["result"].outputs)
        print(f"[Stats]\nConversions: {out['semantic_report'].conversions}")
        return 0

    # Default mode behaves like a regular compiler run with final output.
    print_lines("[Program Output]", out["result"].outputs)
    print(f"[Stats]\nConversions: {out['semantic_report'].conversions}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
