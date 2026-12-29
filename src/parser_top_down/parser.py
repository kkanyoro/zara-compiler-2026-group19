"""Recursive-descent (top-down) parser for Zara. One method per grammar rule."""

from common.ast_nodes import (
    ArrayLiteral, AssignStmt, BinaryOp, ClassDecl, DoWhileStmt, Expr, ExprStmt,
    ForStmt, FuncCall, FuncDecl, Identifier, IfStmt, IndexAccess, Literal,
    MemberAccess, MethodCall, NewExpr, Param, Program, ReturnStmt, Stmt, ThisExpr,
    TypeAnnotation, UnaryOp, VarDecl,
)
from common.error_handler import ErrorHandler, ErrorPhase
from common.tokens import Token, TokenType

TYPE_KEYWORDS = (
    TokenType.INTEGER, TokenType.FLOAT, TokenType.STRING,
    TokenType.ARRAY, TokenType.STACK, TokenType.VOID,
)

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

    def synchronize(self, in_block: bool = False) -> None:
        """Panic mode: skip past the next ';' or '}' of the broken construct."""
        depth = 0
        while not self.check(TokenType.EOF):
            if depth == 0 and self.check(TokenType.RBRACE):
                if not in_block:
                    self.advance()
                return
            kind = self.advance().type
            if kind == TokenType.LBRACE:
                depth += 1
            elif kind == TokenType.RBRACE:
                depth -= 1
                if depth == 0:
                    return
            elif kind == TokenType.SEMICOLON and depth == 0:
                return

    # ---------- declarations ----------
    def parse_program(self) -> Program:
        declarations: list[Stmt] = []
        while not self.check(TokenType.EOF):
            try:
                declarations.append(self.declaration())
            except ParseError:
                self.synchronize()
        return Program(declarations=declarations, line=1, column=1)

    def declaration(self) -> Stmt:
        if self.check(TokenType.CLASS):
            return self.class_decl()
        if self.check(TokenType.FUNC):
            return self.func_keyword_decl()
        if self.starts_type():
            return self.typed_declaration()
        return self.statement()

    def func_keyword_decl(self) -> FuncDecl:
        """'func' type IDENT ...: must be a function."""
        self.advance()  # 'func'
        return self.func_decl(*self.type_and_name())

    def starts_type(self) -> bool:
        """A type keyword, or 'ClassName name' (two identifiers in a row)."""
        if self.check(*TYPE_KEYWORDS):
            return True
        return (self.check(TokenType.IDENTIFIER)
                and self.peek(1).type == TokenType.IDENTIFIER)

    def type_and_name(self) -> tuple[TypeAnnotation, Token]:
        if not self.starts_type():
            raise self.error("Expected a type")
        token = self.advance()
        var_type = TypeAnnotation(name=token.value, line=token.line, column=token.column)
        return var_type, self.expect(TokenType.IDENTIFIER, "a name")

    def typed_declaration(self) -> Stmt:
        """funcDecl or varDecl: both begin with 'type IDENT'."""
        var_type, name = self.type_and_name()
        if self.check(TokenType.LPAREN):
            return self.func_decl(var_type, name)
        decl = self.var_rest(var_type, name)
        self.expect(TokenType.SEMICOLON, "';'")
        return decl

    def var_rest(self, var_type: TypeAnnotation, name: Token) -> VarDecl:
        initializer = self.expression() if self.match(TokenType.ASSIGN) else None
        return VarDecl(
            var_type=var_type, name=name.value, initializer=initializer,
            line=var_type.line, column=var_type.column,
        )

    def func_decl(self, return_type: TypeAnnotation, name: Token) -> FuncDecl:
        self.expect(TokenType.LPAREN, "'('")
        params: list[Param] = []
        if not self.check(TokenType.RPAREN):
            params.append(self.param())
            while self.match(TokenType.COMMA):
                params.append(self.param())
        self.expect(TokenType.RPAREN, "')'")
        return FuncDecl(
            return_type=return_type, name=name.value, params=params,
            body=self.block(), line=return_type.line, column=return_type.column,
        )

    def param(self) -> Param:
        param_type, name = self.type_and_name()
        return Param(
            param_type=param_type, name=name.value,
            line=param_type.line, column=param_type.column,
        )

    def class_decl(self) -> ClassDecl:
        start = self.advance()  # 'class'
        name = self.expect(TokenType.IDENTIFIER, "a class name").value
        parent = None
        if self.match(TokenType.EXTENDS):
            parent = self.expect(TokenType.IDENTIFIER, "a parent class name").value
        self.expect(TokenType.LBRACE, "'{'")
        fields: list[VarDecl] = []
        methods: list[FuncDecl] = []
        while not self.check(TokenType.RBRACE, TokenType.EOF):
            try:
                member = (self.func_keyword_decl() if self.check(TokenType.FUNC)
                          else self.typed_declaration())
            except ParseError:
                self.synchronize(in_block=True)
        self.expect(TokenType.RBRACE, "'}'")
        return ClassDecl(
            name=name, parent=parent, fields=fields, methods=methods,
            line=start.line, column=start.column,
        )

    # ---------- statements ----------
    def block(self) -> list[Stmt]:
        self.expect(TokenType.LBRACE, "'{'")
        statements: list[Stmt] = []
        while not self.check(TokenType.RBRACE, TokenType.EOF):
            try:
                statements.append(self.statement())
            except ParseError:
                self.synchronize(in_block=True)
        self.expect(TokenType.RBRACE, "'}'")
        return statements

    def statement(self) -> Stmt:
        if self.check(TokenType.IF):
            return self.if_stmt()
        if self.check(TokenType.FOR):
            return self.for_stmt()
        if self.check(TokenType.DO):
            return self.do_while()
        if self.check(TokenType.RETURN):
            return self.return_stmt()
        if self.starts_type():
            stmt = self.var_rest(*self.type_and_name())
        else:
            stmt = self.simple()
        self.expect(TokenType.SEMICOLON, "';'")
        return stmt

    def simple(self) -> Stmt:
        """An assignment or a bare expression, without the ';'."""
        expr = self.expression()
        if self.check(TokenType.ASSIGN):
            if not isinstance(expr, (Identifier, MemberAccess, IndexAccess)):
                raise self.error("Invalid assignment target")
            self.advance()
            return AssignStmt(
                target=expr, value=self.expression(),
                line=expr.line, column=expr.column,
            )
        return ExprStmt(expr=expr, line=expr.line, column=expr.column)

    def condition(self) -> Expr:
        self.expect(TokenType.LPAREN, "'('")
        expr = self.expression()
        self.expect(TokenType.RPAREN, "')'")
        return expr

    def if_stmt(self) -> IfStmt:
        start = self.advance()  # 'if'
        condition = self.condition()
        then_branch = self.block()
        else_branch = None
        if self.match(TokenType.ELSE):
            else_branch = [self.if_stmt()] if self.check(TokenType.IF) else self.block()
        return IfStmt(
            condition=condition, then_branch=then_branch, else_branch=else_branch,
            line=start.line, column=start.column,
        )

    def for_stmt(self) -> ForStmt:
        start = self.advance()  # 'for'
        self.expect(TokenType.LPAREN, "'('")
        init = condition = update = None
        if self.starts_type():
            init = self.var_rest(*self.type_and_name())
        elif not self.check(TokenType.SEMICOLON):
            init = self.simple()
        self.expect(TokenType.SEMICOLON, "';'")
        if not self.check(TokenType.SEMICOLON):
            condition = self.expression()
        self.expect(TokenType.SEMICOLON, "';'")
        if not self.check(TokenType.RPAREN):
            update = self.simple()
        self.expect(TokenType.RPAREN, "')'")
        return ForStmt(
            init=init, condition=condition, update=update, body=self.block(),
            line=start.line, column=start.column,
        )

    def do_while(self) -> DoWhileStmt:
        start = self.advance()  # 'do'
        body = self.block()
        self.expect(TokenType.WHILE, "'while'")
        condition = self.condition()
        self.expect(TokenType.SEMICOLON, "';'")
        return DoWhileStmt(
            body=body, condition=condition, line=start.line, column=start.column
        )

    def return_stmt(self) -> ReturnStmt:
        start = self.advance()  # 'return'
        value = None if self.check(TokenType.SEMICOLON) else self.expression()
        self.expect(TokenType.SEMICOLON, "';'")
        return ReturnStmt(value=value, line=start.line, column=start.column)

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