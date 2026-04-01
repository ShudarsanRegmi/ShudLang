from __future__ import annotations

from typing import Dict, List, Tuple

from .bytecode import Bytecode, OpCode


class BytecodeEmitter:
    """Converts TAC (three-address code) to bytecode"""

    def __init__(self) -> None:
        self.bytecode = Bytecode()
        self.pending_jumps: Dict[int, str] = {}  # addr -> label for forward refs

    def emit(self, tac: List[str]) -> Bytecode:
        """Convert TAC instructions to bytecode"""
        self.bytecode = Bytecode()
        self.pending_jumps = {}

        # First pass: emit all code and mark labels
        for line in tac:
            self._emit_instruction(line)

        # Second pass: resolve forward jumps
        self._resolve_jumps()

        self.bytecode.emit(OpCode.RETURN)
        return self.bytecode

    def _emit_instruction(self, line: str) -> None:
        line = line.strip()
        if not line or line.startswith(";"):
            return

        # Handle labels
        if line.endswith(":"):
            label = line[:-1]
            self.bytecode.emit_label(label)
            return

        # Handle control flow
        if line.startswith("if_false "):
            body = line[len("if_false ") :]
            cond, target = body.split(" goto ")
            self._push_temp_or_var(cond)
            addr = self.bytecode.emit(OpCode.JUMP_IF_FALSE, None)
            self.pending_jumps[addr] = target
            return

        if line.startswith("goto "):
            label = line[5:]
            addr = self.bytecode.emit(OpCode.JUMP, None)
            self.pending_jumps[addr] = label
            return

        # Handle print
        if line.startswith("print "):
            expr = line[6:]
            self._push_temp_or_var(expr)
            self.bytecode.emit(OpCode.PRINT)
            return

        # Handle assignment
        if " = " in line:
            target, expr = line.split(" = ", 1)
            self._emit_expr_to_stack(expr)
            self.bytecode.emit(OpCode.STORE_VAR, target)
            return

    def _resolve_jumps(self) -> None:
        """Resolve all label references to instruction addresses"""
        for addr, label in self.pending_jumps.items():
            if label in self.bytecode.label_map:
                self.bytecode.patch_jump(addr, self.bytecode.label_map[label])

    def _push_temp_or_var(self, name: str) -> None:
        """Push a variable or temporary value onto stack"""
        if self._is_literal(name):
            self.bytecode.emit(OpCode.LOAD_CONST, self._parse_literal(name))
        else:
            self.bytecode.emit(OpCode.LOAD_VAR, name)

    def _emit_expr_to_stack(self, expr: str) -> None:
        """Emit bytecode for an expression"""
        expr = expr.strip()

        # Handle cast
        if expr.startswith("(") and ") " in expr:
            close_paren = expr.index(")")
            cast_type = expr[1:close_paren]
            inner = expr[close_paren + 2 :]
            self._emit_expr_to_stack(inner)
            self.bytecode.emit(OpCode.CAST, cast_type)
            return

        # Handle unary
        if expr.startswith("-"):
            operand = expr[1:].strip()
            self._push_temp_or_var(operand)
            self.bytecode.emit(OpCode.UNARY_OP, "-")
            return

        # Handle binary
        for op in ["+", "-", "*", "/", "<", ">", "<=", ">=", "==", "!="]:
            if f" {op} " in expr:
                left, right = expr.split(f" {op} ", 1)
                self._push_temp_or_var(left.strip())
                self._push_temp_or_var(right.strip())
                self.bytecode.emit(OpCode.BINARY_OP, op)
                return

        # Simple ref
        self._push_temp_or_var(expr)

    def _is_literal(self, s: str) -> bool:
        """Check if string is a literal value"""
        s = s.strip()
        if s.startswith('"') and s.endswith('"'):
            return True
        try:
            float(s)
            return True
        except ValueError:
            return False

    def _parse_literal(self, s: str) -> object:
        """Parse literal value"""
        s = s.strip()
        if s.startswith('"') and s.endswith('"'):
            return s[1:-1]
        try:
            if "." in s:
                return float(s)
            return int(s)
        except ValueError:
            return s
