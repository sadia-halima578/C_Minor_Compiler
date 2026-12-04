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


class IRGenerator:

    def __init__(self):
        self.instructions = []
        self.temp_count = 0
        self.variable_count = 0
        self.label_count = 0
        self.variables = {}
        self.loop_stack = []
        self.function_returns = {}

    def new_temp(self):
        temp = f"%t{self.temp_count}"
        self.temp_count += 1
        return temp

    def new_variable(self):
        variable = f"%v{self.variable_count}"
        self.variable_count += 1
        return variable

    def new_label(self, prefix="label"):
        label = f"@{prefix}{self.label_count}"
        self.label_count += 1
        return label

    def generate(self, program):
        if not isinstance(program, Program):
            raise TypeError("Expected a Program AST node")

        self.instructions = []
        self.temp_count = 0
        self.variable_count = 0
        self.label_count = 0
        self.variables = {}
        self.loop_stack = []

        self.function_returns = {
            declaration.name: declaration.return_type
            for declaration in program.declarations
            if isinstance(declaration, FunctionDecl)
        }

        for declaration in program.declarations:
            if isinstance(declaration, FunctionDecl):
                if declaration.body is not None:
                    self.generate_function(declaration)

        return "\n".join(self.instructions) + "\n"

    def generate_function(self, function):
        self.variables = {}
        self.loop_stack = []

        parameter_names = []
        parameter_slots = []

        for index, param in enumerate(function.params):
            parameter_name = f"%arg{index}"
            parameter_names.append(f"w {parameter_name}")

            if param.name is not None:
                slot = self.new_variable()
                self.variables[param.name] = slot
                parameter_slots.append((parameter_name, slot))

        parameters = ", ".join(parameter_names)

        if function.return_type == "void":
            self.instructions.append(
                f"export function ${function.name}({parameters}) {{"
            )
        else:
            self.instructions.append(
                f"export function w ${function.name}({parameters}) {{"
            )

        self.instructions.append("@start")

        if function.body is not None:
            self.allocate_variables(function.body)

            for parameter_name, slot in parameter_slots:
                self.instructions.append(
                    f"    {slot} =l alloc4 4"
                )
                self.instructions.append(
                    f"    storew {parameter_name}, {slot}"
                )

            self.generate_block(function.body)

            if (
                function.return_type == "void"
                and not self.block_terminates(function.body)
            ):
                self.instructions.append("    ret")

        self.instructions.append("}")
        self.instructions.append("")

    def allocate_variables(self, node):

        if isinstance(node, VarDecl):
            if node.name not in self.variables:
                slot = self.new_variable()
                self.variables[node.name] = slot

                self.instructions.append(
                    f"    {slot} =l alloc4 4"
                )

        elif isinstance(node, Block):
            for statement in node.statements:
                self.allocate_variables(statement)

        elif isinstance(node, IfStmt):
            self.allocate_variables(node.then_branch)

            if node.else_branch is not None:
                self.allocate_variables(node.else_branch)

        elif isinstance(node, WhileStmt):
            self.allocate_variables(node.body)

        elif isinstance(node, ForStmt):
            if isinstance(node.initializer, VarDecl):
                self.allocate_variables(node.initializer)

            self.allocate_variables(node.body)

    def generate_variable_declaration(self, declaration):
        slot = self.variables[declaration.name]

        if declaration.initializer is not None:
            value = self.generate_expression(declaration.initializer)

            self.instructions.append(
                f"    storew {value}, {slot}"
            )

    def generate_block(self, block):
        for statement in block.statements:
            self.generate_statement(statement)

            if self.statement_terminates(statement):
                break

    def block_terminates(self, block):
        if not block.statements:
            return False

        return self.statement_terminates(block.statements[-1])

    def statement_terminates(self, statement):

        if isinstance(statement, (ReturnStmt, BreakStmt, ContinueStmt)):
            return True

        if isinstance(statement, Block):
            return self.block_terminates(statement)

        if isinstance(statement, IfStmt):
            return (
                statement.else_branch is not None
                and self.statement_terminates(statement.then_branch)
                and self.statement_terminates(statement.else_branch)
            )

        return False

    def generate_statement(self, statement):

        if isinstance(statement, VarDecl):
            self.generate_variable_declaration(statement)
            return

        if isinstance(statement, Block):
            self.generate_block(statement)
            return

        if isinstance(statement, ReturnStmt):
            if statement.expression is None:
                self.instructions.append("    ret")
            else:
                value = self.generate_expression(statement.expression)
                self.instructions.append(f"    ret {value}")
            return

        if isinstance(statement, ExprStmt):
            if statement.expression is not None:
                self.generate_expression(statement.expression)
            return

        if isinstance(statement, IfStmt):
            self.generate_if_statement(statement)
            return

        if isinstance(statement, WhileStmt):
            self.generate_while_statement(statement)
            return

        if isinstance(statement, ForStmt):
            self.generate_for_statement(statement)
            return

        if isinstance(statement, BreakStmt):
            if not self.loop_stack:
                raise ValueError("'break' used outside a loop")

            break_label, _ = self.loop_stack[-1]
            self.instructions.append(f"    jmp {break_label}")
            return

        if isinstance(statement, ContinueStmt):
            if not self.loop_stack:
                raise ValueError("'continue' used outside a loop")

            _, continue_label = self.loop_stack[-1]
            self.instructions.append(f"    jmp {continue_label}")
            return

        raise NotImplementedError(
            f"Unsupported statement: {type(statement).__name__}"
        )

    def generate_if_statement(self, statement):
        condition = self.generate_expression(statement.condition)

        then_label = self.new_label("then")
        else_label = self.new_label("else")
        end_label = self.new_label("end")

        if statement.else_branch is not None:

            self.instructions.append(
                f"    jnz {condition}, {then_label}, {else_label}"
            )

            self.instructions.append(then_label)
            self.generate_statement(statement.then_branch)

            then_terminates = self.statement_terminates(
                statement.then_branch
            )

            if not then_terminates:
                self.instructions.append(f"    jmp {end_label}")

            self.instructions.append(else_label)
            self.generate_statement(statement.else_branch)

            else_terminates = self.statement_terminates(
                statement.else_branch
            )

            if not else_terminates:
                self.instructions.append(f"    jmp {end_label}")

            if not (then_terminates and else_terminates):
                self.instructions.append(end_label)

        else:

            self.instructions.append(
                f"    jnz {condition}, {then_label}, {end_label}"
            )

            self.instructions.append(then_label)
            self.generate_statement(statement.then_branch)

            if not self.statement_terminates(statement.then_branch):
                self.instructions.append(f"    jmp {end_label}")

            self.instructions.append(end_label)

    def generate_while_statement(self, statement):
        condition_label = self.new_label("while_cond")
        body_label = self.new_label("while_body")
        end_label = self.new_label("while_end")

        self.instructions.append(f"    jmp {condition_label}")
        self.instructions.append(condition_label)

        condition = self.generate_expression(statement.condition)

        self.instructions.append(
            f"    jnz {condition}, {body_label}, {end_label}"
        )

        self.instructions.append(body_label)

        self.loop_stack.append((end_label, condition_label))
        self.generate_statement(statement.body)
        self.loop_stack.pop()

        if not self.statement_terminates(statement.body):
            self.instructions.append(f"    jmp {condition_label}")

        self.instructions.append(end_label)

    def generate_for_statement(self, statement):

        if isinstance(statement.initializer, VarDecl):
            self.generate_variable_declaration(statement.initializer)

        elif statement.initializer is not None:
            self.generate_expression(statement.initializer)

        condition_label = self.new_label("for_cond")
        body_label = self.new_label("for_body")
        update_label = self.new_label("for_update")
        end_label = self.new_label("for_end")

        self.instructions.append(f"    jmp {condition_label}")
        self.instructions.append(condition_label)

        if statement.condition is not None:
            condition = self.generate_expression(statement.condition)

            self.instructions.append(
                f"    jnz {condition}, {body_label}, {end_label}"
            )
        else:
            self.instructions.append(f"    jmp {body_label}")

        self.instructions.append(body_label)

        self.loop_stack.append((end_label, update_label))
        self.generate_statement(statement.body)
        self.loop_stack.pop()

        if not self.statement_terminates(statement.body):
            self.instructions.append(f"    jmp {update_label}")

        self.instructions.append(update_label)

        if statement.update is not None:
            self.generate_expression(statement.update)

        self.instructions.append(f"    jmp {condition_label}")
        self.instructions.append(end_label)

    def generate_logical_expression(self, expression):

        left = self.generate_expression(expression.left)

        result_slot = self.new_variable()
        self.instructions.append(
            f"    {result_slot} =l alloc4 4"
        )

        true_label = self.new_label("logic_true")
        false_label = self.new_label("logic_false")
        end_label = self.new_label("logic_end")

        if expression.operator == "&&":

            self.instructions.append(
                f"    jnz {left}, {true_label}, {false_label}"
            )

            self.instructions.append(false_label)
            self.instructions.append(
                f"    storew 0, {result_slot}"
            )
            self.instructions.append(f"    jmp {end_label}")

            self.instructions.append(true_label)

            right = self.generate_expression(expression.right)
            result = self.new_temp()

            self.instructions.append(
                f"    {result} =w cnew {right}, 0"
            )
            self.instructions.append(
                f"    storew {result}, {result_slot}"
            )
            self.instructions.append(f"    jmp {end_label}")

        elif expression.operator == "||":

            self.instructions.append(
                f"    jnz {left}, {true_label}, {false_label}"
            )

            self.instructions.append(true_label)
            self.instructions.append(
                f"    storew 1, {result_slot}"
            )
            self.instructions.append(f"    jmp {end_label}")

            self.instructions.append(false_label)

            right = self.generate_expression(expression.right)
            result = self.new_temp()

            self.instructions.append(
                f"    {result} =w cnew {right}, 0"
            )
            self.instructions.append(
                f"    storew {result}, {result_slot}"
            )
            self.instructions.append(f"    jmp {end_label}")

        self.instructions.append(end_label)

        final_result = self.new_temp()
        self.instructions.append(
            f"    {final_result} =w loadw {result_slot}"
        )

        return final_result

    def generate_expression(self, expression):

        if isinstance(expression, IntegerLiteral):
            return str(expression.value)

        if isinstance(expression, Unary):
            operand = self.generate_expression(expression.operand)

            if expression.operator == "+":
                return operand

            result = self.new_temp()

            if expression.operator == "-":
                self.instructions.append(
                    f"    {result} =w sub 0, {operand}"
                )

            elif expression.operator == "!":
                self.instructions.append(
                    f"    {result} =w ceqw {operand}, 0"
                )

            else:
                raise NotImplementedError(
                    f"Unsupported unary operator: {expression.operator}"
                )

            return result

        if isinstance(expression, Identifier):
            if expression.name not in self.variables:
                raise ValueError(
                    f"Undefined IR variable: {expression.name}"
                )

            result = self.new_temp()
            slot = self.variables[expression.name]

            self.instructions.append(
                f"    {result} =w loadw {slot}"
            )

            return result

        if isinstance(expression, Assignment):

            if not isinstance(expression.target, Identifier):
                raise NotImplementedError(
                    "Only simple variable assignments are supported"
                )

            name = expression.target.name

            if name not in self.variables:
                raise ValueError(
                    f"Undefined IR variable: {name}"
                )

            value = self.generate_expression(expression.value)
            slot = self.variables[name]

            self.instructions.append(
                f"    storew {value}, {slot}"
            )

            return value

        if isinstance(expression, Call):
            arguments = []

            for argument in expression.arguments:
                value = self.generate_expression(argument)
                arguments.append(f"w {value}")

            argument_list = ", ".join(arguments)
            return_type = self.function_returns.get(
                expression.name, "int"
            )

            if return_type == "void":
                self.instructions.append(
                    f"    call ${expression.name}({argument_list})"
                )
                return None

            result = self.new_temp()

            self.instructions.append(
                f"    {result} =w call ${expression.name}({argument_list})"
            )

            return result

        if isinstance(expression, Binary):

            if expression.operator in ("&&", "||"):
                return self.generate_logical_expression(expression)

            left = self.generate_expression(expression.left)
            right = self.generate_expression(expression.right)

            operations = {
                "+": "add",
                "-": "sub",
                "*": "mul",
                "/": "div",
                "%": "rem",
                "==": "ceqw",
                "!=": "cnew",
                "<": "csltw",
                "<=": "cslew",
                ">": "csgtw",
                ">=": "csgew",
            }

            operation = operations.get(expression.operator)

            if operation is None:
                raise NotImplementedError(
                    f"Unsupported operator: {expression.operator}"
                )

            result = self.new_temp()

            self.instructions.append(
                f"    {result} =w {operation} {left}, {right}"
            )

            return result

        raise NotImplementedError(
            f"Unsupported expression: {type(expression).__name__}"
        )