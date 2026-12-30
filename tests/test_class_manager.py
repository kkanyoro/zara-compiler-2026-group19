
import unittest

from common.ast_nodes import (
    ClassDecl,
    VarDecl,
    FuncDecl,
    TypeAnnotation
)
from oop.class_manager import ClassManager


class TestClassManager(unittest.TestCase):

    def setUp(self):
        self.manager = ClassManager()

    def test_register_class(self):
        person = ClassDecl(name="Person")

        self.manager.register_class(person)

        self.assertTrue(self.manager.has_class("Person"))

    def test_duplicate_class(self):
        person = ClassDecl(name="Person")

        self.manager.register_class(person)

        with self.assertRaises(ValueError):
            self.manager.register_class(person)

    def test_get_parent(self):
        person = ClassDecl(name="Person")
        student = ClassDecl(name="Student", parent="Person")

        self.manager.register_class(person)
        self.manager.register_class(student)

        self.assertEqual(
            self.manager.get_parent("Student"),
            "Person"
        )

    def test_inherited_field(self):
        age = VarDecl(
            var_type=TypeAnnotation(name="int"),
            name="age"
        )

        person = ClassDecl(
            name="Person",
            fields=[age]
        )

        student = ClassDecl(
            name="Student",
            parent="Person"
        )

        self.manager.register_class(person)
        self.manager.register_class(student)

        result = self.manager.get_field("Student", "age")

        self.assertIsNotNone(result)
        self.assertEqual(result.name, "age")

    def test_inherited_method(self):
        greet = FuncDecl(
            return_type=TypeAnnotation(name="void"),
            name="greet"
        )

        person = ClassDecl(
            name="Person",
            methods=[greet]
        )

        student = ClassDecl(
            name="Student",
            parent="Person"
        )

        self.manager.register_class(person)
        self.manager.register_class(student)

        result = self.manager.get_method("Student", "greet")

        self.assertIsNotNone(result)
        self.assertEqual(result.name, "greet")

    def test_missing_parent(self):
        student = ClassDecl(
            name="Student",
            parent="Person"
        )

        self.manager.register_class(student)

        with self.assertRaises(ValueError):
            self.manager.validate_inheritance()

    def test_circular_inheritance(self):
        class_a = ClassDecl(name="A", parent="B")
        class_b = ClassDecl(name="B", parent="A")

        self.manager.register_class(class_a)
        self.manager.register_class(class_b)

        with self.assertRaises(ValueError):
            self.manager.validate_inheritance()


if __name__ == "__main__":
    unittest.main()
