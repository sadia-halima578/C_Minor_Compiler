from lexer import Lexer
from diagnostics import LexerError

tests = [
    "123",
    "0",
    "2147483647",
    "123abc",
    "012",
    "0x10",
    "0b10",
    "4u",
    "1.0",
    "2147483648"
]

for s in tests:
    try:
        Lexer(s).tokenize()
        print(s, "ACCEPTED")
    except LexerError:
        print(s, "REJECTED")