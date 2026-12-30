import unittest

from common.ast_nodes import ClassDecl, FuncDecl, TypeAnnotation
from oop.class_manager import ClassManager
from oop.object_manager import ObjectManager
from oop.method_dispatcher import MethodDispatcher


class TestMethodDispatcher(unittest.TestCase):

    def setUp(self):
        self.class_manager = ClassManager()

        # Define the method in the parent class.
        self.parent_method = FuncDecl(
            return_type=TypeAnnotation(name="void"),
            name="greet",
            params=[],
            body=[]
        )

        self.parent_class = ClassDecl(
            name="Person",
            fields=[],
            methods=[self.parent_method]
        )

        # Define an overriding method in the child class.
        self.child_method = FuncDecl(
            return_type=TypeAnnotation(name="void"),
            name="greet",
            params=[],
            body=[]
        )

        self.child_class = ClassDecl(
            name="Student",
            parent="Person",
            fields=[],
            methods=[self.child_method]
        )

        # Register both classes.
        self.class_manager.register_class(self.parent_class)
        self.class_manager.register_class(self.child_class)

        self.object_manager = ObjectManager(self.class_manager)

        self.dispatcher = MethodDispatcher(
            self.class_manager,
            self.object_manager
        )

    def test_child_method_overrides_parent(self):
        """The child's method should be selected when overridden."""

        student = self.object_manager.create_object("Student")

        method = self.dispatcher.resolve_method(
            student.object_id,
            "greet"
        )

        self.assertIs(method, self.child_method)

    def test_inherited_method(self):
        """The parent's method should be selected if not overridden."""

        # Create another child class without overriding greet.
        teacher_class = ClassDecl(
            name="Teacher",
            parent="Person",
            fields=[],
            methods=[]
        )

        self.class_manager.register_class(teacher_class)

        teacher = self.object_manager.create_object("Teacher")

        method = self.dispatcher.resolve_method(
            teacher.object_id,
            "greet"
        )

        self.assertIs(method, self.parent_method)

    def test_missing_method(self):
        """An error should occur when the method does not exist."""

        student = self.object_manager.create_object("Student")

        with self.assertRaises(ValueError):
            self.dispatcher.resolve_method(
                student.object_id,
                "study"
            )

    def test_invalid_object_id(self):
        """An error should occur for an unknown object ID."""

        with self.assertRaises(ValueError):
            self.dispatcher.resolve_method(
                999,
                "greet"
            )


if __name__ == "__main__":
    unittest.main()