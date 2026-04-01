from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


class Node:
    inferred_type: Optional[str] = None


@dataclass
class Program(Node):
    statements: List[Node]


@dataclass
class Assign(Node):
    name: str
    expr: Node


@dataclass
class Print(Node):
    expr: Node


@dataclass
class If(Node):
    condition: Node
    then_body: List[Node]
    else_body: List[Node] = field(default_factory=list)


@dataclass
class BinOp(Node):
    op: str
    left: Node
    right: Node


@dataclass
class UnaryOp(Node):
    op: str
    operand: Node


@dataclass
class Cast(Node):
    target_type: str
    expr: Node


@dataclass
class Literal(Node):
    value: object
    literal_type: str


@dataclass
class Identifier(Node):
    name: str
