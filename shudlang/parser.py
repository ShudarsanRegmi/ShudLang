from __future__ import annotations

from typing import List

from .ast_nodes import Assign, BinOp, Identifier, If, Literal, Print, Program, UnaryOp
from .tokens import Token


class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens: List[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def parse(self) -> Program:
        statements: List = []
        self._consume_separators()
        while not self._check("EOF"):
            statements.append(self._statement())
            self._consume_separators()
        return Program(statements)

    def _statement(self):
        if self._match("KW_ASSIGN"):
            name = self._consume("IDENT", "Expected identifier after sthapayati").value
            self._consume("ASSIGN", "Expected '=' in assignment")
            expr = self._expression()
            return Assign(name, expr)
        if self._match("KW_PRINT"):
            return Print(self._expression())
        if self._match("KW_IF"):
            self._consume("LPAREN", "Expected '(' after yadi")
            cond = self._expression()
            self._consume("RPAREN", "Expected ')' after condition")
            then_body = self._block()
            else_body: List = []
            if self._match("KW_ELSE"):
                else_body = self._block()
            return If(cond, then_body, else_body)
        token = self._peek()
        raise ParseError(f"Unexpected token {token.kind} at line {token.line}, col {token.col}")

    def _block(self) -> List:
        self._consume("LBRACE", "Expected '{' to start block")
        body: List = []
        self._consume_separators()
        while not self._check("RBRACE") and not self._check("EOF"):
            body.append(self._statement())
            self._consume_separators()
        self._consume("RBRACE", "Expected '}' to close block")
        return body

    def _expression(self):
        return self._comparison()

    def _comparison(self):
        expr = self._term()
        while self._match("LT", "GT", "LE", "GE", "EQ", "NE"):
            op = self._previous().value
            right = self._term()
            expr = BinOp(op, expr, right)
        return expr

    def _term(self):
        expr = self._factor()
        while self._match("PLUS", "MINUS"):
            op = self._previous().value
            right = self._factor()
            expr = BinOp(op, expr, right)
        return expr

    def _factor(self):
        expr = self._unary()
        while self._match("STAR", "SLASH"):
            op = self._previous().value
            right = self._unary()
            expr = BinOp(op, expr, right)
        return expr

    def _unary(self):
        if self._match("MINUS"):
            return UnaryOp("-", self._unary())
        return self._primary()

    def _primary(self):
        if self._match("INT"):
            return Literal(int(self._previous().value), "int")
        if self._match("FLOAT"):
            return Literal(float(self._previous().value), "float")
        if self._match("STRING"):
            return Literal(self._previous().value, "string")
        if self._match("IDENT"):
            return Identifier(self._previous().value)
        if self._match("LPAREN"):
            expr = self._expression()
            self._consume("RPAREN", "Expected ')' after expression")
            return expr
        token = self._peek()
        raise ParseError(f"Expected expression at line {token.line}, col {token.col}")

    def _consume_separators(self) -> None:
        while self._match("NEWLINE", "SEMI"):
            pass

    def _consume(self, kind: str, message: str) -> Token:
        if self._check(kind):
            return self._advance()
        token = self._peek()
        raise ParseError(f"{message} at line {token.line}, col {token.col}")

    def _match(self, *kinds: str) -> bool:
        for kind in kinds:
            if self._check(kind):
                self._advance()
                return True
        return False

    def _check(self, kind: str) -> bool:
        if self._is_at_end() and kind != "EOF":
            return False
        return self._peek().kind == kind

    def _advance(self) -> Token:
        if not self._is_at_end():
            self.pos += 1
        return self._previous()

    def _is_at_end(self) -> bool:
        return self._peek().kind == "EOF"

    def _peek(self) -> Token:
        return self.tokens[self.pos]

    def _previous(self) -> Token:
        return self.tokens[self.pos - 1]
