
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Symbol:
    name: str
    type_name: str
    kind: str
    line: int
    column: int
    scope_id: int


@dataclass
class Scope:
    scope_id: int
    name: str
    parent: Optional["Scope"] = None
    symbols: dict = field(default_factory=dict)
    children: list = field(default_factory=list)


class SymbolTable:

    def __init__(self):
        self.scope_count = 0
        self.global_scope = Scope(0, "global")
        self.current_scope = self.global_scope
        self.functions = {}

    def enter_scope(self, name="block"):
        self.scope_count += 1

        new_scope = Scope(
            self.scope_count,
            name,
            self.current_scope
        )

        self.current_scope.children.append(new_scope)
        self.current_scope = new_scope

    def exit_scope(self):
        if self.current_scope.parent is not None:
            self.current_scope = self.current_scope.parent

    def declare(self, name, type_name, line=0, column=0,
                kind="variable"):

        if name in self.current_scope.symbols:
            return False

        symbol = Symbol(
            name, type_name, kind,
            line, column,
            self.current_scope.scope_id
        )

        self.current_scope.symbols[name] = symbol
        return True

    def lookup(self, name):
        scope = self.current_scope

        while scope is not None:
            if name in scope.symbols:
                return scope.symbols[name]

            scope = scope.parent

        return None

    def declare_function(self, name, return_type, parameters=None):
        if name in self.functions:
            return False

        self.functions[name] = {
            "return_type": return_type,
            "parameters": parameters or []
        }

        return True

    def lookup_function(self, name):
        return self.functions.get(name)

    def dump(self):
        output = ["========== SYMBOL TABLE =========="]

        for name, function in self.functions.items():
            output.append(
                f"FUNCTION {name}: {function['return_type']}"
            )

        def show_scope(scope, depth=0):
            indent = "  " * depth
            output.append(
                f"{indent}Scope {scope.scope_id}: {scope.name}"
            )

            for symbol in scope.symbols.values():
                output.append(
                    f"{indent}  {symbol.kind} {symbol.name}: "
                    f"{symbol.type_name} "
                    f"(line {symbol.line}, column {symbol.column})"
                )

            for child in scope.children:
                show_scope(child, depth + 1)

        show_scope(self.global_scope)

        output.append("========== END OF SYMBOL TABLE ==========")

        return "\n".join(output)
