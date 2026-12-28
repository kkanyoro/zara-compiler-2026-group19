import sys
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from common.ast_nodes import (
    ArrayLiteral,
    AssignStmt,
    BinaryOp,
    ClassDecl,
    DoWhileStmt,
    ExprStmt,
    ForStmt,
    FuncCall,
    FuncDecl,
    Identifier,
    IfStmt,
    IndexAccess,
    Literal,
    MemberAccess,
    MethodCall,
    NewExpr,
    Param,
    Program,
    ReturnStmt,
    ThisExpr,
    TypeAnnotation,
    VarDecl,
)
from common.error_handler import ErrorHandler, ErrorPhase
from common.tac import TACInstruction, TACOp
from sdt_ir.tac_generator import TACGenerator, generate_tac


class TestTACGenerator(unittest.TestCase):
    def setUp(self) -> None:
        self.errors = ErrorHandler()
        self.gen = TACGenerator(error_handler=self.errors)

    def test_if_and_if_else(self) -> None:
        program = Program(
            declarations=[
                IfStmt(
                    condition=BinaryOp(
                        left=Identifier(name="flag"),
                        operator="==",
                        right=Literal(value=1, literal_type="int"),
                    ),
                    then_branch=[
                        AssignStmt(
                            target=Identifier(name="x"),
                            value=Literal(value=10, literal_type="int"),
                        )
                    ],
                ),
                IfStmt(
                    condition=BinaryOp(
                        left=Identifier(name="x"),
                        operator=">",
                        right=Literal(value=5, literal_type="int"),
                    ),
                    then_branch=[
                        AssignStmt(
                            target=Identifier(name="x"),
                            value=BinaryOp(
                                left=Identifier(name="x"),
                                operator="-",
                                right=Literal(value=1, literal_type="int"),
                            ),
                        )
                    ],
                    else_branch=[
                        AssignStmt(
                            target=Identifier(name="x"),
                            value=BinaryOp(
                                left=Identifier(name="x"),
                                operator="+",
                                right=Literal(value=1, literal_type="int"),
                            ),
                        )
                    ],
                ),
            ]
        )
        lines = [str(instr) for instr in self.gen.translate(program).code]
        self.assertEqual(
            lines,
            [
                "t0 = flag == 1",
                "ifFalse t0 goto L0",
                "x = 10",
                "L0:",
                "t1 = x > 5",
                "ifFalse t1 goto L1",
                "t2 = x - 1",
                "x = t2",
                "goto L2",
                "L1:",
                "t3 = x + 1",
                "x = t3",
                "L2:",
            ],
        )
        self.assertFalse(self.errors.has_errors())

    def test_array_literal_and_indexing(self) -> None:
        program = Program(
            declarations=[
                VarDecl(
                    var_type=TypeAnnotation(name="array"),
                    name="scores",
                    initializer=ArrayLiteral(
                        elements=[
                            Literal(value=10, literal_type="int"),
                            Literal(value=20, literal_type="int"),
                            Literal(value=30, literal_type="int"),
                        ]
                    ),
                ),
                VarDecl(
                    var_type=TypeAnnotation(name="int"),
                    name="first",
                    initializer=IndexAccess(
                        target=Identifier(name="scores"),
                        index=Literal(value=0, literal_type="int"),
                    ),
                ),
                AssignStmt(
                    target=IndexAccess(
                        target=Identifier(name="scores"),
                        index=Literal(value=1, literal_type="int"),
                    ),
                    value=BinaryOp(
                        left=Identifier(name="first"),
                        operator="+",
                        right=Literal(value=5, literal_type="int"),
                    ),
                ),
            ]
        )
        lines = [str(instr) for instr in self.gen.translate(program).code]
        self.assertEqual(
            lines,
            [
                "t0 = new_array 3",
                "t0[0] = 10",
                "t0[1] = 20",
                "t0[2] = 30",
                "scores = t0",
                "t1 = scores[0]",
                "first = t1",
                "t2 = first + 5",
                "scores[1] = t2",
            ],
        )

    def test_stack_ops_and_regular_method_distinction(self) -> None:
        program = Program(
            declarations=[
                VarDecl(var_type=TypeAnnotation(name="stack"), name="history"),
                ExprStmt(
                    expr=MethodCall(
                        obj=Identifier(name="history"),
                        method="push",
                        args=[Literal(value=42, literal_type="int")],
                    )
                ),
                VarDecl(
                    var_type=TypeAnnotation(name="int"),
                    name="last",
                    initializer=MethodCall(
                        obj=Identifier(name="history"),
                        method="pop",
                        args=[],
                    ),
                ),
                VarDecl(
                    var_type=TypeAnnotation(name="Widget"),
                    name="w",
                    initializer=NewExpr(class_name="Widget", args=[]),
                ),
                ExprStmt(
                    expr=MethodCall(
                        obj=Identifier(name="w"),
                        method="push",
                        args=[Literal(value=7, literal_type="int")],
                    )
                ),
            ]
        )
        lines = [str(instr) for instr in self.gen.translate(program).code]
        self.assertEqual(
            lines,
            [
                "push history, 42",
                "t0 = pop history",
                "last = t0",
                "t1 = new Widget",
                "w = t1",
                "param 7",
                "t2 = call w.push, 1",
            ],
        )

    def test_print_builtin(self) -> None:
        program = Program(
            declarations=[
                ExprStmt(
                    expr=FuncCall(
                        callee="print",
                        args=[Literal(value="hi", literal_type="string")],
                    )
                ),
                ExprStmt(
                    expr=FuncCall(
                        callee="print",
                        args=[
                            BinaryOp(
                                left=Literal(value=1, literal_type="int"),
                                operator="+",
                                right=Literal(value=2, literal_type="int"),
                            )
                        ],
                    )
                ),
            ]
        )
        lines = [str(instr) for instr in self.gen.translate(program).code]
        self.assertEqual(
            lines,
            [
                'print "hi"',
                "t0 = 1 + 2",
                "print t0",
            ],
        )

    def test_func_params_and_void_return(self) -> None:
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
                FuncDecl(
                    return_type=TypeAnnotation(name="void"),
                    name="greet",
                    params=[
                        Param(param_type=TypeAnnotation(name="string"), name="name"),
                    ],
                    body=[
                        ExprStmt(
                            expr=FuncCall(
                                callee="print",
                                args=[Identifier(name="name")],
                            )
                        )
                    ],
                ),
                FuncDecl(
                    return_type=TypeAnnotation(name="void"),
                    name="main",
                    params=[],
                    body=[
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
                        ExprStmt(
                            expr=FuncCall(
                                callee="greet",
                                args=[Literal(value="Zara", literal_type="string")],
                            )
                        ),
                    ],
                ),
            ]
        )
        lines = [str(instr) for instr in self.gen.translate(program).code]
        self.assertEqual(
            lines,
            [
                "call func_main, 0",
                "goto L0",
                "func_add:",
                "param_def a, 0",
                "param_def b, 1",
                "t0 = a + b",
                "return t0",
                "func_greet:",
                "param_def name, 0",
                "print name",
                "return",
                "func_main:",
                "param 4",
                "param 5",
                "t1 = call func_add, 2",
                "res = t1",
                'param "Zara"',
                "call func_greet, 1",
                "return",
                "L0:",
            ],
        )

    def test_class_inheritance_and_oop_lowering(self) -> None:
        vehicle = ClassDecl(
            name="Vehicle",
            fields=[
                VarDecl(var_type=TypeAnnotation(name="string"), name="brand"),
                VarDecl(var_type=TypeAnnotation(name="int"), name="speed"),
            ],
            methods=[
                FuncDecl(
                    return_type=TypeAnnotation(name="void"),
                    name="init",
                    params=[
                        Param(param_type=TypeAnnotation(name="string"), name="b"),
                        Param(param_type=TypeAnnotation(name="int"), name="s"),
                    ],
                    body=[
                        AssignStmt(
                            target=MemberAccess(obj=ThisExpr(), member="brand"),
                            value=Identifier(name="b"),
                        ),
                        AssignStmt(
                            target=MemberAccess(obj=ThisExpr(), member="speed"),
                            value=Identifier(name="s"),
                        ),
                    ],
                )
            ],
        )
        electric_car = ClassDecl(
            name="ElectricCar",
            parent="Vehicle",
            fields=[
                VarDecl(var_type=TypeAnnotation(name="int"), name="battery"),
            ],
            methods=[
                FuncDecl(
                    return_type=TypeAnnotation(name="void"),
                    name="setup",
                    params=[
                        Param(param_type=TypeAnnotation(name="string"), name="b"),
                        Param(param_type=TypeAnnotation(name="int"), name="s"),
                        Param(param_type=TypeAnnotation(name="int"), name="bat"),
                    ],
                    body=[
                        ExprStmt(
                            expr=MethodCall(
                                obj=ThisExpr(),
                                method="init",
                                args=[Identifier(name="b"), Identifier(name="s")],
                            )
                        ),
                        AssignStmt(
                            target=MemberAccess(obj=ThisExpr(), member="battery"),
                            value=Identifier(name="bat"),
                        ),
                    ],
                ),
                FuncDecl(
                    return_type=TypeAnnotation(name="void"),
                    name="accelerate",
                    params=[
                        Param(param_type=TypeAnnotation(name="int"), name="delta"),
                    ],
                    body=[
                        AssignStmt(
                            target=MemberAccess(obj=ThisExpr(), member="speed"),
                            value=BinaryOp(
                                left=MemberAccess(obj=ThisExpr(), member="speed"),
                                operator="+",
                                right=Identifier(name="delta"),
                            ),
                        )
                    ],
                ),
            ],
        )
        main_fn = FuncDecl(
            return_type=TypeAnnotation(name="void"),
            name="main",
            params=[],
            body=[
                VarDecl(
                    var_type=TypeAnnotation(name="ElectricCar"),
                    name="car",
                    initializer=NewExpr(class_name="ElectricCar", args=[]),
                ),
                ExprStmt(
                    expr=MethodCall(
                        obj=Identifier(name="car"),
                        method="setup",
                        args=[
                            Literal(value="Zara", literal_type="string"),
                            Literal(value=20, literal_type="int"),
                            Literal(value=100, literal_type="int"),
                        ],
                    )
                ),
                ExprStmt(
                    expr=MethodCall(
                        obj=Identifier(name="car"),
                        method="accelerate",
                        args=[Literal(value=10, literal_type="int")],
                    )
                ),
                ExprStmt(
                    expr=FuncCall(
                        callee="print",
                        args=[MemberAccess(obj=Identifier(name="car"), member="speed")],
                    )
                ),
            ],
        )
        program = Program(declarations=[vehicle, electric_car, main_fn])
        lines = [str(instr) for instr in self.gen.translate(program).code]
        self.assertEqual(
            lines,
            [
                "call func_main, 0",
                "goto L0",
                "method_Vehicle.init:",
                "param_def this, 0",
                "param_def b, 1",
                "param_def s, 2",
                "this.brand = b",
                "this.speed = s",
                "return",
                "method_ElectricCar.setup:",
                "param_def this, 0",
                "param_def b, 1",
                "param_def s, 2",
                "param_def bat, 3",
                "param b",
                "param s",
                "call this.init, 2",
                "this.battery = bat",
                "return",
                "method_ElectricCar.accelerate:",
                "param_def this, 0",
                "param_def delta, 1",
                "t0 = this.speed",
                "t1 = t0 + delta",
                "this.speed = t1",
                "return",
                "func_main:",
                "t2 = new ElectricCar",
                "car = t2",
                'param "Zara"',
                "param 20",
                "param 100",
                "call car.setup, 3",
                "param 10",
                "call car.accelerate, 1",
                "t3 = car.speed",
                "print t3",
                "return",
                "L0:",
            ],
        )

    def test_new_expr_with_constructor_args(self) -> None:
        decl = VarDecl(
            var_type=TypeAnnotation(name="Point"),
            name="p",
            initializer=NewExpr(
                class_name="Point",
                args=[
                    Literal(value=1, literal_type="int"),
                    Literal(value=2, literal_type="int"),
                ],
            ),
        )
        lines = [str(instr) for instr in self.gen.translate(decl).code]
        self.assertEqual(
            lines,
            [
                "param 1",
                "param 2",
                "t0 = new Point, 2",
                "p = t0",
            ],
        )

    def test_scope_isolation_and_error_reporting(self) -> None:
        scoped = Program(
            declarations=[
                IfStmt(
                    condition=BinaryOp(
                        left=Identifier(name="flag"),
                        operator="==",
                        right=Literal(value=1, literal_type="int"),
                    ),
                    then_branch=[
                        VarDecl(var_type=TypeAnnotation(name="stack"), name="s"),
                        ExprStmt(
                            expr=MethodCall(
                                obj=Identifier(name="s"),
                                method="push",
                                args=[Literal(value=1, literal_type="int")],
                            )
                        ),
                    ],
                ),
                ExprStmt(
                    expr=MethodCall(
                        obj=Identifier(name="s"),
                        method="push",
                        args=[Literal(value=2, literal_type="int")],
                    )
                ),
            ]
        )
        lines = [str(instr) for instr in self.gen.translate(scoped).code]
        self.assertEqual(
            lines,
            [
                "t0 = flag == 1",
                "ifFalse t0 goto L0",
                "push s, 1",
                "L0:",
                "param 2",
                "t1 = call s.push, 1",
            ],
        )

        invalid_calls = Program(
            declarations=[
                ExprStmt(
                    expr=FuncCall(
                        callee="print",
                        args=[
                            Literal(value=1, literal_type="int"),
                            Literal(value=2, literal_type="int"),
                        ],
                        line=2,
                    )
                ),
                VarDecl(var_type=TypeAnnotation(name="stack"), name="st"),
                ExprStmt(
                    expr=MethodCall(
                        obj=Identifier(name="st"),
                        method="push",
                        args=[
                            Literal(value=1, literal_type="int"),
                            Literal(value=2, literal_type="int"),
                        ],
                        line=3,
                    )
                ),
                ExprStmt(
                    expr=MethodCall(
                        obj=Identifier(name="st"),
                        method="pop",
                        args=[Literal(value=1, literal_type="int")],
                        line=4,
                    )
                ),
            ]
        )
        err_handler = ErrorHandler()
        generate_tac(invalid_calls, err_handler)
        self.assertEqual(len(err_handler.get_by_phase(ErrorPhase.CODEGEN)), 3)

    def test_for_loop_scoping_and_pipeline_entry(self) -> None:
        program = Program(
            declarations=[
                ForStmt(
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
                        VarDecl(var_type=TypeAnnotation(name="stack"), name="s"),
                        ExprStmt(
                            expr=MethodCall(
                                obj=Identifier(name="s"),
                                method="push",
                                args=[Identifier(name="i")],
                            )
                        ),
                    ],
                ),
                ExprStmt(
                    expr=MethodCall(
                        obj=Identifier(name="s"),
                        method="push",
                        args=[Literal(value=9, literal_type="int")],
                    )
                ),
            ]
        )
        tac = generate_tac(program, self.errors)
        self.assertTrue(all(isinstance(instr, TACInstruction) for instr in tac))
        self.assertEqual(
            [str(instr) for instr in tac],
            [
                "i = 0",
                "L0:",
                "t0 = i < 3",
                "ifFalse t0 goto L1",
                "push s, i",
                "t1 = i + 1",
                "i = t1",
                "goto L0",
                "L1:",
                "param 9",
                "t2 = call s.push, 1",
            ],
        )
        self.assertFalse(self.errors.has_errors())

    def test_do_while_lowering_and_scoping(self) -> None:
        program = Program(
            declarations=[
                DoWhileStmt(
                    body=[
                        VarDecl(var_type=TypeAnnotation(name="stack"), name="s"),
                        ExprStmt(
                            expr=MethodCall(
                                obj=Identifier(name="s"),
                                method="push",
                                args=[Literal(value=1, literal_type="int")],
                            )
                        ),
                        AssignStmt(
                            target=Identifier(name="i"),
                            value=BinaryOp(
                                left=Identifier(name="i"),
                                operator="+",
                                right=Literal(value=1, literal_type="int"),
                            ),
                        ),
                    ],
                    condition=BinaryOp(
                        left=MethodCall(
                            obj=Identifier(name="s"),
                            method="pop",
                            args=[],
                        ),
                        operator="<",
                        right=Literal(value=3, literal_type="int"),
                    ),
                ),
                ExprStmt(
                    expr=MethodCall(
                        obj=Identifier(name="s"),
                        method="push",
                        args=[Literal(value=9, literal_type="int")],
                    )
                ),
            ]
        )
        lines = [str(instr) for instr in self.gen.translate(program).code]
        self.assertEqual(
            lines,
            [
                "L0:",
                "push s, 1",
                "t0 = i + 1",
                "i = t0",
                "t1 = call s.pop, 0",
                "t2 = t1 < 3",
                "ifFalse t2 goto L1",
                "goto L0",
                "L1:",
                "param 9",
                "t3 = call s.push, 1",
            ],
        )
        self.assertFalse(self.errors.has_errors())
        
    def test_receiver_type_from_call_results(self) -> None:
        program = Program(
            declarations=[
                ClassDecl(
                    name="Car",
                    fields=[
                        VarDecl(var_type=TypeAnnotation(name="stack"), name="log"),
                    ],
                    methods=[
                        FuncDecl(
                            return_type=TypeAnnotation(name="void"),
                            name="status",
                            params=[],
                            body=[],
                        ),
                    ],
                ),
                FuncDecl(
                    return_type=TypeAnnotation(name="stack"),
                    name="makeStack",
                    params=[],
                    body=[
                        VarDecl(var_type=TypeAnnotation(name="stack"), name="tmp"),
                        ReturnStmt(value=Identifier(name="tmp")),
                    ],
                ),
                FuncDecl(
                    return_type=TypeAnnotation(name="Car"),
                    name="makeCar",
                    params=[],
                    body=[
                        ReturnStmt(value=NewExpr(class_name="Car", args=[])),
                    ],
                ),
                FuncDecl(
                    return_type=TypeAnnotation(name="void"),
                    name="main",
                    params=[],
                    body=[
                        ExprStmt(
                            expr=MethodCall(
                                obj=FuncCall(callee="makeStack", args=[]),
                                method="push",
                                args=[Literal(value=1, literal_type="int")],
                            )
                        ),
                        ExprStmt(
                            expr=MethodCall(
                                obj=FuncCall(callee="makeCar", args=[]),
                                method="status",
                                args=[],
                            )
                        ),
                        ExprStmt(
                            expr=MethodCall(
                                obj=MemberAccess(
                                    obj=FuncCall(callee="makeCar", args=[]),
                                    member="log",
                                ),
                                method="push",
                                args=[Literal(value=2, literal_type="int")],
                            )
                        ),
                    ],
                ),
            ]
        )
        lines = [str(instr) for instr in self.gen.translate(program).code]
        self.assertEqual(
            lines,
            [
                "call func_main, 0",
                "goto L0",
                "method_Car.status:",
                "param_def this, 0",
                "return",
                "func_makeStack:",
                "return tmp",
                "func_makeCar:",
                "t0 = new Car",
                "return t0",
                "func_main:",
                "t1 = call func_makeStack, 0",
                "push t1, 1",
                "t2 = call func_makeCar, 0",
                "call t2.status, 0",
                "t3 = call func_makeCar, 0",
                "t4 = t3.log",
                "push t4, 2",
                "return",
                "L0:",
            ],
        )
        self.assertFalse(self.errors.has_errors())

    def test_function_and_method_labels_do_not_collide(self) -> None:
        program = Program(
            declarations=[
                FuncDecl(
                    return_type=TypeAnnotation(name="void"),
                    name="A_b",
                    params=[],
                    body=[],
                ),
                ClassDecl(
                    name="A",
                    fields=[],
                    methods=[
                        FuncDecl(
                            return_type=TypeAnnotation(name="void"),
                            name="b",
                            params=[],
                            body=[],
                        ),
                        FuncDecl(
                            return_type=TypeAnnotation(name="void"),
                            name="b_c",
                            params=[],
                            body=[],
                        ),
                    ],
                ),
                ClassDecl(
                    name="A_b",
                    fields=[],
                    methods=[
                        FuncDecl(
                            return_type=TypeAnnotation(name="void"),
                            name="c",
                            params=[],
                            body=[],
                        ),
                    ],
                ),
            ]
        )
        labels = [
            instr.result
            for instr in self.gen.translate(program).code
            if instr.op == TACOp.LABEL and instr.result != "L0"
        ]
        self.assertEqual(
            labels,
            ["func_A_b", "method_A.b", "method_A.b_c", "method_A_b.c"],
        )
        self.assertEqual(len(labels), len(set(labels)))
        self.assertFalse(self.errors.has_errors())
        
if __name__ == "__main__":
    unittest.main()