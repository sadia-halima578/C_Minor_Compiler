import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

result = subprocess.run(
    [
        sys.executable,
        str(BASE_DIR / "main.py"),
        str(BASE_DIR / "test_invalid.c"),
        "--check"
    ],
    capture_output=True,
    text=True
)

if result.returncode != 0 and "Expected ';'" in result.stderr:
    print("PASS: Parser detected missing semicolon")
else:
    print("FAIL: Syntax error was not detected")
    print(result.stdout)
    print(result.stderr)
    raise SystemExit(1)