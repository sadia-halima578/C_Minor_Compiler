
import argparse
import sys
import os
import shutil
import subprocess
import tempfile
from dataclasses import fields, is_dataclass

from lexer import Lexer
from parser import Parser
from semantic_analyzer import SemanticAnalyzer
from student_ir import StudentIRGenerator
from student_ir_to_qbe import StudentIRToQBE
from diagnostics import CompilerError

VERSION = "1.8.0"
BACKEND = "QBE"
BACKEND_TARGET = "amd64_sysv"


def read_source_file(filename):
    try:
        with open(filename, "r", encoding="utf-8") as file:
            return file.read()

    except FileNotFoundError:
        raise CompilerError(
            f"Source file '{filename}' not found", 0, 0, "E100"
        )

    except UnicodeDecodeError:
        raise CompilerError(
            "Source file is not valid UTF-8", 0, 0, "E101"
        )

    except OSError as error:
        raise CompilerError(
            f"Cannot read source file: {error}", 0, 0, "E102"
        )


def generate_qbe_assembly(qbe_path, ir_file, asm_file):
    output_directory = os.path.dirname(os.path.abspath(asm_file))

    file_descriptor, temporary_file = tempfile.mkstemp(
        prefix=".cminor_",
        suffix=".s.tmp",
        dir=output_directory
    )
    os.close(file_descriptor)

    try:
        subprocess.run(
            [
                qbe_path,
                "-t",
                BACKEND_TARGET,
                "-o",
                temporary_file,
                ir_file
            ],
            check=True
        )

        if not os.path.isfile(temporary_file):
            raise OSError("QBE did not generate an assembly file.")

        os.replace(temporary_file, asm_file)

    finally:
        if os.path.exists(temporary_file):
            os.remove(temporary_file)


def display_capabilities():
    print("========== C MINOR COMPILER CAPABILITIES ==========")
    print(f"Compiler version: {VERSION}")
    print(f"Selected backend: {BACKEND}")
    print(f"Backend target: {BACKEND_TARGET}")
    print("Student IR generation: Supported")
    print("Student IR to QBE IL: Supported")
    print("QBE IL to assembly: Supported")
    print("Assembly to object file: Supported")
    print("Object file to executable: Supported")
    print("Backend selection: QBE only")
    print("===================================================")


def display_tokens(tokens):
    print("\n========== TOKEN LIST ==========")

    for token in tokens:
        print(
            f"Type: {token.kind.name:<15} "
            f"Value: {token.lexeme:<10} "
            f"Line: {token.line:<5} "
            f"Column: {token.column:<5} "
            f"Source: {token.source_path}"
        )

    print("========== END OF TOKENS ==========")


def format_value(value):
    if value is None:
        return "None"

    if isinstance(value, list):
        return f"[{len(value)} items]"

    return str(value)


def display_ast(node, prefix="", is_last=True):
    if node is None:
        return

    if isinstance(node, list):
        for index, item in enumerate(node):
            display_ast(item, prefix, index == len(node) - 1)
        return

    if not is_dataclass(node):
        print(prefix + str(node))
        return

    node_name = type(node).__name__
    details = []

    for field in fields(node):
        if field.name == "span":
            continue

        value = getattr(node, field.name)

        if not is_dataclass(value) and not isinstance(value, list):
            details.append(f"{field.name}={format_value(value)}")

    detail_text = ", ".join(details)
    label = node_name

    if detail_text:
        label += f" ({detail_text})"

    connector = "└── " if is_last else "├── "
    print(prefix + connector + label)

    children = []

    for field in fields(node):
        if field.name == "span":
            continue

        value = getattr(node, field.name)

        if is_dataclass(value) or isinstance(value, list):
            if value is not None:
                children.append(value)

    child_prefix = prefix + ("    " if is_last else "│   ")

    for index, child in enumerate(children):
        display_ast(
            child,
            child_prefix,
            index == len(children) - 1
        )


