class AppConfigError(RuntimeError):
    """Raised when a required runtime integration is not configured."""


class ExternalServiceError(RuntimeError):
    """Raised when an external provider returns an error or unusable data."""

