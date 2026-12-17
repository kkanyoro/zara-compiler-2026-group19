import sys
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common.ast_nodes import (
    AssignStmt,
    BinaryOp,
    DoWhileStmt,
    ForStmt,
    FuncCall,
    FuncDecl,
    Identifier,
    Literal,
    Param,
    Program,
    ReturnStmt,
    TypeAnnotation,
    VarDecl,
    UnaryOp,
    IfStmt,
    IndexAccess
)
from sdt_ir.sdt import SyntaxDirectedTranslator
from common.error_handler import ErrorHandler, ErrorPhase


class TestSyntaxDirectedTranslator(unittest.TestCase):
    def setUp(self) -> None:
        self.sdt = SyntaxDirectedTranslator(trace=True)

    def test_arithmetic_expression_synthesis(self) -> None:
        # int total = base + bonus * 2;
        ast = VarDecl(
            var_type=TypeAnnotation(name="int"),
            name="total",
            initializer=BinaryOp(
                left=Identifier(name="base"),
                operator="+",
                right=BinaryOp(
                    left=Identifier(name="bonus"),
                    operator="*",
                    right=Literal(value=2, literal_type="int"),
                ),
            ),
        )
        result = self.sdt.translate(ast)
        lines = [str(instr) for instr in result.code]

        self.assertEqual(result.place, "total")
        self.assertEqual(
            lines,
            [
                "t0 = bonus * 2",
                "t1 = base + t0",
                "total = t1",
            ],
        )
        self.assertIn("BinaryOp -> place=t1", self.sdt.format_trace())

    def test_for_loop_translation(self) -> None:
        # for (int i = 0; i < 3; i = i + 1) { sum = sum + i; }
        loop = ForStmt(
            init=VarDecl(
                var_type=TypeAnnotation(name="int"),
                name="i",
                initializer=Literal(value=0, literal_type="int"),
            ),
            condition=BinaryOp(
                left=Identifier(name="i"),
                operator="<",
                right=Literal(value=3, literal_type="int"),
            ),
            update=AssignStmt(
                target=Identifier(name="i"),
                value=BinaryOp(
                    left=Identifier(name="i"),
                    operator="+",
                    right=Literal(value=1, literal_type="int"),
                ),
            ),
            body=[
                AssignStmt(
                    target=Identifier(name="sum"),
                    value=BinaryOp(
                        left=Identifier(name="sum"),
                        operator="+",
                        right=Identifier(name="i"),
                    ),
                )
            ],
        )
        lines = [str(instr) for instr in self.sdt.translate(loop).code]
        self.assertEqual(
            lines,
            [
                "i = 0",
                "L0:",
                "t0 = i < 3",
                "ifFalse t0 goto L1",
                "t1 = sum + i",
                "sum = t1",
                "t2 = i + 1",
                "i = t2",
                "goto L0",
                "L1:",
            ],
        )

    def test_do_while_translation(self) -> None:
        # do { step = step + 1; } while (step < 2);
        loop = DoWhileStmt(
            body=[
                AssignStmt(
                    target=Identifier(name="step"),
                    value=BinaryOp(
                        left=Identifier(name="step"),
                        operator="+",
                        right=Literal(value=1, literal_type="int"),
                    ),
                )
            ],
            condition=BinaryOp(
                left=Identifier(name="step"),
                operator="<",
                right=Literal(value=2, literal_type="int"),
            ),
        )
        lines = [str(instr) for instr in self.sdt.translate(loop).code]
        self.assertEqual(
            lines,
            [
                "L0:",
                "t0 = step + 1",
                "step = t0",
                "t1 = step < 2",
                "ifFalse t1 goto L1",
                "goto L0",
                "L1:",
            ],
        )

    def test_function_decl_and_call(self) -> None:
        program = Program(
            declarations=[
                FuncDecl(
                    return_type=TypeAnnotation(name="int"),
                    name="add",
                    params=[
                        Param(param_type=TypeAnnotation(name="int"), name="a"),
                        Param(param_type=TypeAnnotation(name="int"), name="b"),
                    ],
                    body=[
                        ReturnStmt(
                            value=BinaryOp(
                                left=Identifier(name="a"),
                                operator="+",
                                right=Identifier(name="b"),
                            )
                        )
                    ],
                ),
                VarDecl(
                    var_type=TypeAnnotation(name="int"),
                    name="res",
                    initializer=FuncCall(
                        callee="add",
                        args=[
                            Literal(value=4, literal_type="int"),
                            Literal(value=5, literal_type="int"),
                        ],
                    ),
                ),
            ]
        )
        lines = [str(instr) for instr in self.sdt.translate(program).code]
        self.assertEqual(
            lines,
            [
                "param 4",
                "param 5",
                "t0 = call func_add, 2",
                "res = t0",
                "goto L0",
                "func_add:",
                "t1 = a + b",
                "return t1",
                "L0:",
            ],
        )
        
    def test_temp_avoids_user_variable_collision(self) -> None:
        program = Program(
            declarations=[
                VarDecl(
                    var_type=TypeAnnotation(name="int"),
                    name="sum",
                    initializer=BinaryOp(
                        left=Identifier(name="a"),
                        operator="+",
                        right=Identifier(name="b"),
                    ),
                ),
                VarDecl(
                    var_type=TypeAnnotation(name="int"),
                    name="t0",
                    initializer=Literal(value=10, literal_type="int"),
                ),
            ]
        )
        lines = [str(instr) for instr in self.sdt.translate(program).code]
        self.assertEqual(
            lines,
            [
                "t1 = a + b",
                "sum = t1",
                "t0 = 10",
            ],
        )

    def test_error_reporting_uses_shared_api(self) -> None:
        error_handler = ErrorHandler()
        sdt = SyntaxDirectedTranslator(error_handler=error_handler)
        program = Program(
            declarations=[
                IfStmt(
                    condition=Literal(value=1, literal_type="int"),
                    then_branch=[],
                    line=3,
                    column=1,
                ),
                VarDecl(
                    var_type=TypeAnnotation(name="int"),
                    name="x",
                    initializer=BinaryOp(
                        left=Literal(value=5, literal_type="int"),
                        operator="%",
                        right=Literal(value=2, literal_type="int"),
                        line=4,
                        column=1,
                    ),
                ),
                VarDecl(
                    var_type=TypeAnnotation(name="int"),
                    name="y",
                    initializer=UnaryOp(
                        operator="!",
                        operand=Identifier(name="flag"),
                        line=5,
                        column=1,
                    ),
                ),
                AssignStmt(
                    target=IndexAccess(
                        target=Identifier(name="arr"),
                        index=Literal(value=0, literal_type="int"),
                    ),
                    value=Literal(value=1, literal_type="int"),
                    line=6,
                    column=1,
                ),
            ]
        )

        sdt.translate(program)
        codegen_errors = error_handler.get_by_phase(ErrorPhase.CODEGEN)
        self.assertEqual(len(codegen_errors), 4)

    def test_func_call_snapshots_arg_before_later_call(self) -> None:
        # f(x, g(y))
        call = FuncCall(
            callee="f",
            args=[
                Identifier(name="x"),
                FuncCall(callee="g", args=[Identifier(name="y")]),
            ],
        )
        lines = [str(instr) for instr in self.sdt.translate(call).code]
        self.assertEqual(
            lines,
            [
                "t0 = x",
                "param y",
                "t1 = call func_g, 1",
                "param t0",
                "param t1",
                "t2 = call func_f, 2",
            ],
        )
if __name__ == "__main__":
    unittest.main()