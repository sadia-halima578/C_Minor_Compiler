
from lexer import Lexer
from diagnostics import LexerError

tests = [
    "#include <stdio.h>",
    "#define MAX 100",
    "%:include <stdio.h>",
    "int main(void) { return 0; }",
    "   #include <stdio.h>",
    "/* comment */ #define MAX 10"
]

for source in tests:
    try:
        Lexer(source).tokenize()
        print("ACCEPTED:", source)
    except LexerError as error:
        print("REJECTED:", source)
