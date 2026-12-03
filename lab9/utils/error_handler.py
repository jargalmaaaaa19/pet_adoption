"""Helpers for returning safe API errors from Flask views."""

from functools import wraps

from flask import jsonify, request

from lab9.exceptions import AppError, ValidationError


def handle_errors(func):
    """Translate expected view errors into consistent JSON responses."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except AppError as error:
            return jsonify(error.to_dict()), error.status_code
        except ValueError as error:
            wrapped = ValidationError("Оруулсан утга буруу байна", {"reason": str(error)})
            return jsonify(wrapped.to_dict()), wrapped.status_code

    return wrapper
