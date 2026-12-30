
import unittest

from common.ast_nodes import (
    ClassDecl,
    FuncDecl,
    TypeAnnotation,
    VarDecl,
)

from oop.class_manager import ClassManager
from oop.object_manager import ObjectManager
from oop.method_dispatcher import MethodDispatcher
from oop.semantic_validator import OOPSemanticValidator


class TestOOPIntegration(unittest.TestCase):

    def setUp(self):
        # Create the class manager.
        self.class_manager = ClassManager()

        # Define the Person class.
        self.person_greet = FuncDecl(
            return_type=TypeAnnotation(name="void"),
            name="greet",
            params=[],
            body=[]
        )

        person = ClassDecl(
            name="Person",
            fields=[
                VarDecl(
                    var_type=TypeAnnotation(name="string"),
                    name="name"
                )
            ],
            methods=[self.person_greet]
        )

        # Define the Student class.
        self.student_greet = FuncDecl(
            return_type=TypeAnnotation(name="void"),
            name="greet",
            params=[],
            body=[]
        )

        student = ClassDecl(
            name="Student",
            parent="Person",
            fields=[
                VarDecl(
                    var_type=TypeAnnotation(name="int"),
                    name="age"
                )
            ],
            methods=[self.student_greet]
        )

        # Register both classes.
        self.class_manager.register_class(person)
        self.class_manager.register_class(student)

        # Create the other OOP components.
        self.object_manager = ObjectManager(
            self.class_manager
        )

        self.method_dispatcher = MethodDispatcher(
            self.class_manager,
            self.object_manager
        )

        self.validator = OOPSemanticValidator(
            self.class_manager
        )

    def test_complete_oop_workflow(self):
        # Step 1: Validate the class definitions.
        self.validator.validate()

        # Step 2: Create a Student object.
        student_object = self.object_manager.create_object(
            "Student"
        )

        # Step 3: Set the inherited field.
        self.object_manager.set_field(
            student_object.object_id,
            "name",
            "Alex"
        )

        # Step 4: Set the Student's own field.
        self.object_manager.set_field(
            student_object.object_id,
            "age",
            20
        )

        # Step 5: Retrieve and check the field values.
        self.assertEqual(
            self.object_manager.get_field(
                student_object.object_id,
                "name"
            ),
            "Alex"
        )

        self.assertEqual(
            self.object_manager.get_field(
                student_object.object_id,
                "age"
            ),
            20
        )

        # Step 6: Resolve the greet method.
        selected_method = self.method_dispatcher.resolve_method(
            student_object.object_id,
            "greet"
        )

        # The Student method should override Person's method.
        self.assertIs(
            selected_method,
            self.student_greet
        )

    def test_inherited_method_workflow(self):
        # Create another child class without overriding greet.
        teacher = ClassDecl(
            name="Teacher",
            parent="Person",
            fields=[],
            methods=[]
        )

        self.class_manager.register_class(teacher)

        # Create a Teacher object.
        teacher_object = self.object_manager.create_object(
            "Teacher"
        )

        # Resolve greet.
        selected_method = self.method_dispatcher.resolve_method(
            teacher_object.object_id,
            "greet"
        )

        # The inherited Person method should be selected.
        self.assertIs(
            selected_method,
            self.person_greet
        )


if __name__ == "__main__":
    unittest.main()
