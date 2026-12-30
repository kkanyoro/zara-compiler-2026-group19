from common.ast_nodes import (
    Program, VarDecl, FuncDecl, ClassDecl, AssignStmt,
    IfStmt, ForStmt, DoWhileStmt, ReturnStmt, ExprStmt,
    Literal, Identifier, ThisExpr, UnaryOp, BinaryOp,
    ArrayLiteral, IndexAccess, FuncCall, NewExpr,
    MemberAccess, MethodCall
)

from common.error_handler import ErrorPhase
from semantic.symbol_table import Symbol, SymbolTable


class SemanticAnalyzer:

    def __init__(self, error_handler):
        self.errors = error_handler
        self.symbols = SymbolTable()

        self.current_function = None
        self.current_class = None

        self.classes = {}
        self.functions = {}

        # Built-in functions
        self.builtins = {"print"}

    # -------------------------------------------------
    # ERROR HANDLING
    # -------------------------------------------------

    def error(self, message, node):
        self.errors.report(
            ErrorPhase.SEMANTIC,
            message,
            getattr(node, "line", 0),
            getattr(node, "column", 0)
        )

    # -------------------------------------------------
    # TYPE VALIDATION
    # -------------------------------------------------

    def validate_type(self, type_name, node, allow_void=False):
        """Check whether a type is built-in or a declared class."""

        built_in_types = {
            "int", "float", "string", "array", "stack"
        }

        if allow_void:
            built_in_types.add("void")

        if type_name in built_in_types:
            return True

        if type_name not in self.classes:
            self.error(
                f"Undefined type '{type_name}'",
                node
            )
            return False

        return True

    # -------------------------------------------------
    # PROGRAM ANALYSIS
    # -------------------------------------------------

    def analyze(self, program):

        # Register classes and functions before checking
        # their bodies. This supports forward references.

        for declaration in program.declarations:

            if isinstance(declaration, ClassDecl):

                if declaration.name in self.classes:
                    self.error(
                        f"Class '{declaration.name}' is already declared",
                        declaration
                    )
                else:
                    self.classes[declaration.name] = declaration

            elif isinstance(declaration, FuncDecl):

                if declaration.name in self.functions:
                    self.error(
                        f"Function '{declaration.name}' is already declared",
                        declaration
                    )
                else:
                    self.functions[declaration.name] = declaration

                    self.symbols.declare(Symbol(
                        name=declaration.name,
                        symbol_type="function",
                        kind="function",
                        parameters=[
                            param.param_type.name
                            for param in declaration.params
                        ],
                        return_type=declaration.return_type.name
                    ))

        # Register classes in the global symbol table.

        for name in self.classes:
            self.symbols.declare(Symbol(
                name=name,
                symbol_type="class",
                kind="class"
            ))

        # Check all declarations.

        for declaration in program.declarations:
            self.check_statement(declaration)

        return program

    # -------------------------------------------------
    # STATEMENT CHECKING
    # -------------------------------------------------

    def check_statement(self, node):

        if isinstance(node, VarDecl):
            self.check_var_decl(node)

        elif isinstance(node, FuncDecl):
            self.check_function(node)

        elif isinstance(node, ClassDecl):
            self.check_class(node)

        elif isinstance(node, AssignStmt):

