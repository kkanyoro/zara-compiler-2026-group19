import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.ast_nodes import (
    ArrayLiteral, AssignStmt, BinaryOp, ClassDecl, ForStmt, FuncDecl, IfStmt,
    IndexAccess, MemberAccess, MethodCall, UnaryOp, VarDecl,
)
from common.error_handler import ErrorHandler
from lexer.lexer import tokenize
from parser_top_down.parser import parse
from sdt_ir.tac_generator import generate_tac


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

    def test_division_is_left_associative(self):
        expr = self.tree("8 / 4 / 2;")[0].expr
        self.assertEqual(expr.left.operator, "/")
        self.assertEqual(expr.right.value, 2)

    def test_unary_minus(self):
        first, second = self.tree("-a + b; --x;")
        self.assertIsInstance(first.expr.left, UnaryOp)
        self.assertIsInstance(second.expr.operand, UnaryOp)

    def test_postfix_chaining(self):
        nodes = self.tree("a.b.c; arr[i].field; obj.method().x; arr[0][1];")
        chain, element, call, grid = [node.expr for node in nodes]
        self.assertIsInstance(chain.obj, MemberAccess)
        self.assertIsInstance(element.obj, IndexAccess)
        self.assertIsInstance(call.obj, MethodCall)
        self.assertIsInstance(grid.target, IndexAccess)

    def test_empty_for_header(self):
        loop = self.tree("for (;;) { }")[0]
        self.assertEqual(
            (loop.init, loop.condition, loop.update), (None, None, None))

    def test_do_while_needs_semicolon(self):
        _, errors = run("do { } while (x < 1)")
        self.assertIn("Expected ';'", errors.format_all())

    def test_empty_array_literal(self):
        literal = self.tree("array a = [];")[0].initializer
        self.assertIsInstance(literal, ArrayLiteral)
        self.assertEqual(literal.elements, [])

    def test_recovers_from_unclosed_brackets(self):
        for source in ("x = (1 + 2; int y = 3;", "x = [1, 2; int y = 3;"):
            with self.subTest(source=source):
                declarations, errors = run(source)
                self.assertEqual(len(errors.errors), 1)
                self.assertEqual(declarations[-1].name, "y")

    def test_optional_func_keyword(self):
        nodes = self.tree("func int f() { } class A { func void g() { } }")
        self.assertIsInstance(nodes[0], FuncDecl)
        self.assertEqual(nodes[1].methods[0].name, "g")

    def test_func_must_declare_a_function(self):
        _, errors = run("func int x;")
        self.assertIn("Expected '('", errors.format_all())

    def test_demo_generates_tac(self):
        source = (ROOT / "examples/valid/demo.zara").read_text(encoding="utf-8")
        errors = ErrorHandler()
        program = parse(tokenize(source, errors), errors)
        self.assertTrue(generate_tac(program, errors))
        self.assertFalse(errors.has_errors(), errors.format_all())


if __name__ == "__main__":
    unittest.main()