# Member 3 Documentation
## Student Intermediate Representation and QBE Code Generation

**Project:** C Minor Compiler  
**Responsibility:** Member 3  
**Backend:** QBE  
**Target:** amd64_sysv  
**QBE Version:** 1.2-3build1

---

## 1. Introduction

This document describes the Student Intermediate Representation (Student IR) and the QBE code-generation components implemented for the C Minor Compiler.

The purpose of this component is to convert the Abstract Syntax Tree (AST) into a documented and inspectable intermediate representation, then translate that representation into QBE Intermediate Language (QBE IL).

The compiler follows this pipeline:

Source Code → AST → Student IR → QBE IL → Assembly → Object File → Executable

The Student IR is an independent intermediate representation. It is not the AST and is not QBE IL.

## 2. Implementation Files

The main implementation files are:

| File | Responsibility |
|---|---|
| `student_ir.py` | Generates Student IR from the AST |
| `student_ir_to_qbe.py` | Translates Student IR into QBE IL |
| `main.py` | Integrates the compilation pipeline and provides CLI options |

## 3. Student IR Design

Student IR is a simplified, inspectable intermediate representation designed for the C Minor Compiler.

It represents program operations using instructions such as:

- Function declarations and boundaries
- Parameter declarations
- Variable declarations
- Assignments
- Arithmetic operations
- Comparison operations
- Logical operations
- Labels and jumps
- Function calls
- Return statements

Temporary variables are used to store intermediate expression results.

## 4. Student IR Instruction Format

### 4.1 Function Boundaries

Syntax:

`FUNCTION return_type function_name`

`END FUNCTION`

These instructions identify the beginning and end of a function.

Example:

`FUNCTION int main`

`RETURN 0`

`END FUNCTION`

### 4.2 Parameters

Syntax:

`PARAM parameter_index parameter_name`

Parameters are assigned indexed positions and unique variable identities.

Example:

`PARAM 0 a_s1_0`

`PARAM 1 b_s1_1`

### 4.3 Variable Declarations

Syntax:

`DECLARE data_type variable_name`

This instruction represents a local variable declaration.

### 4.4 Assignments and Arithmetic

Syntax:

`destination = expression`

Arithmetic operations include:

- Addition (+)
- Subtraction (-)
- Multiplication (*)
- Division (/)
- Remainder (%)

Example:

`t1 = a_s1_0 + b_s1_1`

`t2 = t1 * 2`

### 4.5 Comparison and Logical Operations

The IR supports comparison operations:

- Equal (==)
- Not equal (!=)
- Less than (<)
- Less than or equal (<=)
- Greater than (>)
- Greater than or equal (>=)

Logical operations include AND (&&), OR (||), and logical NOT (!).

Logical expressions are lowered using control flow and normalized to Boolean values of 0 or 1.

### 4.6 Control Flow

Labels and jump instructions represent program control flow.

The IR uses:

- `LABEL` to identify control-flow destinations.
- `GOTO` to transfer control.
- `IF` to represent conditional branching.

These instructions support conditional statements and loops.

The generator also handles `break` and `continue` through loop-related control-flow destinations.

### 4.7 Function Calls

Function arguments are represented using:

`ARG argument_index value`

Function calls use:

`destination = CALL function_name, argument_count`

Example:

`ARG 0 10`

`ARG 1 20`

`t1 = CALL add, 2`

### 4.8 Return Statements

Syntax:

`RETURN value`

A return instruction represents the value returned from a function.

Void functions may use a return without a value.

## 5. Variable Identity and Temporary Values

The Student IR generator uses unique variable identities to distinguish variables in different scopes.

For example:

- `a_s1_0`
- `a_s2_1`

Temporary values are generated to hold intermediate calculations.

Examples:

- `t1`
- `t2`
- `t3`

This allows expressions to be represented as individual operations.

## 6. Control-Flow Handling

The Student IR generator supports:

- If statements
- If-else statements
- While loops
- For loops
- Break statements
- Continue statements
- Early returns
- Recursive function calls
- Short-circuit logical evaluation

Labels and jumps represent the flow between basic control-flow destinations.

## 7. QBE Code Generation

The `student_ir_to_qbe.py` module translates Student IR instructions into QBE IL.

The translator performs the following mappings:

| Student IR operation | QBE IL operation |
|---|---|
| Addition | `add` |
| Subtraction | `sub` |
| Multiplication | `mul` |
| Division | `div` |
| Remainder | `rem` |
| Equality | `ceqw` |
| Inequality | `cnew` |
| Less than | `csltw` |
| Less than or equal | `cslew` |
| Greater than | `csgtw` |
| Greater than or equal | `csgew` |

The backend uses QBE's 32-bit word type (`w`) for integer values.

Local variables are represented using stack slots with `alloc4`, and variable reads and writes use `loadw` and `storew`.

Function calls, parameters, branches, labels, and return instructions are also translated.

## 8. Compilation Pipeline

The complete backend pipeline consists of the following stages:

1. The source program is processed by the lexer and parser.
2. The AST is analyzed by the semantic analyzer.
3. `StudentIRGenerator` generates Student IR.
4. `StudentIRToQBE` translates Student IR into QBE IL.
5. QBE generates assembly for the `amd64_sysv` target.
6. GCC assembles the generated assembly into an object file.
7. GCC links the object file into an executable.

The compiler does not use GCC to compile the original C Minor source code.


## 9. Command-Line Interface

The compiler provides the following command-line options:

| Command | Purpose |
|---|---|
| `--dump-tokens` | Displays generated tokens |
| `--dump-ast` | Displays the Abstract Syntax Tree |
| `--dump-symbols` | Displays symbol table information |
| `--dump-student-ir` | Displays Student IR |
| `--emit-student-ir` | Saves Student IR to a file |
| `--dump-ir` | Displays QBE IL |
| `--emit-ir` | Saves QBE IL |
| `--emit-asm` | Generates assembly |
| `--build` | Builds an executable |
| `--check` | Checks the source program |
| `--capabilities` | Displays backend capabilities |
| `--version` | Displays compiler version |
| `--help` | Displays available command-line options |

Example commands:

```bash
python3 main.py test.c --dump-student-ir
python3 main.py test.c --dump-ir
python3 main.py test.c --emit-asm
python3 main.py test.c --build
python3 main.py --capabilities
```


## 10. Testing and Verification

The following tests have been performed during development:

- Basic arithmetic
- Function calls
- Six function parameters
- Recursive functions
- Mutual recursion
- Function prototypes
- Void functions
- Variable shadowing
- For loops
- Break and continue
- Short-circuit logical operations
- Signed arithmetic
- Signed division and remainder
- Comparisons
- Deterministic Student IR generation
- QBE assembly generation
- Object file generation
- Executable generation
- Backend failure handling and temporary-file cleanup

The six-parameter function test produced the expected exit code of 21.

The signed arithmetic test returned -7, observed as exit code 249 on Linux.

## 11. Backend Configuration

The selected backend is QBE.

- Backend: QBE
- Installed package version: 1.2-3build1
- Target: amd64_sysv
- Assembly output: `.s`
- Object output: `.o`
- Executable output: `_program`

The installed QBE version is documented as 1.2-3build1. The SRS references QBE 1.3; the installed version and compatibility testing should therefore be reported accurately.

## 12. Conclusion

The Member 3 implementation provides a separate Student IR representation and a custom translation process from Student IR to QBE IL.

The backend supports the tested arithmetic operations, function calls, parameters, control flow, and return values. It also integrates QBE assembly generation with GCC object-file generation and executable linking.

This component forms the intermediate representation and backend code-generation part of the C Minor Compiler project.