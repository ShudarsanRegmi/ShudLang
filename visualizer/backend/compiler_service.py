from __future__ import annotations

import copy
import os
import subprocess
import sys
import tempfile
from dataclasses import is_dataclass
from typing import Any, Dict, List

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from shudlang.codegen import AssemblyEmitter, Evaluator
from shudlang.c_transpiler import CTranspiler
from shudlang.ir import IRGenerator
from shudlang.lexer import Lexer
from shudlang.optimizer import Optimizer
from shudlang.parser import Parser
from shudlang.semantic import SemanticAnalyzer
from shudlang.tree_printer import render


def _token_to_dict(token) -> Dict[str, Any]:
    return {
        "kind": token.kind,
        "value": token.value,
        "line": token.line,
        "col": token.col,
    }


def _to_serializable(node: Any) -> Any:
    if is_dataclass(node):
        payload: Dict[str, Any] = {"nodeType": type(node).__name__}
        for key in node.__dataclass_fields__.keys():
            payload[key] = _to_serializable(getattr(node, key))
        inferred = getattr(node, "inferred_type", None)
        if inferred is not None:
            payload["inferred_type"] = inferred
        return payload
    if isinstance(node, list):
        return [_to_serializable(item) for item in node]
    if isinstance(node, dict):
        return {k: _to_serializable(v) for k, v in node.items()}
    return node


def _generate_gcc_assembly(c_code: str) -> List[str]:
    """Generate x86-64 assembly from C code using gcc -S."""
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as f:
            f.write(c_code)
            c_file = f.name
        
        asm_file = c_file.replace('.c', '.s')
        
        # Generate assembly
        result = subprocess.run(
            ['gcc', '-S', '-o', asm_file, c_file],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode != 0:
            return [f"# Assembly generation failed: {result.stderr}"]
        
        # Read assembly
        with open(asm_file, 'r') as f:
            asm_lines = f.read().split('\n')
        
        # Clean up
        os.unlink(c_file)
        os.unlink(asm_file)
        
        return asm_lines
    except subprocess.TimeoutExpired:
        return ["# Assembly generation timeout"]
    except FileNotFoundError:
        return ["# gcc not found (install gcc to enable x86-64 assembly view)"]
    except Exception as e:
        return [f"# Assembly generation error: {e}"]


def _generate_preprocessed_c(c_code: str) -> List[str]:
    """Generate preprocessed C code using gcc -E."""
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as f:
            f.write(c_code)
            c_file = f.name
        
        # Preprocess
        result = subprocess.run(
            ['gcc', '-E', c_file],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        os.unlink(c_file)
        
        if result.returncode != 0:
            return [f"# Preprocessing failed: {result.stderr}"]
        
        return result.stdout.split('\n')
    except subprocess.TimeoutExpired:
        return ["# Preprocessing timeout"]
    except FileNotFoundError:
        return ["# gcc not found"]
    except Exception as e:
        return [f"# Preprocessing error: {e}"]


def _generate_optimized_assembly(c_code: str, opt_level: str = "-O2") -> List[str]:
    """Generate optimized x86-64 assembly."""
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as f:
            f.write(c_code)
            c_file = f.name
        
        asm_file = c_file.replace('.c', '.s')
        
        # Generate optimized assembly
        result = subprocess.run(
            ['gcc', opt_level, '-S', '-o', asm_file, c_file],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode != 0:
            return [f"# Assembly generation failed: {result.stderr}"]
        
        # Read assembly
        with open(asm_file, 'r') as f:
            asm_lines = f.read().split('\n')
        
        # Clean up
        os.unlink(c_file)
        os.unlink(asm_file)
        
        return asm_lines
    except Exception as e:
        return [f"# Error: {e}"]


def _generate_object_hexdump(c_code: str) -> List[str]:
    """Generate object code and show hexdump."""
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as f:
            f.write(c_code)
            c_file = f.name
        
        obj_file = c_file.replace('.c', '.o')
        
        # Compile to object
        result = subprocess.run(
            ['gcc', '-c', '-o', obj_file, c_file],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        os.unlink(c_file)
        
        if result.returncode != 0:
            return [f"# Object generation failed: {result.stderr}"]
        
        # Get hexdump
        hexdump_result = subprocess.run(
            ['hexdump', '-C', obj_file],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        os.unlink(obj_file)
        
        if hexdump_result.returncode != 0:
            return ["# hexdump not available (install bsdmainutils)"]
        
        return hexdump_result.stdout.split('\n')
    except FileNotFoundError as e:
        return [f"# Required tool not found: {e}"]
    except Exception as e:
        return [f"# Error: {e}"]


def _generate_symbol_table(c_code: str) -> List[str]:
    """Generate symbol table from object file."""
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', delete=False) as f:
            f.write(c_code)
            c_file = f.name
        
        obj_file = c_file.replace('.c', '.o')
        
        # Compile to object
        result = subprocess.run(
            ['gcc', '-c', '-o', obj_file, c_file],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        os.unlink(c_file)
        
        if result.returncode != 0:
            return [f"# Object generation failed: {result.stderr}"]
        
        # Get symbol table
        nm_result = subprocess.run(
            ['nm', '-l', obj_file],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        os.unlink(obj_file)
        
        if nm_result.returncode != 0:
            return ["# nm tool not available"]
        
        return nm_result.stdout.split('\n')
    except FileNotFoundError:
        return ["# nm not found"]
    except Exception as e:
        return [f"# Error: {e}"]


def compile_pipeline(source: str) -> Dict[str, Any]:
    tokens = Lexer(source).tokenize()
    parsed = Parser(tokens).parse()

    sem_program = copy.deepcopy(parsed)
    sem = SemanticAnalyzer()
    sem_report = sem.analyze(sem_program)

    ir = IRGenerator().generate(sem_program)

    opt_program = copy.deepcopy(sem_program)
    Optimizer().optimize(opt_program)
    opt_ir = IRGenerator().generate(opt_program)

    run_result = Evaluator().execute(opt_program)
    asm = AssemblyEmitter().emit(opt_ir.instructions)
    
    # Generate C code
    c_code = CTranspiler().transpile(opt_ir.instructions)
    c_lines = c_code.split('\n')
    
    # Generate all C-specific compilation phases
    preprocessed_c = _generate_preprocessed_c(c_code)
    gcc_asm = _generate_gcc_assembly(c_code)
    gcc_asm_o2 = _generate_optimized_assembly(c_code, "-O2")
    gcc_asm_o3 = _generate_optimized_assembly(c_code, "-O3")
    obj_hexdump = _generate_object_hexdump(c_code)
    symbol_table = _generate_symbol_table(c_code)

    return {
        "lexical": [_token_to_dict(token) for token in tokens if token.kind not in {"NEWLINE", "EOF"}],
        "parseTreeText": render(parsed),
        "parseTree": _to_serializable(parsed),
        "semantic": {
            "symbols": sem_report.symbols,
            "conversions": sem_report.conversions,
            "conversionLogs": sem_report.conversion_logs,
            "annotatedTree": _to_serializable(sem_program),
        },
        "ir": ir.instructions,
        "optimizedIr": opt_ir.instructions,
        "c": c_lines,
        "c_preprocessed": preprocessed_c,
        "gcc_asm": gcc_asm,
        "gcc_asm_o2": gcc_asm_o2,
        "gcc_asm_o3": gcc_asm_o3,
        "obj_hexdump": obj_hexdump,
        "symbol_table": symbol_table,
        "finalCode": asm,
        "output": run_result.outputs,
        "stats": {
            "conversions": sem_report.conversions,
        },
    }