target_type = self.check_expression(node.target)
            value_type = self.check_expression(node.value)

            if not isinstance(node.target, (Identifier, MemberAccess, IndexAccess)):
                self.error(
                    "Assignment target must be a variable, member, or index",
                    node.target
                )
            elif not self.compatible(target_type, value_type):
                self.error(
                    f"Cannot assign type '{value_type}' "
                    f"to type '{target_type}'",
                    node
                )

        elif isinstance(node, IfStmt):

            self.check_condition(node.condition)

            self.symbols.enter_scope()

            for statement in node.then_branch:
                self.check_statement(statement)

            self.symbols.exit_scope()

            if node.else_branch is not None:

                self.symbols.enter_scope()

                for statement in node.else_branch:
                    self.check_statement(statement)

                self.symbols.exit_scope()

        elif isinstance(node, ForStmt):

            self.symbols.enter_scope()

            if node.init:
                self.check_statement(node.init)

            if node.condition:
                self.check_condition(node.condition)

            for statement in node.body:
                self.check_statement(statement)

            if node.update:
                self.check_statement(node.update)

            self.symbols.exit_scope()

        elif isinstance(node, DoWhileStmt):

            self.symbols.enter_scope()

            for statement in node.body:
                self.check_statement(statement)

            self.symbols.exit_scope()

            self.check_condition(node.condition)

        elif isinstance(node, ReturnStmt):
            self.check_return(node)

        elif isinstance(node, ExprStmt):
            self.check_expression(node.expr)

    # -------------------------------------------------
    # VARIABLE DECLARATIONS
    # -------------------------------------------------

    def check_var_decl(self, node):

        declared_type = node.var_type.name

        if declared_type == "void":
            self.error(
                f"Variable '{node.name}' cannot have type 'void'",
                node
            )
            return

        # Validate declared type.

        self.validate_type(declared_type, node)

        # Validate generic element type.

        if node.var_type.element_type:
            self.validate_type(
                node.var_type.element_type,
                node
            )

            declared_type = (
                f"{declared_type}<{node.var_type.element_type}>"
            )

        # Check initializer.

        if node.initializer:

            actual_type = self.check_expression(node.initializer)

            if not self.compatible(declared_type, actual_type):
                self.error(
                    f"Cannot initialize '{node.name}' "
                    f"of type '{declared_type}' "
                    f"with type '{actual_type}'",
                    node
                )

        # Declare variable.

        symbol = Symbol(
            name=node.name,
            symbol_type=declared_type,
            kind="variable"
        )

        if not self.symbols.declare(symbol):
            self.error(
                f"Variable '{node.name}' is already declared in this scope",
                node
            )

    # -------------------------------------------------
    # FUNCTION CHECKING
    # -------------------------------------------------

    def check_function(self, node):

        previous_function = self.current_function
        self.current_function = node

        # Validate return type.

        self.validate_type(
            node.return_type.name,
            node,
            allow_void=True
        )

        # Enter function scope.

        self.symbols.enter_scope()

        # Check parameters.

        for param in node.params:

            self.validate_type(
                param.param_type.name,
                param
            )

            if param.param_type.element_type:
                self.validate_type(
                    param.param_type.element_type,
                    param
                )

symbol = Symbol(
                name=param.name,
                symbol_type=(
                    f"{param.param_type.name}<{param.param_type.element_type}>"
                    if param.param_type.element_type
                    else param.param_type.name
                ),
                kind="parameter"
            )

            if not self.symbols.declare(symbol):
                self.error(
                    f"Duplicate parameter '{param.name}'",
                    param
                )

        # Check function body.

        for statement in node.body:
            self.check_statement(statement)

        # Exit function scope.

        self.symbols.exit_scope()
        self.current_function = previous_function

    # -------------------------------------------------
    # RETURN STATEMENTS
    # -------------------------------------------------

    def check_return(self, node):

        if self.current_function is None:
            self.error(
                "Return statement outside a function",
                node
            )
            return

