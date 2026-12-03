"""Domain errors raised by Lab 10 authentication operations."""


class AuthenticationError(ValueError):
    """Raised when registration input does not meet account requirements."""


class UserAlreadyExistsError(AuthenticationError):
    """Raised when a username or email address is already registered."""
