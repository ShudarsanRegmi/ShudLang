from __future__ import annotations

from .ast_nodes import Assign, BinOp, Cast, Identifier, If, Literal, Print, Program, UnaryOp


class Optimizer:
    def optimize(self, program: Program) -> Program:
        program.statements = [self._stmt(stmt) for stmt in program.statements]
        return program

    def _stmt(self, stmt):
        if isinstance(stmt, Assign):
            stmt.expr = self._expr(stmt.expr)
            return stmt
        if isinstance(stmt, Print):
            stmt.expr = self._expr(stmt.expr)
            return stmt
        if isinstance(stmt, If):
            stmt.condition = self._expr(stmt.condition)
            stmt.then_body = [self._stmt(s) for s in stmt.then_body]
            stmt.else_body = [self._stmt(s) for s in stmt.else_body]
            return stmt
        return stmt

    def _expr(self, expr):
        if isinstance(expr, BinOp):
            left = self._expr(expr.left)
            right = self._expr(expr.right)
            expr.left = left
            expr.right = right
            if isinstance(left, Literal) and isinstance(right, Literal):
                val = self._fold(expr.op, left.value, right.value)
                if val is not None:
                    literal_type = "bool" if isinstance(val, bool) else ("float" if isinstance(val, float) else ("string" if isinstance(val, str) else "int"))
                    return Literal(val, literal_type)
            return expr
        if isinstance(expr, UnaryOp):
            expr.operand = self._expr(expr.operand)
            if isinstance(expr.operand, Literal) and expr.op == "-":
                return Literal(-expr.operand.value, expr.operand.literal_type)
            return expr
        if isinstance(expr, Cast):
            expr.expr = self._expr(expr.expr)
            if isinstance(expr.expr, Literal):
                if expr.target_type == "float":
                    return Literal(float(expr.expr.value), "float")
                if expr.target_type == "int":
                    return Literal(int(expr.expr.value), "int")
            return expr
        if isinstance(expr, (Literal, Identifier)):
            return expr
        return expr

    def _fold(self, op: str, left, right):
        try:
            if op == "+":
                return left + right
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if op == "/":
                return left / right
            if op == "<":
                return left < right
            if op == ">":
                return left > right
            if op == "<=":
                return left <= right
            if op == ">=":
                return left >= right
            if op == "==":
                return left == right
            if op == "!=":
                return left != right
        except Exception:
            return None
        return None
