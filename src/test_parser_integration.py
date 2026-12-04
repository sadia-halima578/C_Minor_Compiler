
from lexer import Lexer
from parser import Parser

source = """
int main(void) {
    int a;
    return 10 + 20;
}
"""

try:
    tokens = Lexer(source).tokenize()
    ast = Parser(tokens).parse_program()

    print("PASS: Lexer completed successfully")
    print("PASS: Parser completed successfully")
    print("AST type:", type(ast).__name__)

except Exception as error:
    print("FAIL:", error)