expected_type = self.current_function.return_type.name
        if self.current_function.return_type.element_type:
            expected_type = (
                f"{expected_type}<{self.current_function.return_type.element_type}>"
            )

        if node.value is None:
            actual_type = "void"
        else:
            actual_type = self.check_expression(node.value)

        if not self.compatible(expected_type, actual_type):
            self.error(
                f"Function '{self.current_function.name}' "
                f"expects return type '{expected_type}', "
                f"got '{actual_type}'",
                node
            )

    # -------------------------------------------------
    # INHERITANCE VALIDATION
    # -------------------------------------------------

    def has_inheritance_cycle(self, class_name):

        visited = set()
        current = self.classes.get(class_name)

        while current and current.parent:

            parent_name = current.parent

            if parent_name == class_name:
                return True

            if parent_name in visited:
                return True

            visited.add(parent_name)
            current = self.classes.get(parent_name)

        return False

    # -------------------------------------------------
    # CLASS CHECKING
    # -------------------------------------------------

    def check_class(self, node):

        # Validate parent class.

        if node.parent:

            if node.parent not in self.classes:
                self.error(
                    f"Undefined parent class '{node.parent}'",
                    node
                )

            elif node.parent == node.name:
                self.error(
                    f"Class '{node.name}' cannot inherit from itself",
                    node
                )

            elif self.has_inheritance_cycle(node.name):
                self.error(
                    f"Inheritance cycle detected involving class "
                    f"'{node.name}'",
                    node
                )

        previous_class = self.current_class
        self.current_class = node

        self.symbols.enter_scope()

        # Register and check class fields.

        for field in node.fields:
            self.check_var_decl(field)

        # Check class methods and detect duplicates.

        declared_methods = set()

        for method in node.methods:

            if method.name in declared_methods:
                self.error(
                    f"Method '{method.name}' is already declared "
                    f"in class '{node.name}'",
                    method
                )
                continue

            declared_methods.add(method.name)

            self.check_function(method)

        self.symbols.exit_scope()

        self.current_class = previous_class

    # -------------------------------------------------
    # EXPRESSION CHECKING
    # -------------------------------------------------

    def check_expression(self, node):

        # Literals.

        if isinstance(node, Literal):
            return node.literal_type

        # Identifiers.

        if isinstance(node, Identifier):

            symbol = self.symbols.lookup(node.name)

            if symbol is None:
                self.error(
                    f"Undeclared identifier '{node.name}'",
                    node
                )
                return "unknown"

            return symbol.symbol_type

        # This expression.

        if isinstance(node, ThisExpr):

            if self.current_class is None:
                self.error(
                    "'this' can only be used inside a class",
                    node
                )
                return "unknown"

            return self.current_class.name

        # Unary operators.

        if isinstance(node, UnaryOp):

            operand_type = self.check_expression(node.operand)

            if node.operator == "!":

                if operand_type not in ("bool", "int", "unknown"):
                    self.error(
                        "Logical NOT requires a boolean-compatible operand",
                        node
                    )

                return "bool"

            if operand_type not in ("int", "float", "unknown"):
                self.error(
                    "Unary arithmetic operator requires a numeric operand",
                    node
                )

            return operand_type

        # Binary operators.

        if isinstance(node, BinaryOp):

            left_type = self.check_expression(node.left)
            right_type = self.check_expression(node.right)

            return self.check_binary_operation(
                node,
                left_type,
                right_type
            )

        # Array literals.

        if isinstance(node, ArrayLiteral):

            if not node.elements:
                return "array<unknown>"

            element_types = [
                self.check_expression(element)
                for element in node.elements
            ]

            first_type = element_types[0]

            for element_type in element_types[1:]:

                if not self.compatible(first_type, element_type):
                    self.error(
                        "Array elements must have consistent types",
                        node
                    )
                    return f"array<{first_type}>"

            return f"array<{first_type}>"

        # Array indexing.

        if isinstance(node, IndexAccess):

            target_type = self.check_expression(node.target)
            index_type = self.check_expression(node.index)

            if index_type not in ("int", "unknown"):
                self.error(
                    "Array index must be an integer",
                    node
                )

            if target_type.startswith("array<"):
                return target_type[6:-1]

            if target_type == "array":
                return "unknown"

            self.error(
                f"Cannot index a value of type '{target_type}'",
                node
            )

            return "unknown"

        # Function calls.

        if isinstance(node, FuncCall):
            return self.check_function_call(node)

        # Object creation.

        if isinstance(node, NewExpr):

            if node.class_name not in self.classes:
                self.error(
                    f"Undefined class '{node.class_name}'",
                    node
                )
                return "unknown"

            for argument in node.args:
                self.check_expression(argument)

            return node.class_name

        # Member access.

        if isinstance(node, MemberAccess):
            return self.check_member(node)

        # Method calls.

        if isinstance(node, MethodCall):
            return self.check_method_call(node)

        return "unknown"

    # -------------------------------------------------
    # BINARY OPERATORS
    # -------------------------------------------------

    def check_binary_operation(self, node, left_type, right_type):

        operator = node.operator

        numeric_types = ("int", "float", "unknown")

        # Arithmetic operators.

        if operator in ("+", "-", "*", "/"):

            if operator == "+" and left_type == right_type == "string":
                return "string"

            if (
                left_type not in numeric_types
                or right_type not in numeric_types
            ):
                self.error(
                    f"Operator '{operator}' requires numeric operands",
                    node
                )
                return "unknown"

            if "float" in (left_type, right_type) or operator == "/":
                return "float"

            return "int"

        # Relational operators.

        if operator in ("<", ">", "<=", ">="):

            if (
                left_type not in numeric_types
                or right_type not in numeric_types
            ):
                self.error(
                    f"Operator '{operator}' requires numeric operands",
                    node
                )

            return "bool"

        # Equality operators.

        if operator in ("==", "!="):

            if not (
                self.compatible(left_type, right_type)
                or self.compatible(right_type, left_type)
            ):
                self.error(
                    "Equality comparison requires compatible types",
                    node
                )

            return "bool"

        # Logical operators.

        if operator in ("&&", "||"):

            if left_type not in ("bool", "int", "unknown"):
                self.error(
                    "Logical operator requires boolean operands",
                    node
                )

            if right_type not in ("bool", "int", "unknown"):
                self.error(
                    "Logical operator requires boolean operands",
                    node
                )

            return "bool"

        return "unknown"

    # -------------------------------------------------
    # FUNCTION CALLS
    # -------------------------------------------------

    def check_function_call(self, node):

        # Built-in functions.

        if node.callee in self.builtins:

            for argument in node.args:
                self.check_expression(argument)

            return "void"

        symbol = self.symbols.lookup(node.callee)

        if symbol is None or symbol.kind != "function":

            self.error(
                f"Undefined function '{node.callee}'",
                node
            )

            for argument in node.args:
                self.check_expression(argument)

            return "unknown"

        # Check argument count.

        if len(node.args) != len(symbol.parameters):
            self.error(
                f"Function '{node.callee}' expects "
                f"{len(symbol.parameters)} arguments, "
                f"got {len(node.args)}",
                node
            )

        # Check argument types.

        for argument, expected_type in zip(
            node.args,
            symbol.parameters
        ):

            actual_type = self.check_expression(argument)

            if not self.compatible(expected_type, actual_type):
                self.error(
                    f"Argument type mismatch in function '{node.callee}': "
                    f"expected '{expected_type}', got '{actual_type}'",
                    node
                )

        return symbol.return_type or "unknown"

    # -------------------------------------------------
    # MEMBER ACCESS
    # -------------------------------------------------

    def check_member(self, node):

        object_type = self.check_expression(node.obj)

        if object_type == "unknown":
            return "unknown"

        declaration = self.classes.get(object_type)

        if declaration is None:

            self.error(
                f"Type '{object_type}' has no accessible members",
                node
            )

            return "unknown"

        # Search own fields.

        for field in declaration.fields:

            if field.name == node.member:
                return (
                    f"{field.var_type.name}<{field.var_type.element_type}>"
                    if field.var_type.element_type
                    else field.var_type.name
                )

        # Search parent fields.

        if declaration.parent:

            parent = self.classes.get(declaration.parent)

            if parent:

                for field in parent.fields:

                    if field.name == node.member:
                        return field.var_type.name

        self.error(
            f"Class '{object_type}' has no field '{node.member}'",
            node
        )

        return "unknown"

    # -------------------------------------------------
    # METHOD CALLS AND STACK OPERATIONS
    # -------------------------------------------------

    def check_method_call(self, node):

        object_type = self.check_expression(node.obj)

        # Handle stack operations.

        if object_type == "stack":

            symbol = None

            if isinstance(node.obj, Identifier):
                symbol = self.symbols.lookup(node.obj.name)

            if node.method == "push":

                if len(node.args) != 1:
                    self.error(
                        f"Stack 'push' expects 1 argument, "
                        f"got {len(node.args)}",
                        node
                    )
                    return "void"

                value_type = self.check_expression(node.args[0])

                if symbol is not None:

                    if symbol.element_type is None:
                        symbol.element_type = value_type

                    elif not self.compatible(
                        symbol.element_type,
                        value_type
                    ):
                        self.error(
                            "Stack elements must have consistent types: "
                            f"expected '{symbol.element_type}', "
                            f"got '{value_type}'",
                            node
                        )

                return "void"

            if node.method == "pop":

                if len(node.args) != 0:
                    self.error(
                        f"Stack 'pop' expects 0 arguments, "
                        f"got {len(node.args)}",
                        node
                    )
                    return "unknown"

                if symbol and symbol.element_type:
                    return symbol.element_type

                return "unknown"

            self.error(
                f"Unknown stack operation '{node.method}'",
                node
            )

            return "unknown"

        # Handle normal class methods.

        declaration = self.classes.get(object_type)

        if declaration is None:

            self.error(
                f"Undefined method '{node.method}' "
                f"for type '{object_type}'",
                node
            )

            for argument in node.args:
                self.check_expression(argument)

            return "unknown"

        method = None

        # Search current class.

        for candidate in declaration.methods:

            if candidate.name == node.method:
                method = candidate
                break

        # Search parent class.

        if method is None and declaration.parent:

            parent = self.classes.get(declaration.parent)

            if parent:

                for candidate in parent.methods:

                    if candidate.name == node.method:
                        method = candidate
                        break

        if method is None:

            self.error(
                f"Class '{object_type}' has no method '{node.method}'",
                node
            )

            return "unknown"

        # Check method argument count.

        if len(node.args) != len(method.params):
            self.error(
                f"Method '{node.method}' expects "
                f"{len(method.params)} arguments, "
                f"got {len(node.args)}",
                node
            )

        # Check method argument types.

        for argument, parameter in zip(node.args, method.params):

            actual_type = self.check_expression(argument)
            expected_type = parameter.param_type.name
            if parameter.param_type.element_type:
                expected_type = (
                    f"{expected_type}<{parameter.param_type.element_type}>"
                )

            if not self.compatible(expected_type, actual_type):
                self.error(
                    f"Argument type mismatch in method '{node.method}': "
                    f"expected '{expected_type}', got '{actual_type}'",
                    node
                )

        return method.return_type.name

    # -------------------------------------------------
    # CONDITIONS
    # -------------------------------------------------

    def check_condition(self, node):

        condition_type = self.check_expression(node)

        if condition_type not in ("bool", "int", "unknown"):
            self.error(
                f"Condition must be boolean-compatible, "
                f"got '{condition_type}'",
                node
            )

    # -------------------------------------------------
    # TYPE COMPATIBILITY
    # -------------------------------------------------

    def compatible(self, expected, actual):

        if expected == actual:
            return True

        if "unknown" in (expected, actual):
            return True

        # Generic arrays accept typed array literals.

        if expected == "array" and actual.startswith("array<"):
            return True

        # Generic stacks accept typed stack values.

        if expected == "stack" and actual.startswith("stack<"):
            return True

        # Allow integer values where floats are expected.

        if expected == "float" and actual == "int":
            return True

        return False


# -------------------------------------------------
# PUBLIC ENTRY POINT
# -------------------------------------------------

def analyze(program, error_handler):

    analyzer = SemanticAnalyzer(error_handler)

    return analyzer.analyze(program)
