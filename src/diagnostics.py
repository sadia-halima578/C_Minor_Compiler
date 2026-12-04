
class CompilerError(Exception):
    def __init__(self, message, line, column, error_code="E000"):
        self.message = message
        self.line = line
        self.column = column
        self.error_code = error_code

        super().__init__(
            f"{error_code}: Error at line {line}, "
            f"column {column}: {message}"
        )


class LexerError(CompilerError):
    pass


class ParserError(CompilerError):
    pass


class SemanticError(CompilerError):
    pass
