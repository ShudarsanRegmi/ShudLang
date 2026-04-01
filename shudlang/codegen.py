from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from .ast_nodes import Assign, BinOp, Cast, Identifier, If, Literal, Print, Program, UnaryOp


@dataclass
class ExecutionResult:
    outputs: List[str] = field(default_factory=list)
    symbols: Dict[str, object] = field(default_factory=dict)


class Evaluator:
    def execute(self, program: Program) -> ExecutionResult:
        env: Dict[str, object] = {}
        out: List[str] = []
        for stmt in program.statements:
            self._stmt(stmt, env, out)
        return ExecutionResult(out, env)

    def _stmt(self, stmt, env: Dict[str, object], out: List[str]) -> None:
        if isinstance(stmt, Assign):
            env[stmt.name] = self._expr(stmt.expr, env)
            return
        if isinstance(stmt, Print):
            out.append(str(self._expr(stmt.expr, env)))
            return
        if isinstance(stmt, If):
            cond = self._expr(stmt.condition, env)
            branch = stmt.then_body if bool(cond) else stmt.else_body
            for child in branch:
                self._stmt(child, env, out)
            return

    def _expr(self, expr, env: Dict[str, object]):
        if isinstance(expr, Literal):
            return expr.value
        if isinstance(expr, Identifier):
            return env[expr.name]
        if isinstance(expr, Cast):
            val = self._expr(expr.expr, env)
            if expr.target_type == "float":
                return float(val)
            if expr.target_type == "int":
                return int(val)
            return val
        if isinstance(expr, UnaryOp):
            val = self._expr(expr.operand, env)
            if expr.op == "-":
                return -val
            raise ValueError(f"Unsupported unary operator: {expr.op}")
        if isinstance(expr, BinOp):
            left = self._expr(expr.left, env)
            right = self._expr(expr.right, env)
            if expr.op == "+":
                return left + right
            if expr.op == "-":
                return left - right
            if expr.op == "*":
                return left * right
            if expr.op == "/":
                return left / right
            if expr.op == "<":
                return left < right
            if expr.op == ">":
                return left > right
            if expr.op == "<=":
                return left <= right
            if expr.op == ">=":
                return left >= right
            if expr.op == "==":
                return left == right
            if expr.op == "!=":
                return left != right
            raise ValueError(f"Unsupported operator: {expr.op}")
        raise ValueError(f"Unsupported expression: {type(expr).__name__}")


class AssemblyEmitter:
    def emit(self, tac: List[str]) -> List[str]:
        output: List[str] = []
        for inst in tac:
            output.extend(self._line(inst))
        return output

    def _line(self, inst: str) -> List[str]:
        if inst.endswith(":"):
            return [inst]
        if inst.startswith("print "):
            return [f"LOAD {inst[6:]}", "CALL PRINT"]
        if inst.startswith("if_false "):
            body = inst[len("if_false ") :]
            cond, target = body.split(" goto ")
            return [f"LOAD {cond}", f"JZ {target}"]
        if inst.startswith("goto "):
            return [f"JMP {inst[5:]}"]
        if " = " in inst:
            left, right = inst.split(" = ", 1)
            return [f"EVAL {right}", f"STORE {left}"]
        return [f"; {inst}"]
