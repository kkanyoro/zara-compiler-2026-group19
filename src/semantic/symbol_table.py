
from dataclasses import dataclass, field


@dataclass
class Symbol:
    name: str
    symbol_type: str
    kind: str = "variable"
    parameters: list[str] = field(default_factory=list)
    return_type: str | None = None
    element_type: str | None = None

class Scope:
    def __init__(self, parent=None):
        self.parent = parent
        self.symbols: dict[str, Symbol] = {}

    def declare(self, symbol: Symbol) -> bool:
        """Declare a symbol in the current scope."""
        if symbol.name in self.symbols:
            return False

        self.symbols[symbol.name] = symbol
        return True

    def lookup(self, name: str) -> Symbol | None:
        """Find a symbol in this scope or its parent scopes."""
        if name in self.symbols:
            return self.symbols[name]

        if self.parent:
            return self.parent.lookup(name)

        return None


class SymbolTable:
    def __init__(self):
        self.current_scope = Scope()

    def enter_scope(self):
        """Create a new nested scope."""
        self.current_scope = Scope(parent=self.current_scope)

    def exit_scope(self):
        """Return to the parent scope."""
        if self.current_scope.parent is not None:
            self.current_scope = self.current_scope.parent

    def declare(self, symbol: Symbol) -> bool:
        """Add a symbol to the current scope."""
        return self.current_scope.declare(symbol)

    def lookup(self, name: str) -> Symbol | None:
        """Search for a symbol in accessible scopes."""
        return self.current_scope.lookup(name)
