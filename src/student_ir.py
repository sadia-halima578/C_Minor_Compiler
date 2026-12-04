
from ast_nodes import (
    Program,
    FunctionDecl,
    Block,
    VarDecl,
    ReturnStmt,
    ExprStmt,
    IntegerLiteral,
    Identifier,
    Call,
    Unary,
    Binary,
    Assignment,
    IfStmt,
    WhileStmt,
    ForStmt,
    BreakStmt,
    ContinueStmt,
)


class StudentIRGenerator:

    def __init__(self):
        self.code = []
        self.temp_count = 0
        self.label_count = 0
        self.scopes = []
        self.loops = []

    def temp(self):
        self.temp_count += 1
        return f"t{self.temp_count}"

    def label(self, prefix="L"):
        self.label_count += 1
        return f"{prefix}{self.label_count}"

    def emit(self, instruction):
        self.code.append(instruction)

    def enter_scope(self):
        self.scopes.append({})

    def exit_scope(self):
        if self.scopes:
            self.scopes.pop()

    def declare(self, name):
        if not self.scopes:
            self.enter_scope()

        unique_name = (
            f"{name}_s{len(self.scopes)}_"
            f"{sum(len(scope) for scope in self.scopes)}"
        )

        self.scopes[-1][name] = unique_name
        return unique_name

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return name

    def generate(self, program):
        self.code = []
        self.temp_count = 0
        self.label_count = 0
        self.scopes = []
        self.loops = []

        for declaration in program.declarations:
            if (
                isinstance(declaration, FunctionDecl)
                and declaration.body is not None
            ):
                self.generate_function(declaration)

        return "\n".join(self.code)

    def generate_function(self, function):
        self.emit(f"FUNCTION {function.return_type} {function.name}")
        self.enter_scope()

        for index, parameter in enumerate(function.params):
            if parameter.name:
                variable = self.declare(parameter.name)
                self.emit(f"PARAM {index} {variable}")

        self.generate_block(function.body, create_scope=False)

        self.exit_scope()
        self.emit("END FUNCTION")
        self.emit("")

    def generate_block(self, block, create_scope=True):
        if create_scope:
            self.enter_scope()

        for statement in block.statements:
            self.generate_statement(statement)

        if create_scope:
            self.exit_scope()

    def generate_statement(self, statement):

        if isinstance(statement, VarDecl):
            variable = self.declare(statement.name)
            self.emit(f"DECLARE int {variable}")

            if statement.initializer is not None:
                value = self.generate_expression(statement.initializer)
                self.emit(f"{variable} = {value}")

        elif isinstance(statement, Block):
            self.generate_block(statement)

        elif isinstance(statement, ReturnStmt):
            if statement.expression is None:
                self.emit("RETURN")
            else:
                value = self.generate_expression(statement.expression)
                self.emit(f"RETURN {value}")

        elif isinstance(statement, ExprStmt):
            if statement.expression is not None:
                self.generate_expression(statement.expression)

        elif isinstance(statement, IfStmt):
            self.generate_if(statement)

        elif isinstance(statement, WhileStmt):
            self.generate_while(statement)

        elif isinstance(statement, ForStmt):
            self.generate_for(statement)

        elif isinstance(statement, BreakStmt):
            if self.loops:
                self.emit(f"GOTO {self.loops[-1][1]}")

        elif isinstance(statement, ContinueStmt):
            if self.loops:
                self.emit(f"GOTO {self.loops[-1][0]}")

    def generate_if(self, statement):
        then_label = self.label("IF_THEN")
        else_label = self.label("IF_ELSE")
        end_label = self.label("IF_END")

        condition = self.generate_expression(statement.condition)

        self.emit(f"IF {condition} GOTO {then_label}")
        self.emit(f"GOTO {else_label}")

        self.emit(f"LABEL {then_label}")
        self.generate_statement(statement.then_branch)
        self.emit(f"GOTO {end_label}")

        self.emit(f"LABEL {else_label}")

        if statement.else_branch is not None:
            self.generate_statement(statement.else_branch)

        self.emit(f"LABEL {end_label}")

    def generate_while(self, statement):
        condition_label = self.label("WHILE_COND")
        body_label = self.label("WHILE_BODY")
        end_label = self.label("WHILE_END")

        self.emit(f"LABEL {condition_label}")

        condition = self.generate_expression(statement.condition)
        self.emit(f"IF {condition} GOTO {body_label}")
        self.emit(f"GOTO {end_label}")

        self.emit(f"LABEL {body_label}")

        self.loops.append((condition_label, end_label))
        self.generate_statement(statement.body)
        self.loops.pop()

        self.emit(f"GOTO {condition_label}")
        self.emit(f"LABEL {end_label}")

    def generate_for(self, statement):
        self.enter_scope()

        if statement.initializer is not None:
            self.generate_statement(statement.initializer)

        condition_label = self.label("FOR_COND")
        body_label = self.label("FOR_BODY")
        update_label = self.label("FOR_UPDATE")
        end_label = self.label("FOR_END")

        self.emit(f"LABEL {condition_label}")

        if statement.condition is not None:
            condition = self.generate_expression(statement.condition)
            self.emit(f"IF {condition} GOTO {body_label}")
            self.emit(f"GOTO {end_label}")
        else:
            self.emit(f"GOTO {body_label}")

        self.emit(f"LABEL {body_label}")

        self.loops.append((update_label, end_label))
        self.generate_statement(statement.body)
        self.loops.pop()

        self.emit(f"LABEL {update_label}")

        if statement.update is not None:
            self.generate_expression(statement.update)

        self.emit(f"GOTO {condition_label}")
        self.emit(f"LABEL {end_label}")

        self.exit_scope()

    def generate_logical_expression(self, expression):

        result = self.temp()

        true_label = self.label("LOGIC_TRUE")
        false_label = self.label("LOGIC_FALSE")
        end_label = self.label("LOGIC_END")

        left = self.generate_expression(expression.left)

        if expression.operator == "&&":
            right_label = self.label("LOGIC_RIGHT")

            self.emit(f"IF {left} GOTO {right_label}")
            self.emit(f"GOTO {false_label}")

            self.emit(f"LABEL {right_label}")

            right = self.generate_expression(expression.right)

            self.emit(f"IF {right} GOTO {true_label}")
            self.emit(f"GOTO {false_label}")

        elif expression.operator == "||":
            right_label = self.label("LOGIC_RIGHT")

            self.emit(f"IF {left} GOTO {true_label}")
            self.emit(f"GOTO {right_label}")

            self.emit(f"LABEL {right_label}")

            right = self.generate_expression(expression.right)

            self.emit(f"IF {right} GOTO {true_label}")
            self.emit(f"GOTO {false_label}")

        self.emit(f"LABEL {true_label}")
        self.emit(f"{result} = 1")
        self.emit(f"GOTO {end_label}")

        self.emit(f"LABEL {false_label}")
        self.emit(f"{result} = 0")

        self.emit(f"LABEL {end_label}")

        return result

    def generate_expression(self, expression):

        if isinstance(expression, IntegerLiteral):
            return str(expression.value)

        if isinstance(expression, Identifier):
            return self.lookup(expression.name)

        if isinstance(expression, Assignment):
            target = self.lookup(expression.target.name)
            value = self.generate_expression(expression.value)
            self.emit(f"{target} = {value}")
            return target

        if isinstance(expression, Unary):
            operand = self.generate_expression(expression.operand)
            result = self.temp()
            self.emit(f"{result} = {expression.operator} {operand}")
            return result

        if isinstance(expression, Binary):

            if expression.operator in ("&&", "||"):
                return self.generate_logical_expression(expression)

            left = self.generate_expression(expression.left)
            right = self.generate_expression(expression.right)

            result = self.temp()

            self.emit(
                f"{result} = {left} {expression.operator} {right}"
            )

            return result

        if isinstance(expression, Call):
            arguments = []

            for argument in expression.arguments:
                arguments.append(
                    self.generate_expression(argument)
                )

            for index, argument in enumerate(arguments):
                self.emit(f"ARG {index} {argument}")

            result = self.temp()

            self.emit(
                f"{result} = CALL {expression.name}, {len(arguments)}"
            )

            return result

        raise ValueError(
            f"Unsupported expression: {type(expression).__name__}"
        )
