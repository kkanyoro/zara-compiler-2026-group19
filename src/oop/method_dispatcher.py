from common.ast_nodes import FuncDecl
from oop.class_manager import ClassManager
from oop.object_manager import ObjectManager


class MethodDispatcher:
    """Resolves the method that should be called on an object."""

    def __init__(
        self,
        class_manager: ClassManager,
        object_manager: ObjectManager
    ):
        self.class_manager = class_manager
        self.object_manager = object_manager

    def resolve_method(
        self,
        object_id: int,
        method_name: str
    ) -> FuncDecl:
        """
        Find the correct method using the object's runtime class.

        If the object's class overrides the method, the child's
        implementation is returned. Otherwise, an inherited
        implementation is returned.
        """

        # Retrieve the object.
        obj = self.object_manager.get_object(object_id)

        # Find the method starting from the object's actual class.
        method = self.class_manager.get_method(
            obj.class_name,
            method_name
        )

        # Check whether the method exists.
        if method is None:
            raise ValueError(
                f"Method '{method_name}' does not exist "
                f"in class '{obj.class_name}' or its parents."
            )

        return method