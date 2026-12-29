"""SLR(1) shift-reduce (bottom-up) parser for Zara."""

from common.ast_nodes import Program
from common.error_handler import ErrorHandler, ErrorPhase
from common.tokens import Token, TokenType
from parser_bottom_up.grammar import RULES, SemanticActionError
from parser_bottom_up.table import build_table

PRODUCTIONS = [(head, tuple(body.split())) for head, body, _ in RULES]
ACTION, GOTO = build_table(PRODUCTIONS)

LIST_SYMBOLS = ("items", "members", "statements")


class Parser:
    def __init__(self, tokens: list[Token], errors: ErrorHandler) -> None:
        self.tokens = tokens
        self.errors = errors
        self.pos = 0
        self.states = [0]
        self.symbols: list[str] = []
        self.values: list = []

    def push(self, state: int, symbol: str, value) -> None:
        self.states.append(state)
        self.symbols.append(symbol)
        self.values.append(value)

    def pop(self, count: int) -> list:
        if count == 0:
            return []
        values = self.values[-count:]
        del self.states[-count:], self.symbols[-count:], self.values[-count:]
        return values

    def parse_program(self) -> Program:
        while True:
            token = self.tokens[self.pos]
            kind, number = ACTION.get(
                (self.states[-1], token.type.value), ("error", 0))

            if kind == "shift":
                self.push(number, token.type.value, token)
                self.pos += 1
            elif kind == "reduce":
                head, body = PRODUCTIONS[number]
                values = self.pop(len(body))
                try:
                    result = RULES[number][2](*values)
                except SemanticActionError as exc:
                    self.report(str(exc), exc.token)
                    self.recover()
                    continue
                self.push(GOTO[self.states[-1], head], head, result)
            elif kind == "accept":
                return self.values[-1]
            else:
                self.report(self.expectation(), token)
                if token.type == TokenType.EOF:
                    return Program(declarations=[], line=1, column=1)
                self.recover()

    def expectation(self) -> str:
        expected = sorted(t for s, t in ACTION if s == self.states[-1])
        if "INT_LITERAL" in expected and "int" not in expected:
            return "Expected an expression"
        if "}" in expected and self.tokens[self.pos].type == TokenType.EOF:
            return "Expected '}'"
        if ";" in expected:
            return ("Expected an operator, ')' or ';'" if ")" in expected
                    else "Expected ';'")
        if len(expected) <= 3:
            return "Expected " + " or ".join(f"'{t}'" for t in expected)
        return "Unexpected token"

    def report(self, message: str, token: Token) -> None:
        found = token.value or "end of file"
        self.errors.report(
            ErrorPhase.SYNTAX, f"{message}, found '{found}'", token.line, token.column
        )

    def recover(self) -> None:
        """Panic mode: unwind to the enclosing list, then skip the broken input."""
        while self.symbols and self.symbols[-1] not in LIST_SYMBOLS:
            self.pop(1)
        if not self.symbols:
            self.push(GOTO[0, "items"], "items", [])
        self.synchronize(in_block=self.symbols[-1] != "items")

    def synchronize(self, in_block: bool) -> None:
        depth = 0
        while self.tokens[self.pos].type != TokenType.EOF:
            kind = self.tokens[self.pos].type
            if depth == 0 and kind == TokenType.RBRACE:
                if not in_block:
                    self.pos += 1
                return
            self.pos += 1
            if kind == TokenType.LBRACE:
                depth += 1
            elif kind == TokenType.RBRACE:
                depth -= 1
                if depth == 0:
                    return
            elif kind == TokenType.SEMICOLON and depth == 0:
                return


def parse(tokens: list[Token], errors: ErrorHandler) -> Program:
    return Parser(tokens, errors).parse_program()