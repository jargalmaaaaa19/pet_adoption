"""Application exceptions shared by pet services and HTTP handlers."""


class AppError(Exception):
    """Base application error with a safe message and HTTP status."""

    def __init__(self, message, status_code=500, details=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details or {}

    def to_dict(self):
        return {
            "error": self.message,
            "status_code": self.status_code,
            "details": self.details,
        }


class ValidationError(AppError, ValueError):
    """Raised when request data does not meet the pet listing rules."""

    def __init__(self, message="Оруулсан мэдээлэл буруу байна", details=None):
        super().__init__(message, 400, details)


class NotFoundError(AppError):
    """Raised when a pet listing does not exist."""

    def __init__(self, resource_name, resource_id):
        super().__init__(f"{resource_name} олдсонгүй: {resource_id}", 404)


class DatabaseError(AppError):
    """Raised when a storage operation cannot be completed."""

    def __init__(self, message="Өгөгдөл хадгалахад алдаа гарлаа", details=None):
        super().__init__(message, 500, details)
