
from common.ast_nodes import ClassDecl


class ClassManager:
    def __init__(self):
        # Stores all registered classes.
        self.classes: dict[str, ClassDecl] = {}

    def register_class(self, class_decl: ClassDecl) -> None:
        """Register a new class."""

        class_name = class_decl.name

        if class_name in self.classes:
            raise ValueError(
                f"Class '{class_name}' has already been declared."
            )

        self.classes[class_name] = class_decl

    def has_class(self, class_name: str) -> bool:
        """Check whether a class exists."""

        return class_name in self.classes

    def get_class(self, class_name: str) -> ClassDecl:
        """Retrieve a class definition."""

        if class_name not in self.classes:
            raise ValueError(
                f"Class '{class_name}' has not been declared."
            )

        return self.classes[class_name]

    def get_parent(self, class_name: str) -> str | None:
        """Get the name of a class's parent."""

        class_decl = self.get_class(class_name)

        return class_decl.parent

    def get_field(self, class_name: str, field_name: str):
        """Find a field in a class or its parent classes."""

        current_class = self.get_class(class_name)
        visited = set()

        while current_class is not None:
            if current_class.name in visited:
                raise ValueError("Circular inheritance detected.")

            visited.add(current_class.name)

            # Search fields in the current class.
            for field in current_class.fields:
                if field.name == field_name:
                    return field

            # Move to the parent class.
            if current_class.parent is None:
                break

            current_class = self.get_class(current_class.parent)

        return None

    def get_method(self, class_name: str, method_name: str):
        """Find a method in a class or its parent classes."""

        current_class = self.get_class(class_name)
        visited = set()

        while current_class is not None:
            if current_class.name in visited:
                raise ValueError("Circular inheritance detected.")

            visited.add(current_class.name)

            # Search methods in the current class.
            for method in current_class.methods:
                if method.name == method_name:
                    return method

            # Move to the parent class.
            if current_class.parent is None:
                break

            current_class = self.get_class(current_class.parent)

        return None

    def validate_inheritance(self) -> None:
        """Validate parent classes and detect inheritance cycles."""

        for class_name, class_decl in self.classes.items():

            parent_name = class_decl.parent

            # Check whether the parent exists.
            if parent_name is not None and parent_name not in self.classes:
                raise ValueError(
                    f"Parent class '{parent_name}' of "
                    f"'{class_name}' does not exist."
                )

            # A class cannot inherit from itself.
            if parent_name == class_name:
                raise ValueError(
                    f"Class '{class_name}' cannot inherit from itself."
                )

            # Detect circular inheritance.
            visited = set()
            current_name = class_name

            while current_name is not None:

                if current_name in visited:
                    raise ValueError(
                        f"Circular inheritance detected involving "
                        f"'{current_name}'."
                    )

                visited.add(current_name)

                current_class = self.classes.get(current_name)

                if current_class is None:
                    break

                current_name = current_class.parent