def main():
    cli_parser = argparse.ArgumentParser(
        description="C Minor Compiler",
        epilog="Example: python3 main.py test.c --build"
    )

    cli_parser.add_argument("source", nargs="?")
    cli_parser.add_argument("--dump-tokens", action="store_true")
    cli_parser.add_argument("--dump-ast", action="store_true")
    cli_parser.add_argument("--dump-symbols", action="store_true")
    cli_parser.add_argument("--dump-ir", action="store_true")
    cli_parser.add_argument("--dump-student-ir", action="store_true")
    cli_parser.add_argument("--emit-student-ir", action="store_true")
    cli_parser.add_argument("--emit-ir", action="store_true")
    cli_parser.add_argument("--emit-asm", action="store_true")
    cli_parser.add_argument("--build", action="store_true")
    cli_parser.add_argument("--check", action="store_true")
    cli_parser.add_argument("--capabilities", action="store_true")

    cli_parser.add_argument(
        "--version",
        action="version",
        version=f"C Minor Compiler Version {VERSION}"
    )

    args = cli_parser.parse_args()

    if args.capabilities:
        display_capabilities()
        return 0

    if not args.source:
        cli_parser.print_help()
        return 0

    if not (
        args.dump_tokens
        or args.dump_ast
        or args.dump_symbols
        or args.dump_ir
        or args.dump_student_ir
        or args.emit_student_ir
        or args.emit_ir
        or args.emit_asm
        or args.build
        or args.check
    ):
        args.check = True

    try:
        source_code = read_source_file(args.source)

        lexer = Lexer(source_code, args.source)
        tokens = lexer.tokenize()

        if args.dump_tokens:
            display_tokens(tokens)

        syntax_tree = Parser(tokens).parse_program()

        analyzer = SemanticAnalyzer()
        symbol_table = analyzer.analyze(syntax_tree)

        if args.dump_ast:
            print("\n========== ABSTRACT SYNTAX TREE ==========")
            display_ast(syntax_tree)
            print("========== END OF AST ==========")

        if args.dump_symbols:
            print(symbol_table.dump())

        base_name = os.path.splitext(args.source)[0]

        student_ir_file = base_name + ".ir"
        ir_file = base_name + ".ssa"
        asm_file = base_name + ".s"
        object_file = base_name + ".o"
        executable_file = base_name + "_program"

        needs_backend = (
            args.dump_ir
            or args.emit_ir
            or args.emit_asm
            or args.build
        )

        needs_student_ir = (
            args.dump_student_ir
            or args.emit_student_ir
            or needs_backend
        )

        student_ir_code = None

        if needs_student_ir:
            student_ir_code = StudentIRGenerator().generate(syntax_tree)

        if args.dump_student_ir:
            print(
                "\n========== STUDENT INTERMEDIATE REPRESENTATION =========="
            )
            print(student_ir_code)
            print("========== END OF STUDENT IR ==========")

        if args.emit_student_ir:
            with open(student_ir_file, "w", encoding="utf-8") as file:
                file.write(student_ir_code)

            print(f"\nStudent IR generated: {student_ir_file}")

        ir_code = None

        if needs_backend:
            ir_code = StudentIRToQBE().translate(student_ir_code)

        if args.dump_ir:
            print("\n========== QBE INTERMEDIATE REPRESENTATION ==========")
            print(ir_code)
            print("========== END OF QBE IR ==========")

        if args.emit_ir or args.emit_asm or args.build:
            with open(student_ir_file, "w", encoding="utf-8") as file:
                file.write(student_ir_code)

            with open(ir_file, "w", encoding="utf-8") as file:
                file.write(ir_code)

            print(f"\nStudent IR generated: {student_ir_file}")
            print(f"QBE IL generated: {ir_file}")

        if args.emit_asm or args.build:
            qbe_path = shutil.which("qbe")

            if not qbe_path:
                print(
                    "Error: QBE is not installed or not in PATH.",
                    file=sys.stderr
                )
                return 1

            generate_qbe_assembly(qbe_path, ir_file, asm_file)

            print(f"QBE assembly generated: {asm_file}")

        if args.build:
            gcc_path = shutil.which("gcc")

            if not gcc_path:
                print(
                    "Error: GCC is not installed or not in PATH.",
                    file=sys.stderr
                )
                return 1

            subprocess.run(
                [
                    gcc_path,
                    "-c",
                    asm_file,
                    "-o",
                    object_file
                ],
                check=True
            )

            print(f"Object file generated: {object_file}")

            subprocess.run(
                [
                    gcc_path,
                    "-no-pie",
                    object_file,
                    "-o",
                    executable_file
                ],
                check=True
            )

            print(f"Executable generated: {executable_file}")

        if args.check:
            print("\nLexical analysis successful.")
            print("Syntax analysis successful.")
            print("Semantic analysis successful.")
            print("No compilation errors found.")

        return 0

    except CompilerError as error:
        print(error, file=sys.stderr)
        return 1

    except (ValueError, KeyError) as error:
        print(f"IR generation error: {error}", file=sys.stderr)
        return 1

    except subprocess.CalledProcessError as error:
        print(
            f"External compiler command failed: {error}",
            file=sys.stderr
        )
        return 1

    except OSError as error:
        print(f"Compilation error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
