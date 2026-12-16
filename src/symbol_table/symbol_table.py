from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from common.error_handler import ErrorHandler, ErrorPhase


BASE_ZARA_TYPES: set[str] = {"int", "float", "string", "array", "stack", "void"}


class SymbolKind(Enum):
    VARIABLE = "variable"
    PARAMETER = "parameter"
    FUNCTION = "function"
    CLASS = "class"
    FIELD = "field"
    METHOD = "method"


class SymbolTableError(Exception):
    """Raised when a symbol table invariant is violated (duplicate or missing symbol)."""

    def __init__(self, message: str, line: int = 0, column: int = 0) -> None:
        loc = f"line {line}, col {column}" if column else f"line {line}"
        prefix = f" ({loc})" if line else ""
        super().__init__(f"[SymbolTableError]{prefix}: {message}")
        self.message = message
        self.line = line
        self.column = column


@dataclass
class Symbol:
    name: str
    data_type: str
    kind: SymbolKind
    scope_name: str
    scope_level: int
    element_type: str | None = None
    value: Any = None
    line: int = 0
    column: int = 0
    params: list[tuple[str, str]] = field(default_factory=list)
    parent_class: str | None = None
    tac_name: str | None = None
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass
class Scope:
    name: str
    level: int
    symbols: dict[str, Symbol] = field(default_factory=dict)


