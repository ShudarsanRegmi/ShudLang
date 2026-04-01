from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from .ast_nodes import Assign, BinOp, Cast, Identifier, If, Literal, Print, Program, UnaryOp


@dataclass
class IRProgram:
    instructions: List[str] = field(default_factory=list)


class IRGenerator:
    def __init__(self) -> None:
        self.tmp_idx = 1
        self.label_idx = 1
        self.instructions: List[str] = []

    def generate(self, program: Program) -> IRProgram:
        self.instructions = []
        for stmt in program.statements:
            self._stmt(stmt)
        return IRProgram(list(self.instructions))

    def _stmt(self, stmt) -> None:
        if isinstance(stmt, Assign):
            value = self._expr(stmt.expr)
            self.instructions.append(f"{stmt.name} = {value}")
            return
        if isinstance(stmt, Print):
            value = self._expr(stmt.expr)
            self.instructions.append(f"print {value}")
            return
        if isinstance(stmt, If):
            cond = self._expr(stmt.condition)
            else_label = self._new_label("L_else")
            end_label = self._new_label("L_end")
            self.instructions.append(f"if_false {cond} goto {else_label}")
            for child in stmt.then_body:
                self._stmt(child)
            self.instructions.append(f"goto {end_label}")
            self.instructions.append(f"{else_label}:")
            for child in stmt.else_body:
                self._stmt(child)
            self.instructions.append(f"{end_label}:")
            return

    def _expr(self, expr) -> str:
        if isinstance(expr, Literal):
            if expr.literal_type == "string":
                return f'"{expr.value}"'
            return str(expr.value)
        if isinstance(expr, Identifier):
            return expr.name
        if isinstance(expr, Cast):
            inner = self._expr(expr.expr)
            name = self._new_tmp()
            self.instructions.append(f"{name} = ({expr.target_type}) {inner}")
            return name
        if isinstance(expr, UnaryOp):
            operand = self._expr(expr.operand)
            name = self._new_tmp()
            self.instructions.append(f"{name} = {expr.op}{operand}")
            return name
        if isinstance(expr, BinOp):
            left = self._expr(expr.left)
            right = self._expr(expr.right)
            name = self._new_tmp()
            self.instructions.append(f"{name} = {left} {expr.op} {right}")
            return name
        raise ValueError(f"Unsupported expression for IR: {type(expr).__name__}")

    def _new_tmp(self) -> str:
        name = f"t{self.tmp_idx}"
        self.tmp_idx += 1
        return name

    def _new_label(self, prefix: str) -> str:
        name = f"{prefix}_{self.label_idx}"
        self.label_idx += 1
        return name
