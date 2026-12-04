
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

test_files = [
    "test_lexer.py",
    "test_edge_cases.py",
    "test_numbers.py",
    "test_operators.py",
    "test_preprocessor.py",
    "test_line_splicing.py",
    "test_parser_integration.py",
    "test_reserved_keywords.py",
    "test_syntax_error.py",
]

failed = []

for test_file in test_files:
    print(f"\n========== Running {test_file} ==========")

    result = subprocess.run(
        [sys.executable, str(BASE_DIR / test_file)],
        cwd=BASE_DIR,
        capture_output=True,
        text=True
    )

    print(result.stdout)

    if result.returncode != 0:
        failed.append(test_file)
        print("FAILED:", test_file)

    if result.stderr:
        print(result.stderr)

print("\n========== FINAL RESULT ==========")

if failed:
    print("Failed tests:", failed)
    sys.exit(1)
else:
    print(f"All {len(test_files)} test files executed successfully!")
