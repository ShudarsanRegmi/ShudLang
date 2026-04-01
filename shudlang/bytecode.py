from enum import Enum, auto
from dataclasses import dataclass
from typing import List, Any, Dict


class OpCode(Enum):
    """Stack-based VM instruction set"""
    LOAD_CONST = auto()      # Push constant: LOAD_CONST(value)
    LOAD_VAR = auto()        # Push variable: LOAD_VAR(name)
    STORE_VAR = auto()       # Pop to variable: STORE_VAR(name)
    CAST = auto()            # Cast top of stack: CAST(target_type)
    BINARY_OP = auto()       # Pop 2, push result: BINARY_OP(op)
    UNARY_OP = auto()        # Pop 1, push result: UNARY_OP(op)
    PRINT = auto()           # Pop and print
    JUMP = auto()            # Unconditional jump: JUMP(addr)
    JUMP_IF_FALSE = auto()   # Jump if false: JUMP_IF_FALSE(addr)
    RETURN = auto()          # Exit program


@dataclass
class Instruction:
    """Single bytecode instruction"""
    op: OpCode
    arg: Any = None

    def __repr__(self) -> str:
        if self.arg is not None:
            return f"{self.op.name} {self.arg}"
        return self.op.name


class Bytecode:
    """Compiled bytecode program"""
    def __init__(self) -> None:
        self.instructions: List[Instruction] = []
        self.label_map: Dict[str, int] = {}

    def emit(self, op: OpCode, arg: Any = None) -> int:
        """Emit instruction, return its address"""
        addr = len(self.instructions)
        self.instructions.append(Instruction(op, arg))
        return addr

    def emit_label(self, label: str) -> None:
        """Mark label position"""
        self.label_map[label] = len(self.instructions)

    def patch_jump(self, addr: int, target_addr: int) -> None:
        """Fix jump instruction target"""
        self.instructions[addr].arg = target_addr

    def resolve_labels(self) -> None:
        """Convert label references to addresses (already done via patch_jump)"""
        pass

    def __repr__(self) -> str:
        lines = []
        for i, instr in enumerate(self.instructions):
            lines.append(f"{i:3d}  {instr}")
        return "\n".join(lines)
