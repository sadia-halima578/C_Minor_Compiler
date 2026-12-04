
from lexer import Lexer
from diagnostics import LexerError

tests = [
    "+",
    "-",
    "++",
    "--",
    "+=",
    "-=",
    "*=",
    "/=",
    "<<",
    ">>",
    "==",
    "!=",
    "&&",
    "||"
]

for op in tests:
    try:
        Lexer(op).tokenize()
        print(op, "ACCEPTED")
    except LexerError:
        print(op, "REJECTED")
