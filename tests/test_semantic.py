
import unittest

from common.ast_nodes import (
    Program,
    TypeAnnotation,
    VarDecl,
    Literal,
    Identifier,
    AssignStmt,
    FuncDecl,
    Param,
    ReturnStmt,
    FuncCall,
    ArrayLiteral,
    ExprStmt,
    MethodCall,
    IfStmt,
    ClassDecl,
    NewExpr,
)

from common.error_handler import ErrorHandler
from semantic.analyzer import analyze


class SemanticAnalyzerTests(unittest.TestCase):

    def setUp(self):
        self.errors = ErrorHandler()

    def run_analysis(self, program):
        analyze(program, self.errors)
        return self.errors.has_errors()

    # ----------------------------------
    # ORIGINAL 16 SEMANTIC TESTS
    # ----------------------------------

    def test_valid_integer_variable(self):
        program = Program(declarations=[
            VarDecl(
                var_type=TypeAnnotation(name="int"),
                name="age",
                initializer=Literal(value=20, literal_type="int")
            )
        ])

        self.assertFalse(self.run_analysis(program))

    def test_incompatible_assignment(self):
        program = Program(declarations=[
            VarDecl(
                var_type=TypeAnnotation(name="int"),
                name="age",
                initializer=Literal(value=20, literal_type="int")
            ),
            AssignStmt(
                target=Identifier(name="age"),
                value=Literal(value="hello", literal_type="string")
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_undeclared_variable(self):
        program = Program(declarations=[
            ExprStmt(expr=Identifier(name="unknown"))
        ])

        self.assertTrue(self.run_analysis(program))

    def test_parent_scope_variable_accessible(self):
        program = Program(declarations=[
            VarDecl(
                var_type=TypeAnnotation(name="int"),
                name="number",
                initializer=Literal(value=10, literal_type="int")
            ),
            FuncDecl(
                return_type=TypeAnnotation(name="void"),
                name="display",
                body=[
                    ExprStmt(expr=Identifier(name="number"))
                ]
            )
        ])

        self.assertFalse(self.run_analysis(program))

    def test_variable_outside_scope(self):
        program = Program(declarations=[
            IfStmt(
                condition=Literal(value=1, literal_type="int"),
                then_branch=[
                    VarDecl(
                        var_type=TypeAnnotation(name="int"),
                        name="temporary",
                        initializer=Literal(value=5, literal_type="int")
                    )
                ]
            ),
            ExprStmt(expr=Identifier(name="temporary"))
        ])

        self.assertTrue(self.run_analysis(program))

    def test_valid_integer_array(self):
        program = Program(declarations=[
            VarDecl(
                var_type=TypeAnnotation(name="array"),
                name="numbers",
                initializer=ArrayLiteral(elements=[
                    Literal(value=1, literal_type="int"),
                    Literal(value=2, literal_type="int"),
                    Literal(value=3, literal_type="int")
                ])
            )
        ])

        self.assertFalse(self.run_analysis(program))

    def test_mixed_type_array(self):
        program = Program(declarations=[
            VarDecl(
                var_type=TypeAnnotation(name="array"),
                name="numbers",
                initializer=ArrayLiteral(elements=[
                    Literal(value=1, literal_type="int"),
                    Literal(value="hello", literal_type="string")
                ])
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_valid_stack(self):
        program = Program(declarations=[
            VarDecl(
                var_type=TypeAnnotation(name="stack"),
                name="history"
            ),
            ExprStmt(
                expr=MethodCall(
                    obj=Identifier(name="history"),
                    method="push",
                    args=[
                        Literal(value=10, literal_type="int")
                    ]
                )
            ),
            ExprStmt(
                expr=MethodCall(
                    obj=Identifier(name="history"),
                    method="pop",
                    args=[]
                )
            )
        ])

        self.assertFalse(self.run_analysis(program))

    def test_mixed_type_stack(self):
        program = Program(declarations=[
            VarDecl(
                var_type=TypeAnnotation(name="stack"),
                name="history"
            ),
            ExprStmt(
                expr=MethodCall(
                    obj=Identifier(name="history"),
                    method="push",
                    args=[
                        Literal(value=10, literal_type="int")
                    ]
                )
            ),
            ExprStmt(
                expr=MethodCall(
                    obj=Identifier(name="history"),
                    method="push",
                    args=[
                        Literal(value="hello", literal_type="string")
                    ]
                )
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_undefined_function(self):
        program = Program(declarations=[
            ExprStmt(
                expr=FuncCall(
                    callee="unknownFunction",
                    args=[]
                )
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_wrong_function_argument_count(self):
        program = Program(declarations=[
            FuncDecl(
                return_type=TypeAnnotation(name="void"),
                name="greet",
                params=[
                    Param(
                        param_type=TypeAnnotation(name="string"),
                        name="name"
                    )
                ],
                body=[]
            ),
            ExprStmt(
                expr=FuncCall(
                    callee="greet",
                    args=[]
                )
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_wrong_function_argument_type(self):
        program = Program(declarations=[
            FuncDecl(
                return_type=TypeAnnotation(name="void"),
                name="greet",
                params=[
                    Param(
                        param_type=TypeAnnotation(name="string"),
                        name="name"
                    )
                ],
                body=[]
            ),
            ExprStmt(
                expr=FuncCall(
                    callee="greet",
                    args=[
                        Literal(value=10, literal_type="int")
                    ]
                )
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_wrong_function_return_type(self):
        program = Program(declarations=[
            FuncDecl(
                return_type=TypeAnnotation(name="int"),
                name="getAge",
                body=[
                    ReturnStmt(
                        value=Literal(
                            value="twenty",
                            literal_type="string"
                        )
                    )
                ]
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_valid_method_call(self):
        program = Program(declarations=[
            ClassDecl(
                name="Person",
                methods=[
                    FuncDecl(
                        return_type=TypeAnnotation(name="void"),
                        name="greet",
                        body=[]
                    )
                ]
            ),
            VarDecl(
                var_type=TypeAnnotation(name="Person"),
                name="person",
                initializer=NewExpr(class_name="Person")
            ),
            ExprStmt(
                expr=MethodCall(
                    obj=Identifier(name="person"),
                    method="greet",
                    args=[]
                )
            )
        ])

        self.assertFalse(self.run_analysis(program))

    def test_undefined_method(self):
        program = Program(declarations=[
            ClassDecl(name="Person"),
            VarDecl(
                var_type=TypeAnnotation(name="Person"),
                name="person",
                initializer=NewExpr(class_name="Person")
            ),
            ExprStmt(
                expr=MethodCall(
                    obj=Identifier(name="person"),
                    method="unknownMethod",
                    args=[]
                )
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_wrong_method_argument_type(self):
        program = Program(declarations=[
            ClassDecl(
                name="Person",
                methods=[
                    FuncDecl(
                        return_type=TypeAnnotation(name="void"),
                        name="setAge",
                        params=[
                            Param(
                                param_type=TypeAnnotation(name="int"),
                                name="age"
                            )
                        ],
                        body=[]
                    )
                ]
            ),
            VarDecl(
                var_type=TypeAnnotation(name="Person"),
                name="person",
                initializer=NewExpr(class_name="Person")
            ),
            ExprStmt(
                expr=MethodCall(
                    obj=Identifier(name="person"),
                    method="setAge",
                    args=[
                        Literal(value="twenty", literal_type="string")
                    ]
                )
            )
        ])

        self.assertTrue(self.run_analysis(program))

    # ----------------------------------
    # ADDITIONAL 10 SEMANTIC TESTS
    # ----------------------------------

    def test_duplicate_variable(self):
        program = Program(declarations=[
            VarDecl(
                var_type=TypeAnnotation(name="int"),
                name="age",
                initializer=Literal(value=20, literal_type="int")
            ),
            VarDecl(
                var_type=TypeAnnotation(name="int"),
                name="age",
                initializer=Literal(value=30, literal_type="int")
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_duplicate_function(self):
        program = Program(declarations=[
            FuncDecl(
                return_type=TypeAnnotation(name="void"),
                name="greet",
                body=[]
            ),
            FuncDecl(
                return_type=TypeAnnotation(name="void"),
                name="greet",
                body=[]
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_duplicate_class(self):
        program = Program(declarations=[
            ClassDecl(name="Person"),
            ClassDecl(name="Person")
        ])

        self.assertTrue(self.run_analysis(program))

    def test_duplicate_method(self):
        program = Program(declarations=[
            ClassDecl(
                name="Person",
                methods=[
                    FuncDecl(
                        return_type=TypeAnnotation(name="void"),
                        name="greet",
                        body=[]
                    ),
                    FuncDecl(
                        return_type=TypeAnnotation(name="void"),
                        name="greet",
                        body=[]
                    )
                ]
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_undefined_parent_class(self):
        program = Program(declarations=[
            ClassDecl(
                name="Student",
                parent="UnknownPerson"
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_class_inherits_from_itself(self):
        program = Program(declarations=[
            ClassDecl(
                name="Person",
                parent="Person"
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_inheritance_cycle(self):
        program = Program(declarations=[
            ClassDecl(
                name="Person",
                parent="Student"
            ),
            ClassDecl(
                name="Student",
                parent="Person"
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_undefined_class_field_type(self):
        program = Program(declarations=[
            ClassDecl(
                name="Person",
                fields=[
                    VarDecl(
                        var_type=TypeAnnotation(name="UnknownType"),
                        name="address"
                    )
                ]
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_undefined_parameter_type(self):
        program = Program(declarations=[
            FuncDecl(
                return_type=TypeAnnotation(name="void"),
                name="process",
                params=[
                    Param(
                        param_type=TypeAnnotation(name="UnknownType"),
                        name="value"
                    )
                ],
                body=[]
            )
        ])

        self.assertTrue(self.run_analysis(program))

    def test_valid_class_field_type(self):
        program = Program(declarations=[
            ClassDecl(name="Address"),
            ClassDecl(
                name="Person",
                fields=[
                    VarDecl(
                        var_type=TypeAnnotation(name="Address"),
                        name="address"
                    )
                ]
            )
        ])

        self.assertFalse(self.run_analysis(program))


if __name__ == "__main__":
    unittest.main()
