
import unittest

from common.ast_nodes import ClassDecl, VarDecl, TypeAnnotation
from oop.class_manager import ClassManager
from oop.object_manager import ObjectManager


class TestObjectManager(unittest.TestCase):

    def setUp(self):
        self.class_manager = ClassManager()

        person = ClassDecl(
            name="Person",
            fields=[
                VarDecl(
                    var_type=TypeAnnotation(name="string"),
                    name="name"
                )
            ]
        )

        student = ClassDecl(
            name="Student",
            parent="Person",
            fields=[
                VarDecl(
                    var_type=TypeAnnotation(name="int"),
                    name="age"
                )
            ]
        )

        self.class_manager.register_class(person)
        self.class_manager.register_class(student)

        self.object_manager = ObjectManager(self.class_manager)

    def test_create_object(self):
        student = self.object_manager.create_object("Student")

        self.assertEqual(student.class_name, "Student")
        self.assertIn("name", student.fields)
        self.assertIn("age", student.fields)

    def test_set_and_get_field(self):
        student = self.object_manager.create_object("Student")

        self.object_manager.set_field(
            student.object_id, "age", 22
        )

        result = self.object_manager.get_field(
            student.object_id, "age"
        )

        self.assertEqual(result, 22)

    def test_objects_have_independent_fields(self):
        student1 = self.object_manager.create_object("Student")
        student2 = self.object_manager.create_object("Student")

        self.object_manager.set_field(
            student1.object_id, "age", 22
        )

        self.assertIsNone(
            self.object_manager.get_field(student2.object_id, "age")
        )

    def test_invalid_class(self):
        with self.assertRaises(ValueError):
            self.object_manager.create_object("Teacher")

    def test_invalid_field(self):
        student = self.object_manager.create_object("Student")

        with self.assertRaises(ValueError):
            self.object_manager.set_field(
                student.object_id, "salary", 5000
            )

    def test_delete_object(self):
        student = self.object_manager.create_object("Student")

        self.object_manager.delete_object(student.object_id)

        with self.assertRaises(ValueError):
            self.object_manager.get_object(student.object_id)


if __name__ == "__main__":
    unittest.main()
