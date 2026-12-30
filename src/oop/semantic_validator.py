
from common.ast_nodes import ClassDecl, FuncDecl, NewExpr
from oop.class_manager import ClassManager


class OOPSemanticValidator:
    """
    Validates the semantic rules related to
    classes, objects, fields and methods.
    """

    def __init__(self, class_manager: ClassManager):
        self.class_manager = class_manager

    def validate(self) -> None:
        """
        Run all OOP validation checks.

        Register all classes before calling this method.
        """

        # Check parent classes and inheritance cycles.
        self.class_manager.validate_inheritance()

        # Validate each registered class.
        for class_name in self.class_manager.classes:
            self._validate_class(class_name)

    def _validate_class(self, class_name: str) -> None:
        """Validate fields, methods and method overrides."""

        class_decl = self.class_manager.get_class(class_name)

        self._validate_duplicate_fields(class_decl)
        self._validate_duplicate_methods(class_decl)
        self._validate_method_overrides(class_decl)

    def _validate_duplicate_fields(
        self,
        class_decl: ClassDecl
    ) -> None:
        """Check for duplicate field names in one class."""

        field_names = set()

        for field_decl in class_decl.fields:
            if field_decl.name in field_names:
                raise ValueError(
                    f"Duplicate field '{field_decl.name}' "
                    f"in class '{class_decl.name}'."
                )

            field_names.add(field_decl.name)

    def _validate_duplicate_methods(
        self,
        class_decl: ClassDecl
    ) -> None:
        """Check for duplicate method names in one class."""

        method_names = set()

        for method in class_decl.methods:
            if method.name in method_names:
                raise ValueError(
                    f"Duplicate method '{method.name}' "
                    f"in class '{class_decl.name}'."
                )

            method_names.add(method.name)

    def _validate_method_overrides(
        self,
        class_decl: ClassDecl
    ) -> None:
        """
        Check that an overriding method has a compatible
        return type and parameter types.
        """

        if class_decl.parent is None:
            return

        for child_method in class_decl.methods:
            parent_method = self.class_manager.get_method(
                class_decl.parent,
                child_method.name
            )

            if parent_method is None:
                continue

            if not self._same_signature(
                child_method,
                parent_method
            ):
                raise ValueError(
                    f"Method '{child_method.name}' in class "
                    f"'{class_decl.name}' has an incompatible "
                    f"signature with the parent method."
                )

    def _same_signature(
        self,
        first: FuncDecl,
        second: FuncDecl
    ) -> bool:
        """Compare method return types and parameter types."""

        if not self._same_type(
            first.return_type,
            second.return_type
        ):
            return False

        if len(first.params) != len(second.params):
            return False

        for first_param, second_param in zip(
            first.params,
            second.params
        ):
            if not self._same_type(
                first_param.param_type,
                second_param.param_type
            ):
                return False

        return True

    def _same_type(self, first_type, second_type) -> bool:
        """Compare two type annotations."""

        return (
            first_type.name == second_type.name
            and first_type.element_type == second_type.element_type
        )

    def validate_object_creation(self, expression: NewExpr) -> None:
        """Check that the class used to create an object exists."""

        class_name = expression.class_name

        if not self.class_manager.has_class(class_name):
            raise ValueError(
                f"Cannot create object: class '{class_name}' "
                f"has not been declared."
            )

    def validate_field_access(
        self,
        class_name: str,
        field_name: str
    ) -> None:
        """Check that a field exists in a class or its parents."""

        class_decl = self.class_manager.get_class(class_name)

        field = self.class_manager.get_field(
            class_name,
            field_name
        )

        if field is None:
            raise ValueError(
                f"Field '{field_name}' does not exist "
                f"in class '{class_decl.name}'."
            )

    def validate_method_call(
        self,
        class_name: str,
        method_name: str,
        argument_count: int
    ) -> None:
        """
        Check that a method exists and receives the
        correct number of arguments.
        """

        class_decl = self.class_manager.get_class(class_name)

        method = self.class_manager.get_method(
            class_name,
            method_name
        )

        if method is None:
            raise ValueError(
                f"Method '{method_name}' does not exist "
                f"in class '{class_decl.name}'."
            )

        expected_count = len(method.params)

        if argument_count != expected_count:
            raise ValueError(
                f"Method '{method_name}' expects "
                f"{expected_count} argument(s), but received "
                f"{argument_count}."
            )
