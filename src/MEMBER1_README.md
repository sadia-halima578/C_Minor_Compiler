
# Member 1 - Lexer and CLI Manager

## Responsibilities
- Token definitions
- Lexical analysis
- Keyword and operator recognition
- Identifier recognition
- Integer literal validation
- Comment handling
- Lexical error reporting
- Basic command-line interface
- Lexer testing

## Main Files
- tokens.py
- lexer.py
- diagnostics.py
- main.py

## Test Files
- test_lexer.py
- test_edge_cases.py
- test_numbers.py
- test_operators.py
- test_preprocessor.py
- test_line_splicing.py
- test_parser_integration.py
- run_all_tests.py

## Implemented CLI Options
- --help
- --version
- --check
- --dump-tokens

## Run the Compiler

From the src directory:

```bash
python main.py test.c --check
```

Display tokens:

```bash
python main.py test.c --dump-tokens
```

## Run All Tests

From the project root:

```bash
python src/run_all_tests.py
```

## Test Results
All 7 test files executed successfully.

Lexer and Parser integration test successfully generated a Program AST.

## Team Integration
The Lexer generates tokens that are passed to the Parser module.

Member 2 is responsible for Parser, AST, Semantic Analysis, and Symbol Table.
