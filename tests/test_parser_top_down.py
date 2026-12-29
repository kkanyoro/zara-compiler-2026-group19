import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.ast_nodes import (
    AssignStmt, BinaryOp, ClassDecl, ForStmt, FuncDecl, IfStmt, VarDecl,
)
from common.error_handler import ErrorHandler
from lexer.lexer import tokenize
from parser_top_down.parser import parse


def run(source):
    errors = ErrorHandler()
    program = parse(tokenize(source, errors), errors)
    return program.declarations, errors


class TopDownParserTests(unittest.TestCase):
    def tree(self, source):
        declarations, errors = run(source)
        self.assertFalse(errors.has_errors(), errors.format_all())
        return declarations

    def test_multiplication_binds_tighter(self):
        expr = self.tree("1 + 2 * 3;")[0].expr
        self.assertEqual(expr.operator, "+")
        self.assertEqual(expr.right.operator, "*")

    def test_subtraction_is_left_associative(self):
        expr = self.tree("a - b - c;")[0].expr
        self.assertIsInstance(expr.left, BinaryOp)
        self.assertEqual(expr.right.name, "c")

    def test_declarations(self):
        nodes = self.tree("int x = 1; void f(int a) { } class B extends A { int y; }")
        self.assertEqual([type(n) for n in nodes], [VarDecl, FuncDecl, ClassDecl])
        self.assertEqual(nodes[2].parent, "A")

    def test_control_flow(self):
        nodes = self.tree(
            "if (x > 1) { x = 0; } else if (x < 0) { x = 1; } "
            "for (int i = 0; i < 3; i = i + 1) { }"
        )
        self.assertIsInstance(nodes[0], IfStmt)
        self.assertIsInstance(nodes[0].else_branch[0], IfStmt)
        self.assertIsInstance(nodes[1], ForStmt)
        self.assertIsInstance(nodes[1].update, AssignStmt)

    def test_demo_program_parses(self):
        source = (ROOT / "examples/valid/demo.zara").read_text(encoding="utf-8")
        self.assertTrue(self.tree(source))

    def test_invalid_assignment_target(self):
        _, errors = run("x + 1 = 2;")
        self.assertIn("Invalid assignment target", errors.format_all())

    def test_recovers_and_reports_each_error(self):
        _, errors = run("void f() { int x = ; int y = ; }")
        self.assertEqual(len(errors.errors), 2)

    def test_unclosed_block(self):
        _, errors = run("void f() { x = 1;")
        self.assertIn("Expected '}'", errors.format_all())


if __name__ == "__main__":
    unittest.main()