"""Domain errors. Transport layers map these; services never raise HTTP types."""


class DomainError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class NotFound(DomainError):
    def __init__(self, message: str = "Not found") -> None:
        super().__init__("not_found", message)


class Conflict(DomainError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(code, message)


class Forbidden(DomainError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(code, message)


class Invariant(DomainError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(code, message)
