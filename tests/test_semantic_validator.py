
import unittest

from common.ast_nodes import (
    ClassDecl,
    FuncDecl,
    NewExpr,
    Param,
    TypeAnnotation,
    VarDecl,
)

from oop.class_manager import ClassManager
from oop.semantic_validator import OOPSemanticValidator


class TestOOPSemanticValidator(unittest.TestCase):

    def setUp(self):
        self.class_manager = ClassManager()
        self.validator = OOPSemanticValidator(
            self.class_manager
        )

    def make_method(self, name, return_type="void", params=None):
        return FuncDecl(
            return_type=TypeAnnotation(name=return_type),
            name=name,
            params=params or [],
            body=[]
        )

    def make_field(self, name, field_type="int"):
        return VarDecl(
            var_type=TypeAnnotation(name=field_type),
            name=name
        )

    def test_valid_class(self):
        student = ClassDecl(
            name="Student",
            fields=[self.make_field("age")],
            methods=[self.make_method("study")]
        )

        self.class_manager.register_class(student)

        self.validator.validate()

    def test_unknown_parent(self):
        student = ClassDecl(
            name="Student",
            parent="Person"
        )

        self.class_manager.register_class(student)

        with self.assertRaises(ValueError):
            self.validator.validate()

    def test_duplicate_field(self):
        student = ClassDecl(
            name="Student",
            fields=[
                self.make_field("age"),
                self.make_field("age")
            ]
        )

        self.class_manager.register_class(student)

        with self.assertRaises(ValueError):
            self.validator.validate()

    def test_duplicate_method(self):
        student = ClassDecl(
            name="Student",
            methods=[
                self.make_method("study"),
                self.make_method("study")
            ]
        )

        self.class_manager.register_class(student)

        with self.assertRaises(ValueError):
            self.validator.validate()

    def test_valid_method_override(self):
        parent = ClassDecl(
            name="Person",
            methods=[self.make_method("greet")]
        )

        child = ClassDecl(
            name="Student",
            parent="Person",
            methods=[self.make_method("greet")]
        )

        self.class_manager.register_class(parent)
        self.class_manager.register_class(child)

        self.validator.validate()

    def test_invalid_method_override(self):
        parent = ClassDecl(
            name="Person",
            methods=[self.make_method("greet", "void")]
        )

        child = ClassDecl(
            name="Student",
            parent="Person",
            methods=[self.make_method("greet", "int")]
        )

        self.class_manager.register_class(parent)
        self.class_manager.register_class(child)

        with self.assertRaises(ValueError):
            self.validator.validate()

    def test_valid_object_creation(self):
        student = ClassDecl(name="Student")
        self.class_manager.register_class(student)

        expression = NewExpr(class_name="Student")

        self.validator.validate_object_creation(expression)

    def test_invalid_object_creation(self):
        expression = NewExpr(class_name="Teacher")

        with self.assertRaises(ValueError):
            self.validator.validate_object_creation(expression)

    def test_valid_field_access(self):
        student = ClassDecl(
            name="Student",
            fields=[self.make_field("age")]
        )

        self.class_manager.register_class(student)

        self.validator.validate_field_access(
            "Student",
            "age"
        )

    def test_invalid_field_access(self):
        student = ClassDecl(name="Student")
        self.class_manager.register_class(student)

        with self.assertRaises(ValueError):
            self.validator.validate_field_access(
                "Student",
                "height"
            )

    def test_valid_method_call(self):
        student = ClassDecl(
            name="Student",
            methods=[
                self.make_method(
                    "study",
                    params=[
                        Param(
                            param_type=TypeAnnotation(name="int"),
                            name="hours"
                        )
                    ]
                )
            ]
        )

        self.class_manager.register_class(student)

        self.validator.validate_method_call(
            "Student",
            "study",
            1
        )

    def test_invalid_method_call(self):
        student = ClassDecl(
            name="Student",
            methods=[self.make_method("study")]
        )

        self.class_manager.register_class(student)

        with self.assertRaises(ValueError):
            self.validator.validate_method_call(
                "Student",
                "study",
                1
            )


if __name__ == "__main__":
    unittest.main()
