from dataclasses import dataclass


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    col: int

    def __str__(self) -> str:
        if self.value == "":
            return f"{self.kind}"
        return f"{self.kind}({self.value})"
