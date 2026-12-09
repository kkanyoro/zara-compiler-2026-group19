from dataclasses import dataclass
from enum import Enum

class ErrorPhase(Enum):
    LEXICAL = "Lexical Error"
    SYNTAX = "Syntax Error"
    SEMANTIC = "Semantic Error"
    CODEGEN = "Code Generation Error"

@dataclass
class CompilerError:
    phase: ErrorPhase
    message: str
    line: int
    column: int = 0

    def __str__(self) -> str:
        loc = f"line {self.line}, col {self.column}" if self.column else f"line {self.line}"
        return f"[{self.phase.value}] ({loc}): {self.message}"

class ErrorHandler:
    def __init__(self) -> None:
        self.errors: list[CompilerError] = []

    def report(self, phase: ErrorPhase, message: str, line: int, column: int = 0) -> None:
        self.errors.append(CompilerError(phase=phase, message=message, line=line, column=column))

    def has_errors(self) -> bool:
        return len(self.errors) > 0

    def get_by_phase(self, phase: ErrorPhase) -> list[CompilerError]:
        return [err for err in self.errors if err.phase == phase]

    def format_all(self) -> str:
        return "\n".join(str(err) for err in self.errors)

    def clear(self) -> None:
        self.errors.clear()