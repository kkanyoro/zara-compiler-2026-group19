import sys
from pathlib import Path
import unittest

# Make the src directory accessible
SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))

from lexer.lexer import tokenize
from common.tokens import TokenType
from common.error_handler import ErrorHandler


class LexerTests(unittest.TestCase):

    def test_keywords_and_identifiers(self):
        errors = ErrorHandler()
        tokens = tokenize("int age = 20;", errors)

        self.assertEqual(tokens[0].type, TokenType.INTEGER)
        self.assertEqual(tokens[1].type, TokenType.IDENTIFIER)
        self.assertEqual(tokens[2].type, TokenType.ASSIGN)
        self.assertEqual(tokens[3].type, TokenType.INT_LITERAL)
        self.assertFalse(errors.has_errors())

    def test_float_literal(self):
        errors = ErrorHandler()
        tokens = tokenize("float price = 25.50;", errors)

        self.assertEqual(tokens[3].type, TokenType.FLOAT_LITERAL)
        self.assertEqual(tokens[3].value, "25.50")
        self.assertFalse(errors.has_errors())

    def test_string_literal(self):
        errors = ErrorHandler()
        tokens = tokenize('string name = "Zara";', errors)

        self.assertEqual(tokens[3].type, TokenType.STRING_LITERAL)
        self.assertFalse(errors.has_errors())

    def test_comments_are_ignored(self):
        errors = ErrorHandler()
        tokens = tokenize("// comment\nint age = 20;", errors)

        self.assertEqual(tokens[0].type, TokenType.INTEGER)
        self.assertEqual(tokens[0].line, 2)
        self.assertFalse(errors.has_errors())

    def test_lexical_error(self):
        errors = ErrorHandler()
        tokenize("int age = 20 @;", errors)

        self.assertTrue(errors.has_errors())
        self.assertEqual(len(errors.get_by_phase(
            __import__("common.error_handler", fromlist=["ErrorPhase"]).ErrorPhase.LEXICAL
        )), 1)


if __name__ == "__main__":
    unittest.main()