class SymbolTable:
    """Lexically scoped symbol table aligned with Zara's AST, TAC, and ErrorHandler."""

    def __init__(self, error_handler: ErrorHandler | None = None) -> None:
        self.error_handler = error_handler
        global_scope = Scope(name="global", level=0)
        self._scope_stack: list[Scope] = [global_scope]
        self._all_scopes: list[Scope] = [global_scope]

    @property
    def current_scope(self) -> Scope:
        return self._scope_stack[-1]

    def _raise_error(self, message: str, line: int = 0, column: int = 0) -> None:
        if self.error_handler is not None:
            self.error_handler.report(ErrorPhase.SEMANTIC, message, line, column)
        raise SymbolTableError(message, line=line, column=column)

    def _is_valid_type(self, data_type: str) -> bool:
        if data_type in BASE_ZARA_TYPES:
            return True
        existing = self.search(data_type)
        return existing is not None and existing.kind == SymbolKind.CLASS

    def _validate_element_type(
        self,
        name: str,
        data_type: str,
        element_type: str,
        line: int = 0,
        column: int = 0,
    ) -> None:
        if data_type not in {"array", "stack"}:
            self._raise_error(
                f"Element type is not valid for data type '{data_type}' on identifier '{name}'.",
                line=line,
                column=column,
            )
        if element_type == "void" or not self._is_valid_type(element_type):
            self._raise_error(
                f"Invalid element type '{element_type}' for identifier '{name}'.",
                line=line,
                column=column,
            )

    # Scope Management
    def enter_scope(self, scope_name: str) -> None:
        """Push a new lexical scope when entering a function, method, class, or block."""
        new_scope = Scope(name=scope_name, level=len(self._scope_stack))
        self._scope_stack.append(new_scope)
        self._all_scopes.append(new_scope)

    def exit_scope(self) -> Scope:
        """Pop the active scope while keeping it archived for inspection and reporting."""
        if len(self._scope_stack) <= 1:
            self._raise_error("Cannot exit the global scope.")
        return self._scope_stack.pop()

    # Adding Symbols
    def add(
        self,
        name: str,
        data_type: str,
        kind: SymbolKind = SymbolKind.VARIABLE,
        element_type: str | None = None,
        value: Any = None,
        line: int = 0,
        column: int = 0,
        params: list[tuple[str, str]] | None = None,
        parent_class: str | None = None,
        tac_name: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> Symbol:
        """Register a new identifier in the current scope."""
        if data_type == "void" and kind not in {SymbolKind.FUNCTION, SymbolKind.METHOD}:
            self._raise_error(
                f"Invalid 'void' type for non-subprogram identifier '{name}'.",
                line=line,
                column=column,
            )

        if kind != SymbolKind.CLASS and not self._is_valid_type(data_type):
            self._raise_error(
                f"Unknown data type '{data_type}' for identifier '{name}'.",
                line=line,
                column=column,
            )

        if element_type is not None:
            self._validate_element_type(
                name, data_type, element_type, line=line, column=column
            )

        if params:
            for param_name, param_type in params:
                if param_type == "void" or not self._is_valid_type(param_type):
                    self._raise_error(
                        f"Invalid parameter type '{param_type}' for parameter '{param_name}' in '{name}'.",
                        line=line,
                        column=column,
                    )

        if name in self.current_scope.symbols:
            existing = self.current_scope.symbols[name]
            self._raise_error(
                f"Identifier '{name}' is already declared in scope "
                f"'{self.current_scope.name}' (first declared at line {existing.line}).",
                line=line,
                column=column,
            )

        symbol = Symbol(
            name=name,
            data_type=data_type,
            kind=kind,
            scope_name=self.current_scope.name,
            scope_level=self.current_scope.level,
            element_type=element_type,
            value=value,
            line=line,
            column=column,
            params=params or [],
            parent_class=parent_class,
            tac_name=tac_name,
            attributes=attributes or {},
        )
        self.current_scope.symbols[name] = symbol
        return symbol

    # Searching Symbols
    def search(self, name: str, current_scope_only: bool = False) -> Symbol | None:
        """
        Look up a symbol without raising an exception.
        Searches from the innermost scope outward to global unless current_scope_only=True.
        """
        if current_scope_only:
            return self.current_scope.symbols.get(name)

        for scope in reversed(self._scope_stack):
            if name in scope.symbols:
                return scope.symbols[name]
        return None

    def exists(self, name: str, current_scope_only: bool = False) -> bool:
        """Return True if an identifier is visible in the target scope(s)."""
        return self.search(name, current_scope_only=current_scope_only) is not None

    # Retrieving Symbols
    def retrieve(self, name: str, line: int = 0, column: int = 0) -> Symbol:
        """Fetch an existing symbol or report/raise an undeclared identifier error."""
        symbol = self.search(name)
        if symbol is None:
            self._raise_error(
                f"Undeclared identifier '{name}'.",
                line=line,
                column=column,
            )
        return symbol  # type: ignore[return-value]

    def get_all_symbols(self) -> list[Symbol]:
        """Return every symbol recorded across global and archived nested scopes."""
        result: list[Symbol] = []
        for scope in self._all_scopes:
            result.extend(scope.symbols.values())
        return result

    # Updating Symbols
    def update(
        self,
        name: str,
        value: Any = ...,
        element_type: str | None = ...,  # type: ignore[assignment]
        tac_name: str | None = ...,  # type: ignore[assignment]
        attributes: dict[str, Any] | None = None,
        line: int = 0,
        column: int = 0,
    ) -> Symbol:
        """Modify the tracked value, element type, TAC alias, or metadata of a symbol."""
        symbol = self.retrieve(name, line=line, column=column)

        if value is not ...:
            symbol.value = value
        if element_type is not ...:
            if element_type is not None:
                self._validate_element_type(
                    name, symbol.data_type, element_type, line=line, column=column
                )
            symbol.element_type = element_type
        if tac_name is not ...:
            symbol.tac_name = tac_name
        if attributes:
            symbol.attributes.update(attributes)

        return symbol

    # Formatted Table Dump
    def format_table(self) -> str:
        """Render all recorded symbols as an aligned table for inspection."""
        header = (
            f"{'NAME':<18} | {'TYPE':<14} | {'KIND':<10} | "
            f"{'SCOPE':<22} | {'LVL':<3} | {'LINE':<4} | {'VALUE / META'}"
        )
        lines = [header, "-" * len(header)]

        for sym in self.get_all_symbols():
            type_label = (
                f"{sym.data_type}<{sym.element_type}>"
                if sym.element_type
                else sym.data_type
            )
            meta_parts = [f"val={sym.value}"]
            if sym.params:
                meta_parts.append(f"params={sym.params}")
            if sym.tac_name:
                meta_parts.append(f"tac={sym.tac_name}")
            if sym.attributes:
                meta_parts.append(f"attr={sym.attributes}")

            lines.append(
                f"{sym.name:<18} | {type_label:<14} | {sym.kind.value:<10} | "
                f"{sym.scope_name:<22} | {sym.scope_level:<3} | {sym.line:<4} | "
                f"{', '.join(meta_parts)}"
            )
        return "\n".join(lines)