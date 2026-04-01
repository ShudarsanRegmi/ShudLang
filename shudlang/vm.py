from __future__ import annotations

from typing import Any, Dict, List

from .bytecode import Bytecode, OpCode


class VMError(Exception):
    """Runtime error in VM"""
    pass


class VM:
    """Stack-based bytecode virtual machine"""

    def __init__(self) -> None:
        self.stack: List[Any] = []
        self.variables: Dict[str, Any] = {}
        self.ip = 0  # instruction pointer
        self.output: List[str] = []
        self.bytecode: Bytecode | None = None

    def execute(self, bytecode: Bytecode) -> List[str]:
        """Execute bytecode program"""
        self.bytecode = bytecode
        self.stack = []
        self.variables = {}
        self.ip = 0
        self.output = []

        try:
            while self.ip < len(bytecode.instructions):
                instr = bytecode.instructions[self.ip]
                self._exec_instruction(instr)
                # Only increment IP if instruction didn't change it
                if instr.op not in {OpCode.JUMP, OpCode.JUMP_IF_FALSE, OpCode.RETURN}:
                    self.ip += 1
        except Exception as e:
            raise VMError(f"Runtime error at instruction {self.ip}: {e}") from e

        return self.output

    def _exec_instruction(self, instr) -> None:
        """Execute single instruction"""
        op = instr.op
        arg = instr.arg

        if op == OpCode.LOAD_CONST:
            self.stack.append(arg)
        elif op == OpCode.LOAD_VAR:
            if arg not in self.variables:
                raise VMError(f"Undefined variable: {arg}")
            self.stack.append(self.variables[arg])
        elif op == OpCode.STORE_VAR:
            if not self.stack:
                raise VMError("Stack underflow on STORE_VAR")
            val = self.stack.pop()
            self.variables[arg] = val
        elif op == OpCode.CAST:
            if not self.stack:
                raise VMError("Stack underflow on CAST")
            val = self.stack.pop()
            if arg == "float":
                val = float(val)
            elif arg == "int":
                val = int(val)
            self.stack.append(val)
        elif op == OpCode.BINARY_OP:
            if len(self.stack) < 2:
                raise VMError("Stack underflow on BINARY_OP")
            right = self.stack.pop()
            left = self.stack.pop()
            result = self._apply_binary_op(arg, left, right)
            self.stack.append(result)
        elif op == OpCode.UNARY_OP:
            if not self.stack:
                raise VMError("Stack underflow on UNARY_OP")
            val = self.stack.pop()
            if arg == "-":
                val = -val
            self.stack.append(val)
        elif op == OpCode.PRINT:
            if not self.stack:
                raise VMError("Stack underflow on PRINT")
            val = self.stack.pop()
            self.output.append(str(val))
        elif op == OpCode.JUMP:
            if arg is None:
                raise VMError("JUMP has no target")
            self.ip = arg
        elif op == OpCode.JUMP_IF_FALSE:
            if arg is None:
                raise VMError("JUMP_IF_FALSE has no target")
            if not self.stack:
                raise VMError("Stack underflow on JUMP_IF_FALSE")
            cond = self.stack.pop()
            if not bool(cond):
                self.ip = arg
            else:
                self.ip += 1
        elif op == OpCode.RETURN:
            self.ip = len(self.bytecode.instructions)

    def _apply_binary_op(self, op: str, left: Any, right: Any) -> Any:
        """Apply binary operation"""
        if op == "+":
            return left + right
        elif op == "-":
            return left - right
        elif op == "*":
            return left * right
        elif op == "/":
            if isinstance(left, int) and isinstance(right, int):
                return left / right  # Integer division returns float
            return left / right
        elif op == "<":
            return left < right
        elif op == ">":
            return left > right
        elif op == "<=":
            return left <= right
        elif op == ">=":
            return left >= right
        elif op == "==":
            return left == right
        elif op == "!=":
            return left != right
        else:
            raise VMError(f"Unknown binary operator: {op}")
