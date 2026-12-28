import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common.error_handler import ErrorHandler, ErrorPhase
from common.tokens import Token, TokenType
from lexer.lexer import tokenize


class LexerTests(unittest.TestCase):
    def test_keywords_and_identifiers(self) -> None:
        errors = ErrorHandler()
        tokens = tokenize("int age = 20; integer format returning className", errors)

        self.assertFalse(errors.has_errors())
        self.assertEqual(tokens[0].type, TokenType.INTEGER)
        self.assertEqual(tokens[1].type, TokenType.IDENTIFIER)
        self.assertEqual(tokens[2].type, TokenType.ASSIGN)
        self.assertEqual(tokens[3].type, TokenType.INT_LITERAL)
        self.assertEqual(
            [token.type for token in tokens[5:9]],
            [TokenType.IDENTIFIER] * 4,
        )

    def test_all_zara_keywords_and_types(self) -> None:
        source = (
            "int float string array stack void "
            "if else do while for func return "
            "class extends new this"
        )
        errors = ErrorHandler()
        tokens = tokenize(source, errors)

        self.assertFalse(errors.has_errors())
        self.assertEqual(
            [token.type for token in tokens[:-1]],
            [
                TokenType.INTEGER,
                TokenType.FLOAT,
                TokenType.STRING,
                TokenType.ARRAY,
                TokenType.STACK,
                TokenType.VOID,
                TokenType.IF,
                TokenType.ELSE,
                TokenType.DO,
                TokenType.WHILE,
                TokenType.FOR,
                TokenType.FUNC,
                TokenType.RETURN,
                TokenType.CLASS,
                TokenType.EXTENDS,
                TokenType.NEW,
                TokenType.THIS,
            ],
        )

    def test_operators_and_maximal_munch(self) -> None:
        errors = ErrorHandler()
        tokens = tokenize("a==b = c+d - e*f / g < h > i", errors)

        self.assertFalse(errors.has_errors())
        operators = [
            token.type
            for token in tokens
            if token.type not in {TokenType.IDENTIFIER, TokenType.EOF}
        ]
        self.assertEqual(
            operators,
            [
                TokenType.EQUAL,
                TokenType.ASSIGN,
                TokenType.PLUS,
                TokenType.MINUS,
                TokenType.MULTIPLY,
                TokenType.DIVIDE,
                TokenType.LESS,
                TokenType.GREATER,
            ],
        )

    def test_delimiters_and_eof(self) -> None:
        errors = ErrorHandler()
        tokens = tokenize("(){}[];,.:", errors)

        self.assertFalse(errors.has_errors())
        self.assertEqual(
            [token.type for token in tokens],
            [
                TokenType.LPAREN,
                TokenType.RPAREN,
                TokenType.LBRACE,
                TokenType.RBRACE,
                TokenType.LBRACKET,
                TokenType.RBRACKET,
                TokenType.SEMICOLON,
                TokenType.COMMA,
                TokenType.DOT,
                TokenType.COLON,
                TokenType.EOF,
            ],
        )

    def test_float_and_int_literals(self) -> None:
        errors = ErrorHandler()
        tokens = tokenize("float price = 25.50; int qty = 42;", errors)

        self.assertFalse(errors.has_errors())
        self.assertEqual(tokens[3].type, TokenType.FLOAT_LITERAL)
        self.assertEqual(tokens[3].value, "25.50")
        self.assertEqual(tokens[8].type, TokenType.INT_LITERAL)
        self.assertEqual(tokens[8].value, "42")

    def test_string_literals_and_escapes(self) -> None:
        errors = ErrorHandler()
        source = r'string a = "Zara"; string b = ""; string c = "say \"hi\"";'
        tokens = tokenize(source, errors)

        self.assertFalse(errors.has_errors())
        string_tokens = [token.value for token in tokens if token.type == TokenType.STRING_LITERAL]
        self.assertEqual(string_tokens, ['"Zara"', '""', r'"say \"hi\""'])

    def test_comments_and_crlf_line_column_tracking(self) -> None:
        source = "// line comment\r\n/* multi\r\nline */\r\nfloat price = 25.50;"
        errors = ErrorHandler()
        tokens = tokenize(source, errors)

        self.assertFalse(errors.has_errors())
        self.assertEqual(tokens[0], Token(TokenType.FLOAT, "float", line=4, column=1))
        self.assertEqual(tokens[1], Token(TokenType.IDENTIFIER, "price", line=4, column=7))
        self.assertEqual(tokens[3], Token(TokenType.FLOAT_LITERAL, "25.50", line=4, column=15))
        self.assertEqual(tokens[-1], Token(TokenType.EOF, "", line=4, column=21))

    def test_block_comment_inline_column_tracking(self) -> None:
        errors = ErrorHandler()
        tokens = tokenize("int /* skip */ x = 1;", errors)

        self.assertFalse(errors.has_errors())
        self.assertEqual(tokens[0], Token(TokenType.INTEGER, "int", line=1, column=1))
        self.assertEqual(tokens[1], Token(TokenType.IDENTIFIER, "x", line=1, column=16))

    def test_unexpected_character_and_recovery(self) -> None:
        errors = ErrorHandler()
        tokens = tokenize("int age = 20 @;\nfloat ok = 1.5;", errors)

        self.assertTrue(errors.has_errors())
        lex_errors = errors.get_by_phase(ErrorPhase.LEXICAL)
        self.assertEqual(len(lex_errors), 1)
        self.assertEqual((lex_errors[0].line, lex_errors[0].column), (1, 14))

        line2 = [token for token in tokens if token.line == 2 and token.type != TokenType.EOF]
        self.assertEqual(
            [token.type for token in line2],
            [
                TokenType.FLOAT,
                TokenType.IDENTIFIER,
                TokenType.ASSIGN,
                TokenType.FLOAT_LITERAL,
                TokenType.SEMICOLON,
            ],
        )

    def test_unterminated_string_and_recovery(self) -> None:
        source = 'string bad = "hello\nint after = 5;\nstring tail = "abc\\'
        errors = ErrorHandler()
        tokens = tokenize(source, errors)

        lex_errors = errors.get_by_phase(ErrorPhase.LEXICAL)
        self.assertEqual(len(lex_errors), 2)
        self.assertEqual((lex_errors[0].line, lex_errors[0].column), (1, 14))
        self.assertEqual((lex_errors[1].line, lex_errors[1].column), (3, 15))

        line2 = [token for token in tokens if token.line == 2]
        self.assertEqual(
            [token.type for token in line2],
            [
                TokenType.INTEGER,
                TokenType.IDENTIFIER,
                TokenType.ASSIGN,
                TokenType.INT_LITERAL,
                TokenType.SEMICOLON,
            ],
        )

    def test_unclosed_block_comment_error(self) -> None:
        source = "int x = 1;\n/* unclosed comment\nint y = 2;"
        errors = ErrorHandler()
        tokens = tokenize(source, errors)

        lex_errors = errors.get_by_phase(ErrorPhase.LEXICAL)
        self.assertEqual(len(lex_errors), 1)
        self.assertEqual((lex_errors[0].line, lex_errors[0].column), (2, 1))
        self.assertEqual(tokens[-1], Token(TokenType.EOF, "", line=3, column=11))

    def test_demo_zara_tokenizes_without_errors(self) -> None:
        demo_path = REPO_ROOT / "examples" / "valid" / "demo.zara"
        source = demo_path.read_text(encoding="utf-8")
        errors = ErrorHandler()
        tokens = tokenize(source, errors)

        self.assertFalse(errors.has_errors())
        self.assertGreater(len(tokens), 1)
        self.assertEqual(tokens[-1].type, TokenType.EOF)

        present = {token.type for token in tokens}
        for expected in (
            TokenType.CLASS,
            TokenType.EXTENDS,
            TokenType.NEW,
            TokenType.THIS,
            TokenType.ARRAY,
            TokenType.STACK,
            TokenType.FOR,
            TokenType.DO,
            TokenType.WHILE,
            TokenType.IF,
            TokenType.ELSE,
            TokenType.RETURN,
            TokenType.VOID,
            TokenType.EQUAL,
            TokenType.GREATER,
            TokenType.LESS,
            TokenType.FLOAT_LITERAL,
            TokenType.STRING_LITERAL,
        ):
            self.assertIn(expected, present)

    def test_invalid_sample_file_reports_lexical_errors(self) -> None:
        invalid_path = REPO_ROOT / "examples" / "invalid" / "week2_lexer_invalid.zara"
        source = invalid_path.read_text(encoding="utf-8")
        errors = ErrorHandler()
        tokens = tokenize(source, errors)

        self.assertTrue(errors.has_errors())
        lex_errors = errors.get_by_phase(ErrorPhase.LEXICAL)
        self.assertEqual(len(lex_errors), 2)
        self.assertEqual((lex_errors[0].line, lex_errors[0].column), (3, 20))
        self.assertEqual((lex_errors[1].line, lex_errors[1].column), (4, 17))

        line5 = [token for token in tokens if token.line == 5 and token.type != TokenType.EOF]
        self.assertEqual(
            [token.type for token in line5],
            [
                TokenType.FLOAT,
                TokenType.IDENTIFIER,
                TokenType.ASSIGN,
                TokenType.FLOAT_LITERAL,
                TokenType.SEMICOLON,
            ],
        )
    def test_cr_only_and_crlf_backslash_before_newline(self) -> None:
        cr_source = 'string a = "hello\\\rint x = 1;\rstring b = "world";'
        errors = ErrorHandler()
        tokens = tokenize(cr_source, errors)

        lex_errors = errors.get_by_phase(ErrorPhase.LEXICAL)
        self.assertEqual(len(lex_errors), 1)
        self.assertEqual((lex_errors[0].line, lex_errors[0].column), (1, 12))
        self.assertEqual(lex_errors[0].message, 'Unterminated string literal: "hello\\')

        line2 = [token for token in tokens if token.line == 2]
        self.assertEqual(
            [token.type for token in line2],
            [
                TokenType.INTEGER,
                TokenType.IDENTIFIER,
                TokenType.ASSIGN,
                TokenType.INT_LITERAL,
                TokenType.SEMICOLON,
            ],
        )
        self.assertEqual(line2[0].column, 1)

        line3 = [token for token in tokens if token.line == 3 and token.type != TokenType.EOF]
        self.assertEqual(
            [token.type for token in line3],
            [
                TokenType.STRING,
                TokenType.IDENTIFIER,
                TokenType.ASSIGN,
                TokenType.STRING_LITERAL,
                TokenType.SEMICOLON,
            ],
        )
        self.assertEqual(line3[3].value, '"world"')

        crlf_source = 'string bad = "abc\\\r\nint y = 2;'
        crlf_errors = ErrorHandler()
        crlf_tokens = tokenize(crlf_source, crlf_errors)

        crlf_lex = crlf_errors.get_by_phase(ErrorPhase.LEXICAL)
        self.assertEqual(len(crlf_lex), 1)
        self.assertEqual(crlf_lex[0].message, 'Unterminated string literal: "abc\\')
        self.assertEqual(
            [
                (t.type, t.line, t.column)
                for t in crlf_tokens
                if t.line == 2 and t.type != TokenType.EOF
            ],
            [
                (TokenType.INTEGER, 2, 1),
                (TokenType.IDENTIFIER, 2, 5),
                (TokenType.ASSIGN, 2, 7),
                (TokenType.INT_LITERAL, 2, 9),
                (TokenType.SEMICOLON, 2, 10),
            ],
        )

if __name__ == "__main__":
    unittest.main()