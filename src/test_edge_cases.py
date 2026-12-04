
from lexer import Lexer
from diagnostics import LexerError

tests = [
    ("int", True),
    ("void", True),
    ("_value123", True),
    ("123", True),
    ("0", True),
    ("2147483647", True),
    ("2147483648", False),
    ("012", False),
    ("123abc", False),
    ("1.5", False),
    ("int main(void) {}", True),
    ("// comment\nint a;", True),
    ("/* comment */ int a;", True),
    ("/* unfinished comment", False),
    ("@", False),
    ("$", False),
    ("int a = 10;", True),
    ("int a = 10 && 20;", True),
]

passed = 0

for source, expected in tests:
    try:
        Lexer(source).tokenize()
        actual = True
    except LexerError:
        actual = False

    if actual == expected:
        passed += 1
        print("PASS:", repr(source))
    else:
        print("FAIL:", repr(source))

print(f"\nResult: {passed}/{len(tests)} tests passed")
