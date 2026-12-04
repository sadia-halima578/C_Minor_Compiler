
from lexer import Lexer
from diagnostics import LexerError

tests = [
    "int main(void) { return 0; }",
    "int main(void) { return \\\n0; }",
    "int main(void) { return \\\r\n0; }",
    "int value = 10;"
]

for source in tests:
    try:
        Lexer(source).tokenize()
        print("ACCEPTED")
    except LexerError as error:
        print("REJECTED:", error.message)
