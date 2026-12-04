
from tokens import Token, TokenKind
from diagnostics import LexerError


KEYWORDS = {
    "int": TokenKind.INT,
    "void": TokenKind.VOID,
    "if": TokenKind.IF,
    "else": TokenKind.ELSE,
    "while": TokenKind.WHILE,
    "for": TokenKind.FOR,
    "break": TokenKind.BREAK,
    "continue": TokenKind.CONTINUE,
    "return": TokenKind.RETURN,
}

# C reserved words not supported by C Minor
UNSUPPORTED_KEYWORDS = {
    "auto", "bool", "case", "char", "const", "default",
    "do", "double", "enum", "extern", "float", "goto",
    "inline", "long", "register", "restrict", "short",
    "signed", "sizeof", "static", "struct", "switch",
    "typedef", "union", "unsigned", "volatile",
    "_Alignas", "_Alignof", "_Atomic", "_BitInt",
    "_Bool", "_Complex", "_Decimal32", "_Decimal64",
    "_Decimal128", "_Generic", "_Imaginary", "_Noreturn",
    "_Static_assert", "_Thread_local",
    "alignas", "alignof", "bool", "constexpr", "false",
    "nullptr", "static_assert", "thread_local", "true",
    "typeof", "typeof_unqual"
}

OPERATORS = {
    "==": TokenKind.EQUAL,
    "!=": TokenKind.NOT_EQUAL,
    "<=": TokenKind.LESS_EQUAL,
    ">=": TokenKind.GREATER_EQUAL,
    "&&": TokenKind.AND,
    "||": TokenKind.OR,
    "+": TokenKind.PLUS,
    "-": TokenKind.MINUS,
    "*": TokenKind.MULTIPLY,
    "/": TokenKind.DIVIDE,
    "%": TokenKind.MODULO,
    "<": TokenKind.LESS,
    ">": TokenKind.GREATER,
    "!": TokenKind.NOT,
    "=": TokenKind.ASSIGN,
    "(": TokenKind.LPAREN,
    ")": TokenKind.RPAREN,
    "{": TokenKind.LBRACE,
    "}": TokenKind.RBRACE,
    ";": TokenKind.SEMICOLON,
    ",": TokenKind.COMMA,
}

UNSUPPORTED_OPERATORS = (
    "++", "--", "+=", "-=", "*=", "/=", "%=",
    "<<", ">>", "&=", "|=", "^=", "->"
)


class Lexer:

    def __init__(self, source, source_path="<memory>"):
        self.source = source
        self.source_path = source_path
        self.position = 0
        self.line = 1
        self.column = 1
        self.tokens = []

    def current_char(self):
        if self.position >= len(self.source):
            return None
        return self.source[self.position]

    def peek(self, offset=1):
        index = self.position + offset
        if index >= len(self.source):
            return None
        return self.source[index]

    def advance(self):
        char = self.current_char()

        if char is None:
            return None

        self.position += 1

        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1

        return char

    def add_token(self, kind, lexeme, line, column):
        self.tokens.append(
            Token(kind, lexeme, line, column, self.source_path)
        )

    def skip_whitespace(self):
        while self.current_char() is not None:
            if self.current_char() in " \t\r\n\v\f":
                self.advance()
            else:
                break

    def check_line_splicing(self):
        if self.current_char() == "\\":
            if self.peek() == "\n" or (
                self.peek() == "\r" and self.peek(2) == "\n"
            ):
                raise LexerError(
                    "Line splicing is not supported",
                    self.line,
                    self.column,
                    "E006"
                )

    def skip_comment(self):
        if self.current_char() == "/" and self.peek() == "/":
            while (
                self.current_char() is not None
                and self.current_char() != "\n"
            ):
                self.advance()
            return True

        if self.current_char() == "/" and self.peek() == "*":
            start_line = self.line
            start_column = self.column

            self.advance()
            self.advance()

            while self.current_char() is not None:
                if self.current_char() == "*" and self.peek() == "/":
                    self.advance()
                    self.advance()
                    return True

                self.advance()

            raise LexerError(
                "Unterminated block comment",
                start_line,
                start_column,
                "E005"
            )

        return False

    def scan_identifier(self):
        start_line = self.line
        start_column = self.column
        start_position = self.position

        while self.current_char() is not None:
            char = self.current_char()

            if (
                char.isascii()
                and (char.isalpha() or char.isdigit() or char == "_")
            ):
                self.advance()
            else:
                break

        lexeme = self.source[start_position:self.position]

        if lexeme in UNSUPPORTED_KEYWORDS:
            raise LexerError(
                f"Unsupported keyword '{lexeme}'",
                start_line,
                start_column,
                "E008"
            )

        kind = KEYWORDS.get(lexeme, TokenKind.IDENTIFIER)
        self.add_token(kind, lexeme, start_line, start_column)

    def scan_number(self):
        start_line = self.line
        start_column = self.column
        start_position = self.position

        while self.current_char() is not None:
            char = self.current_char()

            if char.isascii() and char.isdigit():
                self.advance()
            else:
                break

        next_char = self.current_char()

        if next_char is not None and next_char.isascii() and (
            next_char.isalnum() or next_char in "_."
        ):
            while self.current_char() is not None:
                char = self.current_char()

                if char.isascii() and (char.isalnum() or char in "_."):
                    self.advance()
                else:
                    break

            invalid_text = self.source[start_position:self.position]

            raise LexerError(
                f"Invalid integer literal '{invalid_text}'",
                start_line,
                start_column,
                "E002"
            )

        lexeme = self.source[start_position:self.position]

        if len(lexeme) > 1 and lexeme.startswith("0"):
            raise LexerError(
                f"Invalid integer literal '{lexeme}': leading zeros are not allowed",
                start_line,
                start_column,
                "E002"
            )

        value = int(lexeme)

        if value > 2147483647:
            raise LexerError(
                "Integer literal exceeds maximum allowed value",
                start_line,
                start_column,
                "E003"
            )

        self.add_token(
            TokenKind.INTEGER,
            lexeme,
            start_line,
            start_column
        )

    def tokenize(self):
        while self.current_char() is not None:
            self.skip_whitespace()

            if self.current_char() is None:
                break

            self.check_line_splicing()

            if self.skip_comment():
                continue

            char = self.current_char()

            if char == "#" or (char == "%" and self.peek() == ":"):
                raise LexerError(
                    "Preprocessor directives are not supported",
                    self.line,
                    self.column,
                    "E007"
                )

            if char.isascii() and (char.isalpha() or char == "_"):
                self.scan_identifier()
                continue

            if char.isascii() and char.isdigit():
                self.scan_number()
                continue

            start_line = self.line
            start_column = self.column
            two_chars = char + (self.peek() or "")

            if two_chars in UNSUPPORTED_OPERATORS:
                raise LexerError(
                    f"Unsupported operator '{two_chars}'",
                    start_line,
                    start_column,
                    "E004"
                )

            if two_chars in OPERATORS:
                self.add_token(
                    OPERATORS[two_chars],
                    two_chars,
                    start_line,
                    start_column
                )
                self.advance()
                self.advance()
                continue

            if char in OPERATORS:
                self.add_token(
                    OPERATORS[char],
                    char,
                    start_line,
                    start_column
                )
                self.advance()
                continue

            raise LexerError(
                f"Invalid character '{char}'",
                start_line,
                start_column,
                "E001"
            )

        self.add_token(
            TokenKind.EOF,
            "",
            self.line,
            self.column
        )

        return self.tokens
