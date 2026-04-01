from __future__ import annotations

from .ast_nodes import Assign, BinOp, Cast, Identifier, If, Literal, Print, Program, UnaryOp


def render(node, indent: int = 0) -> str:
    pad = "  " * indent
    if isinstance(node, Program):
        lines = [f"{pad}Program"]
        for stmt in node.statements:
            lines.append(render(stmt, indent + 1))
        return "\n".join(lines)
    if isinstance(node, Assign):
        return f"{pad}Assign({node.name})\n{render(node.expr, indent + 1)}"
    if isinstance(node, Print):
        return f"{pad}Print\n{render(node.expr, indent + 1)}"
    if isinstance(node, If):
        lines = [f"{pad}If", f"{pad}  Condition:", render(node.condition, indent + 2), f"{pad}  Then:"]
        for stmt in node.then_body:
            lines.append(render(stmt, indent + 2))
        if node.else_body:
            lines.append(f"{pad}  Else:")
            for stmt in node.else_body:
                lines.append(render(stmt, indent + 2))
        return "\n".join(lines)
    if isinstance(node, BinOp):
        return f"{pad}BinOp({node.op})\n{render(node.left, indent + 1)}\n{render(node.right, indent + 1)}"
    if isinstance(node, UnaryOp):
        return f"{pad}UnaryOp({node.op})\n{render(node.operand, indent + 1)}"
    if isinstance(node, Cast):
        return f"{pad}Cast({node.target_type})\n{render(node.expr, indent + 1)}"
    if isinstance(node, Identifier):
        return f"{pad}Identifier({node.name})"
    if isinstance(node, Literal):
        return f"{pad}Literal({node.literal_type}:{node.value})"
    return f"{pad}{type(node).__name__}"
