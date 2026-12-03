"""Interactive command-line menu for Lab 10 authentication."""

from getpass import getpass
import os
from pathlib import Path

from lab10.auth import AuthService
from lab10.errors import AuthenticationError


def default_database_path():
    configured = os.environ.get("LAB10_DATABASE_PATH")
    if configured:
        return configured
    return Path(__file__).resolve().parent / "instance" / "auth.sqlite3"


def run_menu(database_path=None, input_fn=input, output_fn=print, password_fn=getpass):
    """Run registration, login, history, logout, and exit menu actions."""
    service = AuthService(database_path or default_database_path())
    current_user = None
    try:
        while True:
            output_fn("\n=== Амьтан үрчлүүлэх систем · Lab 10 ===")
            output_fn("1. Бүртгүүлэх")
            output_fn("2. Нэвтрэх")
            output_fn("3. Нэвтрэх түүх харах")
            output_fn("4. Гарах")
            output_fn("0. Програм хаах")
            if current_user:
                output_fn(f"Нэвтэрсэн хэрэглэгч: {current_user['username']}")
            try:
                choice = input_fn("Сонголт: ").strip()
            except EOFError:
                output_fn("Оролт дууссан тул програмыг хаалаа.")
                return

            if choice == "1":
                username = input_fn("Хэрэглэгчийн нэр: ")
                email = input_fn("Имэйл: ")
                password = password_fn("Нууц үг: ")
                try:
                    user = service.register(username, email, password)
                    output_fn(f"Бүртгэл амжилттай. Тавтай морил, {user['username']}.")
                except AuthenticationError as error:
                    output_fn(f"Бүртгэл үүсгэсэнгүй: {error}")
            elif choice == "2":
                username = input_fn("Хэрэглэгчийн нэр: ")
                password = password_fn("Нууц үг: ")
                current_user = service.login(username, password)
                if current_user:
                    output_fn(f"Нэвтрэлт амжилттай. Сайн байна уу, {current_user['username']}.")
                else:
                    output_fn("Нэвтрэх нэр эсвэл нууц үг буруу байна.")
            elif choice == "3":
                if current_user is None:
                    output_fn("Нэвтрэх түүх харахын тулд эхлээд нэвтэрнэ үү.")
                    continue
                attempts = service.login_history(current_user["username"])
                if not attempts:
                    output_fn("Нэвтрэх оролдлогын түүх алга байна.")
                else:
                    output_fn("\nНэвтрэх оролдлогын түүх (сүүлийн 20):")
                    for attempt in attempts:
                        result = "Амжилттай" if attempt["succeeded"] else "Амжилтгүй"
                        output_fn(f"{attempt['attempted_at']} · {result}")
            elif choice == "4":
                if current_user is None:
                    output_fn("Та нэвтрээгүй байна.")
                else:
                    output_fn(f"{current_user['username']} системээс гарлаа.")
                    current_user = None
            elif choice == "0":
                output_fn("Програмыг хаалаа.")
                return
            else:
                output_fn("Сонголт буруу байна. Дахин сонгоно уу.")
    finally:
        service.close()
