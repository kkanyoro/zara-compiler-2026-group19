
from dataclasses import dataclass, field
from typing import Any

from common.ast_nodes import ClassDecl
from oop.class_manager import ClassManager


@dataclass
class ObjectInstance:
    """Represents an object created from a class."""

    object_id: int
    class_name: str
    fields: dict[str, Any] = field(default_factory=dict)


class ObjectManager:
    """Manages object creation and object field values."""

    def __init__(self, class_manager: ClassManager):
        self.class_manager = class_manager

        # Stores all created objects.
        self.objects: dict[int, ObjectInstance] = {}

        # Generates unique IDs for objects.
        self.next_object_id = 1

    def create_object(self, class_name: str) -> ObjectInstance:
        """Create an object from a registered class."""

        # Check whether the class exists.
        class_decl = self.class_manager.get_class(class_name)

        # Collect fields from the class and its parents.
        object_fields = {}
        self._collect_fields(class_name, object_fields)

        # Create a unique object.
        obj = ObjectInstance(
            object_id=self.next_object_id,
            class_name=class_name,
            fields=object_fields
        )

        # Store the object.
        self.objects[self.next_object_id] = obj

        self.next_object_id += 1

        return obj

    def _collect_fields(
        self,
        class_name: str,
        object_fields: dict[str, Any]
    ) -> None:
        """Collect fields from a class and its parent classes."""

        class_decl = self.class_manager.get_class(class_name)

        # Collect inherited fields first.
        if class_decl.parent is not None:
            self._collect_fields(
                class_decl.parent,
                object_fields
            )

        # Add fields declared in the current class.
        for field_decl in class_decl.fields:
            object_fields[field_decl.name] = None

    def get_object(self, object_id: int) -> ObjectInstance:
        """Retrieve an object using its ID."""

        if object_id not in self.objects:
            raise ValueError(
                f"Object with ID {object_id} does not exist."
            )

        return self.objects[object_id]

    def get_field(
        self,
        object_id: int,
        field_name: str
    ) -> Any:
        """Retrieve an object's field value."""

        obj = self.get_object(object_id)

        if field_name not in obj.fields:
            raise ValueError(
                f"Field '{field_name}' does not exist "
                f"in class '{obj.class_name}'."
            )

        return obj.fields[field_name]

    def set_field(
        self,
        object_id: int,
        field_name: str,
        value: Any
    ) -> None:
        """Update an object's field value."""

        obj = self.get_object(object_id)

        if field_name not in obj.fields:
            raise ValueError(
                f"Field '{field_name}' does not exist "
                f"in class '{obj.class_name}'."
            )

        obj.fields[field_name] = value

    def delete_object(self, object_id: int) -> None:
        """Remove an object from the manager."""

        if object_id not in self.objects:
            raise ValueError(
                f"Object with ID {object_id} does not exist."
            )

        del self.objects[object_id]
