from dataclasses import dataclass
from enum import Enum

class TokenType(Enum):
    # Data types
    INTEGER = "int"
    FLOAT = "float"
    STRING = "string"
    ARRAY = "array"
    STACK = "stack"
    VOID = "void"

    # Control flow and subprograms
    IF = "if"
    ELSE = "else"
    DO = "do"
    WHILE = "while"
    FOR = "for"
    FUNC = "func"
    RETURN = "return"

    # Object-oriented
    CLASS = "class"
    EXTENDS = "extends"
    NEW = "new"
    THIS = "this"

    # Operators
    ASSIGN = "="
    PLUS = "+"
    MINUS = "-"
    MULTIPLY = "*"
    DIVIDE = "/"
    LESS = "<"
    GREATER = ">"
    EQUAL = "=="

    # Literals and identifiers
    IDENTIFIER = "IDENTIFIER"
    INT_LITERAL = "INT_LITERAL"
    FLOAT_LITERAL = "FLOAT_LITERAL"
    STRING_LITERAL = "STRING_LITERAL"

    # Delimiters
    LPAREN = "("
    RPAREN = ")"
    LBRACE = "{"
    RBRACE = "}"
    LBRACKET = "["
    RBRACKET = "]"
    SEMICOLON = ";"
    COMMA = ","
    DOT = "."
    COLON = ":"

    # Control
    EOF = "EOF"
    UNKNOWN = "UNKNOWN"

KEYWORDS: dict[str, TokenType] = {
    "int": TokenType.INTEGER,
    "float": TokenType.FLOAT,
    "string": TokenType.STRING,
    "array": TokenType.ARRAY,
    "stack": TokenType.STACK,
    "void": TokenType.VOID,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "do": TokenType.DO,
    "while": TokenType.WHILE,
    "for": TokenType.FOR,
    "func": TokenType.FUNC,
    "return": TokenType.RETURN,
    "class": TokenType.CLASS,
    "extends": TokenType.EXTENDS,
    "new": TokenType.NEW,
    "this": TokenType.THIS,
}

@dataclass(frozen=True)
class Token:
    type: TokenType
    value: str
    line: int
    column: int