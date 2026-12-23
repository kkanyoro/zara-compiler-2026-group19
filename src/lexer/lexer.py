import re

from common.error_handler import ErrorHandler, ErrorPhase
from common.tokens import KEYWORDS, Token, TokenType

TOKEN_PATTERNS: list[tuple[str, str]] = [
    ("WHITESPACE", r"[ \t\f\v]+"),
    ("NEWLINE", r"\r\n|\r|\n"),
    ("LINE_COMMENT", r"//[^\r\n]*"),
    ("BLOCK_COMMENT", r"/\*[\s\S]*?\*/"),
    ("UNCLOSED_BLOCK_COMMENT", r"/\*[\s\S]*"),
    ("FLOAT_LITERAL", r"\d+\.\d+"),
    ("INT_LITERAL", r"\d+"),
    ("STRING_LITERAL", r'"(?:\\.|[^"\\\r\n])*"'),
    ("UNTERMINATED_STRING", r'"(?:\\.|[^"\\\r\n])*\\?'),
    ("IDENTIFIER", r"[a-zA-Z_][a-zA-Z0-9_]*"),
    ("EQUAL", r"=="),
    ("ASSIGN", r"="),
    ("PLUS", r"\+"),
    ("MINUS", r"-"),
    ("MULTIPLY", r"\*"),
    ("DIVIDE", r"/"),
    ("LESS", r"<"),
    ("GREATER", r">"),
    ("DELIMITER", r"[(){}\[\];,.:]"),
    ("MISMATCH", r"."),
]

MASTER_REGEX = re.compile(
    "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_PATTERNS)
)

TOKEN_MAP: dict[str, TokenType] = {
    "FLOAT_LITERAL": TokenType.FLOAT_LITERAL,
    "INT_LITERAL": TokenType.INT_LITERAL,
    "STRING_LITERAL": TokenType.STRING_LITERAL,
    "EQUAL": TokenType.EQUAL,
    "ASSIGN": TokenType.ASSIGN,
    "PLUS": TokenType.PLUS,
    "MINUS": TokenType.MINUS,
    "MULTIPLY": TokenType.MULTIPLY,
    "DIVIDE": TokenType.DIVIDE,
    "LESS": TokenType.LESS,
    "GREATER": TokenType.GREATER,
}

DELIMITER_MAP: dict[str, TokenType] = {
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
    "[": TokenType.LBRACKET,
    "]": TokenType.RBRACKET,
    ";": TokenType.SEMICOLON,
    ",": TokenType.COMMA,
    ".": TokenType.DOT,
    ":": TokenType.COLON,
}


def tokenize(source: str, errors: ErrorHandler | None = None) -> list[Token]:
    error_handler = errors if errors is not None else ErrorHandler()
    tokens: list[Token] = []
    line = 1
    column = 1

    for match in MASTER_REGEX.finditer(source):
        name = match.lastgroup
        value = match.group(0)

        if name == "WHITESPACE" or name == "LINE_COMMENT":
            column += len(value)
        elif name == "NEWLINE":
            line += 1
            column = 1
        elif name == "BLOCK_COMMENT":
            if "\n" in value or "\r" in value:
                normalized = value.replace("\r\n", "\n").replace("\r", "\n")
                line += normalized.count("\n")
                column = len(normalized) - normalized.rfind("\n")
            else:
                column += len(value)
        elif name == "UNCLOSED_BLOCK_COMMENT":
            error_handler.report(
                ErrorPhase.LEXICAL, "Unterminated block comment", line, column
            )
            normalized = value.replace("\r\n", "\n").replace("\r", "\n")
            if "\n" in normalized:
                line += normalized.count("\n")
                column = len(normalized) - normalized.rfind("\n")
            else:
                column += len(normalized)
        elif name == "UNTERMINATED_STRING":
            error_handler.report(
                ErrorPhase.LEXICAL,
                f"Unterminated string literal: {value}",
                line,
                column,
            )
            column += len(value)
        elif name == "MISMATCH":
            error_handler.report(
                ErrorPhase.LEXICAL,
                f"Unexpected character '{value}'",
                line,
                column,
            )
            column += len(value)
        else:
            if name == "IDENTIFIER":
                token_type = KEYWORDS.get(value, TokenType.IDENTIFIER)
            elif name == "DELIMITER":
                token_type = DELIMITER_MAP[value]
            else:
                token_type = TOKEN_MAP[name]  # type: ignore[index]

            tokens.append(Token(type=token_type, value=value, line=line, column=column))
            column += len(value)

    tokens.append(Token(type=TokenType.EOF, value="", line=line, column=column))
    return tokens