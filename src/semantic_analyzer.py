
from ast_nodes import (
    Program,
    FunctionDecl,
    Parameter,
    VarDecl,
    Block,
    IntegerLiteral,
    Identifier,
    Call,
    Unary,
    Binary,
    Assignment,
    ExprStmt,
    IfStmt,
    WhileStmt,
    ForStmt,
    BreakStmt,
    ContinueStmt,
    ReturnStmt,
)

from symbol_table import SymbolTable
from diagnostics import SemanticError


class SemanticAnalyzer:

    def __init__(self):
        self.symbol_table = SymbolTable()
        self.current_function = None
        self.current_return_type = None
        self.loop_depth = 0
        self.function_definitions = set()

    def error(self, node, message, error_code="E300"):
        span = getattr(node, "span", None)

        line = getattr(span, "line", 0)
        column = getattr(span, "column", 0)

        raise SemanticError(
            message,
            line,
            column,
            error_code
        )

    # Main semantic analysis function
    def analyze(self, program):

        if not isinstance(program, Program):
            raise TypeError("Expected a Program AST node")

        # First register all functions.
        # This allows functions to call functions
        # declared later in the source code.
        for declaration in program.declarations:
            if isinstance(declaration, FunctionDecl):
                self.register_function(declaration)

        # Then analyze function bodies.
        for declaration in program.declarations:
            if isinstance(declaration, FunctionDecl):
                if declaration.body is not None:
                    self.analyze_function(declaration)

        return self.symbol_table

    # Register function information
    def register_function(self, function):

        parameter_types = [
            parameter.type_name
            for parameter in function.params
        ]

        existing = self.symbol_table.lookup_function(
            function.name
        )

        if existing is not None:

            if (
                existing["return_type"] != function.return_type
                or existing["parameters"] != parameter_types
            ):
                self.error(
                    function,
                    f"Conflicting declaration of function '{function.name}'"
                )

        else:
            self.symbol_table.declare_function(
                function.name,
                function.return_type,
                parameter_types
            )

        # Check duplicate function definitions.
        if function.body is not None:

            if function.name in self.function_definitions:
                self.error(
                    function,
                    f"Redefinition of function '{function.name}'"
                )

            self.function_definitions.add(function.name)

    # Analyze a function
    def analyze_function(self, function):

        self.current_function = function.name
        self.current_return_type = function.return_type

        self.symbol_table.enter_scope(
            f"function:{function.name}"
        )

        try:
            # Declare function parameters.
            for parameter in function.params:

                if parameter.name is None:
                    self.error(
                        parameter,
                        "Function definition parameter must have a name"
                    )

                self.declare_variable(
                    parameter.name,
                    parameter.type_name,
                    parameter,
                    kind="parameter"
                )

            self.analyze_block(
                function.body,
                create_scope=False
            )

        finally:
            self.symbol_table.exit_scope()
            self.current_function = None
            self.current_return_type = None

    # Declare a variable
    def declare_variable(
        self,
        name,
        type_name,
        node,
        kind="variable"
    ):

        if type_name not in ("int", "void"):
            self.error(
                node,
                f"Unsupported data type '{type_name}'"
            )

        if type_name == "void" and kind != "function":
            self.error(
                node,
                "Variables cannot have void type"
            )

        span = getattr(node, "span", None)

        line = getattr(span, "line", 0)
        column = getattr(span, "column", 0)

        success = self.symbol_table.declare(
            name,
            type_name,
            line,
            column,
            kind
        )

        if not success:
            self.error(
                node,
                f"Duplicate declaration of '{name}'"
            )

    # Analyze a block
    def analyze_block(self, block, create_scope=True):

        if create_scope:
            self.symbol_table.enter_scope("block")

        try:
            for statement in block.statements:
                self.analyze_statement(statement)

        finally:
            if create_scope:
                self.symbol_table.exit_scope()

    # Analyze statements
    def analyze_statement(self, statement):

        if isinstance(statement, VarDecl):
            self.analyze_variable_declaration(statement)

        elif isinstance(statement, Block):
            self.analyze_block(statement)

        elif isinstance(statement, ExprStmt):
            if statement.expression is not None:
                self.infer_expression_type(statement.expression)

        elif isinstance(statement, IfStmt):

            condition_type = self.infer_expression_type(
                statement.condition
            )

            self.require_int(
                condition_type,
                statement.condition
            )

            self.analyze_statement(statement.then_branch)

            if statement.else_branch is not None:
                self.analyze_statement(statement.else_branch)

        elif isinstance(statement, WhileStmt):

            condition_type = self.infer_expression_type(
                statement.condition
            )

            self.require_int(
                condition_type,
                statement.condition
            )

            self.loop_depth += 1

            try:
                self.analyze_statement(statement.body)
            finally:
                self.loop_depth -= 1

        elif isinstance(statement, ForStmt):
            self.analyze_for_statement(statement)

        elif isinstance(statement, BreakStmt):

            if self.loop_depth == 0:
                self.error(
                    statement,
                    "'break' statement is only allowed inside a loop"
                )

        elif isinstance(statement, ContinueStmt):

            if self.loop_depth == 0:
                self.error(
                    statement,
                    "'continue' statement is only allowed inside a loop"
                )

        elif isinstance(statement, ReturnStmt):
            self.analyze_return(statement)

        else:
            self.error(
                statement,
                f"Unsupported statement: {type(statement).__name__}"
            )

    # Analyze variable declarations
    def analyze_variable_declaration(self, declaration):

        variable_type = declaration.type_name or "int"

        if variable_type == "void":
            self.error(
                declaration,
                "A variable cannot have void type"
            )

        if declaration.initializer is not None:

            initializer_type = self.infer_expression_type(
                declaration.initializer
            )

            self.require_int(
                initializer_type,
                declaration.initializer
            )

        self.declare_variable(
            declaration.name,
            variable_type,
            declaration
        )

    # Analyze for loops
    def analyze_for_statement(self, statement):

        self.symbol_table.enter_scope("for")

        try:
            if statement.initializer is not None:

                if isinstance(statement.initializer, VarDecl):
                    self.analyze_variable_declaration(
                        statement.initializer
                    )
                else:
                    self.infer_expression_type(
                        statement.initializer
                    )

            if statement.condition is not None:

                condition_type = self.infer_expression_type(
                    statement.condition
                )

                self.require_int(
                    condition_type,
                    statement.condition
                )

            if statement.update is not None:
                self.infer_expression_type(statement.update)

            self.loop_depth += 1

            try:
                self.analyze_statement(statement.body)
            finally:
                self.loop_depth -= 1

        finally:
            self.symbol_table.exit_scope()

    # Analyze return statements
    def analyze_return(self, statement):

        if self.current_return_type is None:
            self.error(
                statement,
                "Return statement outside a function"
            )

        expression = statement.expression

        if self.current_return_type == "void":

            if expression is not None:
                self.error(
                    statement,
                    "Void function cannot return a value"
                )

        elif self.current_return_type == "int":

            if expression is None:
                self.error(
                    statement,
                    "Int function must return a value"
                )

            expression_type = self.infer_expression_type(expression)

            self.require_int(
                expression_type,
                expression
            )

    # Check whether a type is int
    def require_int(self, type_name, node):

        if type_name != "int":
            self.error(
                node,
                f"Expected int expression, got '{type_name}'"
            )

    # Analyze expressions and return their types
    def infer_expression_type(self, expression):

        if isinstance(expression, IntegerLiteral):
            return "int"

        elif isinstance(expression, Identifier):

            symbol = self.symbol_table.lookup(expression.name)

            if symbol is None:
                self.error(
                    expression,
                    f"Undeclared variable '{expression.name}'"
                )

            return symbol.type_name

        elif isinstance(expression, Call):
            return self.analyze_function_call(expression)

        elif isinstance(expression, Unary):

            operand_type = self.infer_expression_type(
                expression.operand
            )

            self.require_int(
                operand_type,
                expression.operand
            )

            return "int"

        elif isinstance(expression, Binary):

            left_type = self.infer_expression_type(expression.left)
            right_type = self.infer_expression_type(expression.right)

            self.require_int(left_type, expression.left)
            self.require_int(right_type, expression.right)

            return "int"

        elif isinstance(expression, Assignment):

            if not isinstance(expression.target, Identifier):
                self.error(
                    expression,
                    "Invalid assignment target"
                )

            target_type = self.infer_expression_type(
                expression.target
            )

            value_type = self.infer_expression_type(
                expression.value
            )

            if target_type != value_type:
                self.error(
                    expression,
                    "Assignment type mismatch"
                )

            return target_type

        else:
            self.error(
                expression,
                f"Unsupported expression: {type(expression).__name__}"
            )

    # Analyze function calls
    def analyze_function_call(self, call):

        function = self.symbol_table.lookup_function(call.name)

        if function is None:
            self.error(
                call,
                f"Undefined function '{call.name}'"
            )

        expected_parameters = function["parameters"]

        if len(call.arguments) != len(expected_parameters):
            self.error(
                call,
                f"Function '{call.name}' expects "
                f"{len(expected_parameters)} argument(s), "
                f"but received {len(call.arguments)}"
            )

        for index, argument in enumerate(call.arguments):

            argument_type = self.infer_expression_type(argument)
            expected_type = expected_parameters[index]

            if argument_type != expected_type:
                self.error(
                    argument,
                    f"Argument {index + 1} of function "
                    f"'{call.name}' must be '{expected_type}'"
                )

        return function["return_type"]
