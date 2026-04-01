from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from .ast_nodes import Assign, BinOp, Cast, Identifier, If, Literal, Print, Program, UnaryOp


class SemanticError(Exception):
    pass


NUMERIC_TYPES = {"int", "float"}


@dataclass
class SemanticReport:
    symbols: Dict[str, str]
    conversions: int
    conversion_logs: List[str] = field(default_factory=list)


class SemanticAnalyzer:
    def __init__(self) -> None:
        self.symbols: Dict[str, str] = {}
        self.conversions = 0
        self.logs: List[str] = []

    def analyze(self, program: Program) -> SemanticReport:
        for stmt in program.statements:
            self._visit_stmt(stmt)
        return SemanticReport(dict(self.symbols), self.conversions, list(self.logs))

    def _visit_stmt(self, stmt) -> None:
        if isinstance(stmt, Assign):
            typ, expr = self._visit_expr(stmt.expr)
            stmt.expr = expr
            stmt.inferred_type = typ
            self.symbols[stmt.name] = typ
            return
        if isinstance(stmt, Print):
            typ, expr = self._visit_expr(stmt.expr)
            stmt.expr = expr
            stmt.inferred_type = typ
            return
        if isinstance(stmt, If):
            typ, cond = self._visit_expr(stmt.condition)
            stmt.condition = cond
            if typ not in {"bool", "int", "float"}:
                raise SemanticError("yadi condition must be bool or numeric")
            for child in stmt.then_body:
                self._visit_stmt(child)
            for child in stmt.else_body:
                self._visit_stmt(child)
            return
        raise SemanticError(f"Unsupported statement type: {type(stmt).__name__}")

    def _visit_expr(self, expr) -> Tuple[str, object]:
        if isinstance(expr, Literal):
            expr.inferred_type = expr.literal_type
            return expr.literal_type, expr
        if isinstance(expr, Identifier):
            if expr.name not in self.symbols:
                raise SemanticError(f"Variable '{expr.name}' used before assignment")
            typ = self.symbols[expr.name]
            expr.inferred_type = typ
            return typ, expr
        if isinstance(expr, Cast):
            src_type, inner = self._visit_expr(expr.expr)
            expr.expr = inner
            if src_type == expr.target_type:
                expr.inferred_type = src_type
                return src_type, expr
            expr.inferred_type = expr.target_type
            return expr.target_type, expr
        if isinstance(expr, UnaryOp):
            typ, operand = self._visit_expr(expr.operand)
            if expr.op == "-" and typ in NUMERIC_TYPES:
                expr.operand = operand
                expr.inferred_type = typ
                return typ, expr
            raise SemanticError(f"Unary operator '{expr.op}' not valid for type '{typ}'")
        if isinstance(expr, BinOp):
            left_type, left = self._visit_expr(expr.left)
            right_type, right = self._visit_expr(expr.right)
            op = expr.op

            if op in {"+", "-", "*", "/"}:
                if left_type not in NUMERIC_TYPES or right_type not in NUMERIC_TYPES:
                    if op == "+" and left_type == right_type == "string":
                        expr.left = left
                        expr.right = right
                        expr.inferred_type = "string"
                        return "string", expr
                    raise SemanticError(f"Operator '{op}' requires numeric operands")
                target = "float" if "float" in {left_type, right_type} else "int"
                left = self._promote_if_needed(left, left_type, target, "left")
                right = self._promote_if_needed(right, right_type, target, "right")
                expr.left = left
                expr.right = right
                expr.inferred_type = "float" if op == "/" else target
                if op == "/" and target == "int":
                    # Division of ints is promoted to float for safer semantics.
                    expr.left = self._promote_if_needed(expr.left, "int", "float", "left")
                    expr.right = self._promote_if_needed(expr.right, "int", "float", "right")
                    expr.inferred_type = "float"
                return expr.inferred_type, expr

            if op in {"<", ">", "<=", ">=", "==", "!="}:
                if left_type in NUMERIC_TYPES and right_type in NUMERIC_TYPES:
                    target = "float" if "float" in {left_type, right_type} else "int"
                    expr.left = self._promote_if_needed(left, left_type, target, "left")
                    expr.right = self._promote_if_needed(right, right_type, target, "right")
                elif left_type != right_type:
                    raise SemanticError(
                        f"Cannot compare '{left_type}' with '{right_type}'"
                    )
                else:
                    expr.left = left
                    expr.right = right
                expr.inferred_type = "bool"
                return "bool", expr

            raise SemanticError(f"Unsupported operator '{op}'")
        raise SemanticError(f"Unsupported expression type: {type(expr).__name__}")

    def _promote_if_needed(self, expr, src: str, dst: str, side: str):
        if src == dst:
            return expr
        if src == "int" and dst == "float":
            self.conversions += 1
            self.logs.append(f"Promoting {side} operand INT -> FLOAT")
            cast = Cast("float", expr)
            cast.inferred_type = "float"
            return cast
        raise SemanticError(f"Cannot promote '{src}' to '{dst}'")
