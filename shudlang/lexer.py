from __future__ import annotations

from typing import List

from .tokens import Token

KEYWORDS = {
    "sthapayati": "KW_ASSIGN",
    "prakashaya": "KW_PRINT",
    "yadi": "KW_IF",
    "anyatha": "KW_ELSE",
}

SINGLE_CHAR = {
    "+": "PLUS",
    "-": "MINUS",
    "*": "STAR",
    "/": "SLASH",
    "(": "LPAREN",
    ")": "RPAREN",
    "{": "LBRACE",
    "}": "RBRACE",
    "=": "ASSIGN",
    "<": "LT",
    ">": "GT",
    ";": "SEMI",
}

DOUBLE_CHAR = {
    "==": "EQ",
    "!=": "NE",
    "<=": "LE",
    ">=": "GE",
}


class LexError(Exception):
    pass


class Lexer:
    def __init__(self, source: str) -> None:
        self.source = source
        self.length = len(source)
        self.idx = 0
        self.line = 1
        self.col = 1

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []
        while not self._at_end():
            ch = self._peek()
            if ch in " \t\r":
                self._advance()
                continue
            if ch == "\n":
                tokens.append(Token("NEWLINE", "", self.line, self.col))
                self._advance(newline=True)
                continue
            if ch == "#":
                self._skip_comment()
                continue
            if ch.isalpha() or ch == "_":
                tokens.append(self._read_identifier())
                continue
            if ch.isdigit():
                tokens.append(self._read_number())
                continue
            if ch == '"':
                tokens.append(self._read_string())
                continue
            pair = self.source[self.idx : self.idx + 2]
            if pair in DOUBLE_CHAR:
                token = Token(DOUBLE_CHAR[pair], pair, self.line, self.col)
                self._advance()
                self._advance()
                tokens.append(token)
                continue
            if ch in SINGLE_CHAR:
                token = Token(SINGLE_CHAR[ch], ch, self.line, self.col)
                self._advance()
                tokens.append(token)
                continue
            raise LexError(f"Invalid token '{ch}' at line {self.line}, col {self.col}")
        tokens.append(Token("EOF", "", self.line, self.col))
        return tokens

    def _read_identifier(self) -> Token:
        start_line, start_col = self.line, self.col
        start = self.idx
        while not self._at_end() and (self._peek().isalnum() or self._peek() == "_"):
            self._advance()
        text = self.source[start : self.idx]
        kind = KEYWORDS.get(text, "IDENT")
        return Token(kind, text, start_line, start_col)

    def _read_number(self) -> Token:
        start_line, start_col = self.line, self.col
        start = self.idx
        seen_dot = False
        while not self._at_end() and (self._peek().isdigit() or self._peek() == "."):
            if self._peek() == ".":
                if seen_dot:
                    break
                seen_dot = True
            self._advance()
        text = self.source[start : self.idx]
        kind = "FLOAT" if "." in text else "INT"
        return Token(kind, text, start_line, start_col)

    def _read_string(self) -> Token:
        start_line, start_col = self.line, self.col
        self._advance()
        chars: List[str] = []
        while not self._at_end() and self._peek() != '"':
            if self._peek() == "\n":
                raise LexError(f"Unterminated string at line {start_line}, col {start_col}")
            chars.append(self._peek())
            self._advance()
        if self._at_end():
            raise LexError(f"Unterminated string at line {start_line}, col {start_col}")
        self._advance()
        return Token("STRING", "".join(chars), start_line, start_col)

    def _skip_comment(self) -> None:
        while not self._at_end() and self._peek() != "\n":
            self._advance()

    def _peek(self) -> str:
        return self.source[self.idx]

    def _at_end(self) -> bool:
        return self.idx >= self.length

    def _advance(self, newline: bool = False) -> None:
        self.idx += 1
        if newline:
            self.line += 1
            self.col = 1
        else:
            self.col += 1
