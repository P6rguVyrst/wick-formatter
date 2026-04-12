"""Error classes for the LEAN format."""


class LeanError(Exception):
    """Base class for all LEAN encode/decode errors."""


class LeanEncodeError(LeanError):
    """Raised when a value cannot be encoded.

    Attributes:
        path: tuple of dict keys and list indices identifying
              the offending location within the input value.
    """

    def __init__(self, message: str, path: tuple) -> None:
        super().__init__(message)
        self.path = path


class LeanDecodeError(LeanError):
    """Raised on a parse error in encoded input.

    Attributes:
        line:   1-based line number of the error.
        column: 1-based column number of the error.
    """

    def __init__(self, message: str, line: int, column: int) -> None:
        super().__init__(message)
        self.line = line
        self.column = column


class LeanResourceLimitError(LeanError):
    """Raised when a resource limit is exceeded during decode.

    This prevents denial-of-service via maliciously crafted input.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)
