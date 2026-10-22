"""Process-local failures. The API maps these to HTTP status codes."""


class LabError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)
