import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.error_handler import ErrorHandler
from lexer.lexer import tokenize
from parser_bottom_up.parser import parse as bottom_up
from parser_top_down.parser import parse as top_down


def run(parse, source):
    errors = ErrorHandler()
    return parse(tokenize(source, errors), errors), errors


class BottomUpParserTests(unittest.TestCase):
    def test_matches_top_down_on_valid_samples(self):
        for name in ("demo.zara", "week3_parser.zara"):
            with self.subTest(name=name):
                source = (ROOT / "examples/valid" / name).read_text(encoding="utf-8")
                tree, errors = run(bottom_up, source)
                self.assertFalse(errors.has_errors(), errors.format_all())
                self.assertEqual(tree, run(top_down, source)[0])

    def test_precedence_and_associativity(self):
        tree, _ = run(bottom_up, "a - b - c * d;")
        expr = tree.declarations[0].expr
        self.assertEqual(expr.left.operator, "-")
        self.assertEqual(expr.right.operator, "*")

    def test_invalid_assignment_target(self):
        _, errors = run(bottom_up, "x + 1 = 2;")
        self.assertIn("Invalid assignment target", errors.format_all())

    def test_recovers_and_reports_each_error(self):
        _, errors = run(bottom_up, "void f() { int x = ; int y = ; }")
        self.assertEqual(len(errors.errors), 2)

    def test_unclosed_block(self):
        _, errors = run(bottom_up, "void f() { x = 1;")
        self.assertIn("Expected '}'", errors.format_all())


if __name__ == "__main__":
    unittest.main()