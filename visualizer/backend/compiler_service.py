from __future__ import annotations

import copy
import os
import sys
from dataclasses import is_dataclass
from typing import Any, Dict, List

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from shudlang.bytecode_emitter import BytecodeEmitter
from shudlang.codegen import AssemblyEmitter, Evaluator
from shudlang.ir import IRGenerator
from shudlang.lexer import Lexer
from shudlang.optimizer import Optimizer
from shudlang.parser import Parser
from shudlang.semantic import SemanticAnalyzer
from shudlang.tree_printer import render
from shudlang.vm import VM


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

    # Generate bytecode
    bytecode_emitter = BytecodeEmitter()
    bytecode = bytecode_emitter.emit(opt_ir.instructions)

    # Execute via VM
    vm = VM()
    vm_output = vm.execute(bytecode)

    run_result = Evaluator().execute(opt_program)
    asm = AssemblyEmitter().emit(opt_ir.instructions)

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
        "bytecode": str(bytecode),
        "bytecodeInstructions": [str(instr) for instr in bytecode.instructions],
        "finalCode": asm,
        "output": vm_output,
        "directOutput": run_result.outputs,
        "stats": {
            "conversions": sem_report.conversions,
        },
    }
