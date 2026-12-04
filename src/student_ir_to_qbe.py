
import argparse
import re
from pathlib import Path


BINARY_OPERATIONS = {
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


class StudentIRToQBE:

    def __init__(self):
        self.temp_count = 0
        self.lines = []
        self.variables = {}
        self.arguments = {}
        self.function_returns = {}
        self.return_type = "int"
        self.terminated = False

    def emit(self, instruction):
        self.lines.append("    " + instruction)

    def new_load(self):
        name = f"%load{self.temp_count}"
        self.temp_count += 1
        return name

    def get_value(self, value):
        value = value.strip()

        if re.fullmatch(r"-?\d+", value):
            return value

        if re.fullmatch(r"%t\d+", value):
            return value

        if re.fullmatch(r"t\d+", value):
            return "%" + value

        if value in self.variables:
            result = self.new_load()
            self.emit(f"{result} =w loadw {self.variables[value]}")
            return result

        raise ValueError(f"Unknown Student IR value: {value}")

    def translate(self, ir_text):
        raw_functions = []
        current_function = None

        for raw_line in ir_text.splitlines():
            line = raw_line.strip()

            if not line:
                continue

            if line.startswith("FUNCTION "):
                if current_function is not None:
                    raise ValueError("Nested FUNCTION declaration found")
                current_function = [line]

            elif current_function is not None:
                current_function.append(line)

                if line == "END FUNCTION":
                    raw_functions.append(current_function)
                    current_function = None

        if current_function is not None:
            raise ValueError("Missing END FUNCTION")

        if not raw_functions:
            raise ValueError("No functions found in Student IR")

        for function in raw_functions:
            header = function[0].split()

            if len(header) != 3:
                raise ValueError(f"Invalid function header: {function[0]}")

            self.function_returns[header[2]] = header[1]

        output = []

        for function in raw_functions:
            output.extend(self.translate_function(function))

        return "\n".join(output) + "\n"

    def translate_function(self, function):
        header = function[0].split()
        self.return_type = header[1]
        function_name = header[2]
        body = function[1:-1]

        self.variables = {}
        self.arguments = {}
        self.temp_count = 0
        self.lines = []
        self.terminated = False

        for line in body:
            match = re.fullmatch(r"PARAM\s+(\d+)\s+(\w+)", line)

            if match:
                self.arguments[int(match.group(1))] = match.group(2)

        for line in body:
            match = re.fullmatch(r"DECLARE\s+\w+\s+(\w+)", line)

            if match:
                variable = match.group(1)

                if variable not in self.variables:
                    self.variables[variable] = f"%v{len(self.variables)}"

        for index in sorted(self.arguments):
            variable = self.arguments[index]

            if variable not in self.variables:
                self.variables[variable] = f"%v{len(self.variables)}"

        parameter_count = len(self.arguments)
        parameter_list = ", ".join(
            f"w %arg{i}" for i in range(parameter_count)
        )

        if self.return_type == "void":
            function_header = (
                f"export function ${function_name}({parameter_list}) {{"
            )
        else:
            function_header = (
                f"export function w ${function_name}({parameter_list}) {{"
            )

        output = [function_header, "@start"]

        for slot in self.variables.values():
            output.append(f"    {slot} =l alloc4 4")

        for index in sorted(self.arguments):
            variable = self.arguments[index]
            output.append(
                f"    storew %arg{index}, {self.variables[variable]}"
            )

        index = 0

        while index < len(body):
            line = body[index]

            if self.terminated and not line.startswith("LABEL "):
                index += 1
                continue

            if line.startswith("DECLARE ") or line.startswith("PARAM "):
                index += 1
                continue

            if line.startswith("LABEL "):
                label = line.split(maxsplit=1)[1]

                if not self.terminated:
                    self.emit(f"jmp @{label}")

                self.lines.append(f"@{label}")
                self.terminated = False
                index += 1
                continue

            if line.startswith("IF "):
                match = re.fullmatch(
                    r"IF\s+(.+?)\s+GOTO\s+(\w+)", line
                )

                if not match:
                    raise ValueError(f"Invalid IF instruction: {line}")

                if index + 1 >= len(body):
                    raise ValueError("IF instruction is missing its GOTO")

                next_match = re.fullmatch(
                    r"GOTO\s+(\w+)", body[index + 1]
                )

                if not next_match:
                    raise ValueError("IF must be followed by GOTO")

                condition = self.get_value(match.group(1))
                true_label = match.group(2)
                false_label = next_match.group(1)

                self.emit(
                    f"jnz {condition}, @{true_label}, @{false_label}"
                )

                self.terminated = True
                index += 2
                continue

            if line.startswith("GOTO "):
                label = line.split(maxsplit=1)[1]
                self.emit(f"jmp @{label}")
                self.terminated = True
                index += 1
                continue

            if line.startswith("RETURN"):
                parts = line.split(maxsplit=1)

                if len(parts) == 1:
                    self.emit("ret")
                else:
                    value = self.get_value(parts[1])
                    self.emit(f"ret {value}")

                self.terminated = True
                index += 1
                continue

            if line.startswith("ARG "):
                match = re.fullmatch(r"ARG\s+(\d+)\s+(.+)", line)

                if not match:
                    raise ValueError(f"Invalid ARG instruction: {line}")

                self.arguments[int(match.group(1))] = match.group(2)
                index += 1
                continue

            assignment = re.fullmatch(r"(\w+)\s*=\s*(.+)", line)

            if assignment:
                destination = assignment.group(1)
                expression = assignment.group(2).strip()

                if expression.startswith("CALL "):
                    match = re.fullmatch(
                        r"CALL\s+(\w+)\s*,\s*(\d+)", expression
                    )

                    if not match:
                        raise ValueError(f"Invalid CALL instruction: {line}")

                    called_function = match.group(1)
                    argument_count = int(match.group(2))

                    if called_function not in self.function_returns:
                        raise ValueError(
                            f"Unknown function: {called_function}"
                        )

                    call_arguments = []

                    for argument_index in range(argument_count):
                        if argument_index not in self.arguments:
                            raise ValueError(
                                f"Missing argument {argument_index} "
                                f"for {called_function}"
                            )

                        value = self.get_value(
                            self.arguments[argument_index]
                        )
                        call_arguments.append(f"w {value}")

                    call_text = (
                        f"call ${called_function}"
                        f"({', '.join(call_arguments)})"
                    )

                    if self.function_returns[called_function] == "void":
                        self.emit(call_text)
                    else:
                        self.emit(f"%{destination} =w {call_text}")

                    self.arguments = {}
                    index += 1
                    continue

                binary_match = re.fullmatch(
                    r"(.+?)\s*(==|!=|<=|>=|[+\-*/%<>])\s*(.+)",
                    expression
                )

                if binary_match:
                    left = self.get_value(binary_match.group(1))
                    operator = binary_match.group(2)
                    right = self.get_value(binary_match.group(3))
                    operation = BINARY_OPERATIONS[operator]

                    self.emit(
                        f"%{destination} =w {operation} {left}, {right}"
                    )

                    index += 1
                    continue

                unary_match = re.fullmatch(
                    r"([!+\-])\s*(.+)", expression
                )

                if unary_match:
                    operator = unary_match.group(1)
                    operand = self.get_value(unary_match.group(2))

                    if operator == "-":
                        self.emit(
                            f"%{destination} =w sub 0, {operand}"
                        )
                    elif operator == "!":
                        self.emit(
                            f"%{destination} =w ceqw {operand}, 0"
                        )
                    else:
                        self.emit(
                            f"%{destination} =w add 0, {operand}"
                        )

                    index += 1
                    continue

                value = self.get_value(expression)

                if re.fullmatch(r"t\d+", destination):
                    self.emit(f"%{destination} =w copy {value}")
                else:
                    if destination not in self.variables:
                        raise ValueError(
                            f"Undeclared variable: {destination}"
                        )

                    self.emit(
                        f"storew {value}, {self.variables[destination]}"
                    )

                index += 1
                continue

            raise ValueError(
                f"Unsupported Student IR instruction: {line}"
            )

        if not self.terminated:
            if self.return_type == "void":
                self.emit("ret")
            else:
                raise ValueError(
                    f"Function {function_name} may finish without returning"
                )

        output.extend(self.lines)
        output.append("}")

        return output


def main():
    parser = argparse.ArgumentParser(
        description="Translate Student IR into QBE IL"
    )

    parser.add_argument("input", help="Input Student IR file")
    parser.add_argument(
        "-o",
        "--output",
        default="output.ssa",
        help="Output QBE IL file"
    )

    args = parser.parse_args()

    try:
        ir_text = Path(args.input).read_text(encoding="utf-8")
        qbe_code = StudentIRToQBE().translate(ir_text)

        Path(args.output).write_text(
            qbe_code,
            encoding="utf-8"
        )

        print(f"QBE IL generated: {args.output}")

    except (OSError, ValueError) as error:
        print(f"Translation error: {error}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
