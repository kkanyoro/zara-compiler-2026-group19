"""Recursive-descent (top-down) parser for Zara. One method per grammar rule."""

from common.ast_nodes import (
    ArrayLiteral, BinaryOp, Expr, ExprStmt, FuncCall, Identifier, IndexAccess,
    Literal, MemberAccess, MethodCall, NewExpr, Program, Stmt, ThisExpr, UnaryOp,
)
from common.error_handler import ErrorHandler, ErrorPhase
from common.tokens import Token, TokenType

LITERAL_TYPES = {
    TokenType.INT_LITERAL: (int, "int"),
    TokenType.FLOAT_LITERAL: (float, "float"),
    TokenType.STRING_LITERAL: (lambda text: text[1:-1], "string"),
}


class ParseError(Exception):
    """Unwinds the parser to the nearest recovery point."""


class Parser:
    def __init__(self, tokens: list[Token], errors: ErrorHandler) -> None:
        self.tokens = tokens
        self.errors = errors
        self.pos = 0

    # ---------- token helpers ----------
    def peek(self, offset: int = 0) -> Token:
        return self.tokens[min(self.pos + offset, len(self.tokens) - 1)]

    def check(self, *types: TokenType) -> bool:
        return self.peek().type in types

    def advance(self) -> Token:
        token = self.peek()
        if token.type != TokenType.EOF:
            self.pos += 1
        return token

    def match(self, *types: TokenType) -> Token | None:
        return self.advance() if self.check(*types) else None

    def expect(self, token_type: TokenType, what: str) -> Token:
        if self.check(token_type):
            return self.advance()
        raise self.error(f"Expected {what}")

    def error(self, message: str) -> ParseError:
        token = self.peek()
        found = token.value or "end of file"
        self.errors.report(
            ErrorPhase.SYNTAX, f"{message}, found '{found}'", token.line, token.column
        )
        return ParseError()

    def synchronize(self) -> None:
        """Panic mode: skip past the next ';'."""
        while not self.check(TokenType.EOF):
            if self.advance().type == TokenType.SEMICOLON:
                return

    # ---------- program ----------
    def parse_program(self) -> Program:
        declarations: list[Stmt] = []
        while not self.check(TokenType.EOF):
            try:
                declarations.append(self.statement())
            except ParseError:
                self.synchronize()
        return Program(declarations=declarations, line=1, column=1)

    # Temporary: expression statements only. Block 3 replaces this.
    def statement(self) -> Stmt:
        expr = self.expression()
        self.expect(TokenType.SEMICOLON, "';'")
        return ExprStmt(expr=expr, line=expr.line, column=expr.column)

    # ---------- expressions, lowest precedence first ----------
    def expression(self) -> Expr:
        return self.binary(self.comparison, TokenType.EQUAL)

    def comparison(self) -> Expr:
        return self.binary(self.additive, TokenType.LESS, TokenType.GREATER)

    def additive(self) -> Expr:
        return self.binary(self.term, TokenType.PLUS, TokenType.MINUS)

    def term(self) -> Expr:
        return self.binary(self.unary, TokenType.MULTIPLY, TokenType.DIVIDE)

    def binary(self, operand, *operators: TokenType) -> Expr:
        """left { operator right }, grouped to the left."""
        left = operand()
        while op := self.match(*operators):
            left = BinaryOp(
                left=left, operator=op.value, right=operand(),
                line=op.line, column=op.column,
            )
        return left

    def unary(self) -> Expr:
        if op := self.match(TokenType.MINUS):
            return UnaryOp(
                operator=op.value, operand=self.unary(),
                line=op.line, column=op.column,
            )
        return self.postfix()

    def postfix(self) -> Expr:
        expr = self.primary()
        while token := self.match(TokenType.LBRACKET, TokenType.DOT):
            where = {"line": token.line, "column": token.column}
            if token.type == TokenType.LBRACKET:
                index = self.expression()
                self.expect(TokenType.RBRACKET, "']'")
                expr = IndexAccess(target=expr, index=index, **where)
                continue
            name = self.expect(TokenType.IDENTIFIER, "a member name").value
            if self.match(TokenType.LPAREN):
                args = self.arguments(TokenType.RPAREN, "')'")
                expr = MethodCall(obj=expr, method=name, args=args, **where)
            else:
                expr = MemberAccess(obj=expr, member=name, **where)
        return expr

    def primary(self) -> Expr:
        token = self.peek()
        where = {"line": token.line, "column": token.column}

        if token.type in LITERAL_TYPES:
            self.advance()
            convert, type_name = LITERAL_TYPES[token.type]
            return Literal(value=convert(token.value), literal_type=type_name, **where)

        if self.match(TokenType.IDENTIFIER):
            if self.match(TokenType.LPAREN):
                args = self.arguments(TokenType.RPAREN, "')'")
                return FuncCall(callee=token.value, args=args, **where)
            return Identifier(name=token.value, **where)

        if self.match(TokenType.THIS):
            return ThisExpr(**where)

        if self.match(TokenType.NEW):
            name = self.expect(TokenType.IDENTIFIER, "a class name").value
            self.expect(TokenType.LPAREN, "'('")
            args = self.arguments(TokenType.RPAREN, "')'")
            return NewExpr(class_name=name, args=args, **where)

        if self.match(TokenType.LBRACKET):
            elements = self.arguments(TokenType.RBRACKET, "']'")
            return ArrayLiteral(elements=elements, **where)

        if self.match(TokenType.LPAREN):
            expr = self.expression()
            self.expect(TokenType.RPAREN, "')'")
            return expr

        raise self.error("Expected an expression")

    def arguments(self, closer: TokenType, what: str) -> list[Expr]:
        """[ expr { "," expr } ] followed by the closing token."""
        args: list[Expr] = []
        if not self.check(closer):
            args.append(self.expression())
            while self.match(TokenType.COMMA):
                args.append(self.expression())
        self.expect(closer, what)
        return args


def parse(tokens: list[Token], errors: ErrorHandler) -> Program:
    return Parser(tokens, errors).parse_program()