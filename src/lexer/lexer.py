
import re

from common.tokens import Token, TokenType, KEYWORDS
from common.error_handler import ErrorHandler, ErrorPhase


# Regular expressions for identifying Zara tokens
TOKEN_PATTERNS = [
    ("WHITESPACE", r"[ \t]+"),
    ("NEWLINE", r"\n"),
    ("COMMENT", r"//[^\n]*"),
    ("FLOAT_LITERAL", r"\d+\.\d+"),
    ("INT_LITERAL", r"\d+"),
    ("STRING_LITERAL", r'"([^"\\]|\\.)*"'),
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
]


# Map operator and delimiter names to TokenType
TOKEN_MAP = {
    "EQUAL": TokenType.EQUAL,
    "ASSIGN": TokenType.ASSIGN,
    "PLUS": TokenType.PLUS,
    "MINUS": TokenType.MINUS,
    "MULTIPLY": TokenType.MULTIPLY,
    "DIVIDE": TokenType.DIVIDE,
    "LESS": TokenType.LESS,
    "GREATER": TokenType.GREATER,
    "DELIMITER": {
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
    },
}


def tokenize(source: str, errors: ErrorHandler) -> list[Token]:
    tokens = []

    line = 1
    column = 1
    position = 0

    while position < len(source):
        matched = False

        for name, pattern in TOKEN_PATTERNS:
            match = re.match(pattern, source[position:])

            if not match:
                continue

            value = match.group(0)
            matched = True

            if name == "WHITESPACE":
                column += len(value)

            elif name == "NEWLINE":
                line += 1
                column = 1

            elif name == "COMMENT":
                column += len(value)

            else:
                token_type = None

                if name == "FLOAT_LITERAL":
                    token_type = TokenType.FLOAT_LITERAL

                elif name == "INT_LITERAL":
                    token_type = TokenType.INT_LITERAL

                elif name == "STRING_LITERAL":
                    token_type = TokenType.STRING_LITERAL

                elif name == "IDENTIFIER":
                    token_type = KEYWORDS.get(value, TokenType.IDENTIFIER)

                elif name == "DELIMITER":
                    token_type = TOKEN_MAP["DELIMITER"][value]

                else:
                    token_type = TOKEN_MAP[name]

                tokens.append(
                    Token(
                        type=token_type,
                        value=value,
                        line=line,
                        column=column
                    )
                )

                column += len(value)

            position += len(value)
            break

        if not matched:
            errors.report(
                ErrorPhase.LEXICAL,
                f"Unexpected character '{source[position]}'",
                line,
                column
            )

            position += 1
            column += 1

    tokens.append(
        Token(
            type=TokenType.EOF,
            value="",
            line=line,
            column=column
        )
    )

    return tokens
