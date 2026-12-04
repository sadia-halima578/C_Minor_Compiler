
from lexer import Lexer
from diagnostics import LexerError


unsupported = [
    "switch", "struct", "const", "char", "float",
    "double", "long", "short", "unsigned", "signed",
    "extern", "static", "typedef", "union", "enum",
    "goto", "sizeof", "volatile", "register"
]

supported = [
    "int", "void", "if", "else", "while",
    "for", "break", "continue", "return"
]

failed = []

for word in unsupported:
    try:
        Lexer(word).tokenize()
        print("FAIL:", word, "was accepted")
        failed.append(word)
    except LexerError:
        print("PASS:", word, "rejected")

for word in supported:
    try:
        Lexer(word).tokenize()
        print("PASS:", word, "accepted")
    except LexerError:
        print("FAIL:", word, "was rejected")
        failed.append(word)

print("\n========== FINAL RESULT ==========")

if failed:
    print("Failed tests:", failed)
    raise SystemExit(1)

print("All reserved keyword tests passed!")
