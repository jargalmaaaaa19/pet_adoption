"""Flask application factory and pet listing API for Lab 9."""

import logging
import os
from logging.handlers import RotatingFileHandler

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from lab9.exceptions import AppError, ValidationError
from lab9.services.pet_service import PetService
from lab9.utils.error_handler import handle_errors


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        DATABASE_PATH=os.path.join(app.instance_path, "pets.sqlite3"),
        DEBUG=os.getenv("FLASK_DEBUG", "0").lower() in {"1", "true", "yes"},
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    _configure_logger(app)
    app.extensions["pet_service"] = PetService(app.config["DATABASE_PATH"])

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/api/pets")
    @handle_errors
    def list_pets():
        return jsonify({"pets": _service().list_pets()})

    @app.post("/api/pets")
    @handle_errors
    def create_pet():
        data = _json_object()
        required = {"name", "species", "age"}
        missing = sorted(required - data.keys())
        if missing:
            raise ValidationError("Шаардлагатай талбар дутуу байна", {"missing": missing})
        unknown = sorted(data.keys() - required)
        if unknown:
            raise ValidationError("Зөвшөөрөөгүй талбар байна", {"fields": unknown})
        pet = _service().create_pet(**data)
        return jsonify({"message": "Амьтны зарлал амжилттай үүслээ", "pet": pet}), 201

    @app.get("/api/pets/<int:pet_id>")
    @handle_errors
    def get_pet(pet_id):
        return jsonify({"pet": _service().get_pet(pet_id)})

    @app.put("/api/pets/<int:pet_id>")
    @app.patch("/api/pets/<int:pet_id>")
    @handle_errors
    def update_pet(pet_id):
        data = _json_object()
        if not data:
            raise ValidationError("Шинэчлэх талбар оруулна уу")
        pet = _service().update_pet(pet_id, **data)
        return jsonify({"message": "Амьтны зарлал амжилттай шинэчлэгдлээ", "pet": pet})

    @app.delete("/api/pets/<int:pet_id>")
    @handle_errors
    def delete_pet(pet_id):
        pet = _service().delete_pet(pet_id)
        return jsonify({"message": "Амьтны зарлал устгагдлаа", "pet": pet})

    @app.errorhandler(AppError)
    def handle_app_error(error):
        if request.path.startswith("/api/"):
            return jsonify(error.to_dict()), error.status_code
        template = f"errors/{error.status_code}.html"
        return render_template(template, error=error.message), error.status_code

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        status_code = error.code or 500
        if request.path.startswith("/api/"):
            return jsonify({
                "error": error.name,
                "message": "API хүсэлт амжилтгүй боллоо",
                "status_code": status_code,
            }), status_code
        if status_code == 404:
            return render_template("errors/404.html", error=None), status_code
        if status_code == 400:
            return render_template("errors/400.html", error=None), status_code
        return render_template("errors/500.html", error=None), status_code

    @app.errorhandler(500)
    def handle_internal_error(error):
        original = getattr(error, "original_exception", None)
        if original is not None:
            app.logger.error(
                "Unhandled request error",
                exc_info=(type(original), original, original.__traceback__),
            )
        if request.path.startswith("/api/"):
            return jsonify({
                "error": "Дотоод серверийн алдаа",
                "message": "Алдаа гарлаа. Дараа дахин оролдоно уу.",
                "status_code": 500,
            }), 500
        return render_template("errors/500.html", error=None), 500

    return app


def _service():
    from flask import current_app

    return current_app.extensions["pet_service"]


def _json_object():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("JSON object хэлбэрийн өгөгдөл шаардлагатай")
    return data


def _configure_logger(app):
    if any(isinstance(item, RotatingFileHandler) for item in app.logger.handlers):
        app.logger.setLevel(logging.INFO)
        return
    log_directory = os.path.join(app.instance_path, "logs")
    os.makedirs(log_directory, exist_ok=True)
    handler = RotatingFileHandler(
        os.path.join(log_directory, "pet_adoption.log"),
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    handler.setLevel(logging.ERROR)
    handler.setFormatter(logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    ))
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)
