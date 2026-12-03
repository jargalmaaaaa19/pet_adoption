"""End-to-end tests covering authentication and its SQLite audit trail."""

from pathlib import Path
import tempfile
import unittest

from werkzeug.security import check_password_hash

from lab10.auth import AuthService
from lab10.cli import run_menu
from lab10.errors import AuthenticationError, UserAlreadyExistsError
from lab10.startup import run_application


class AuthIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "accounts.sqlite3"
        self.auth = AuthService(self.database_path)

    def tearDown(self):
        self.auth.close()
        self.temp_dir.cleanup()

    def test_registration_persists_only_a_password_hash(self):
        user = self.auth.register("bat", "bat@example.com", "strong-pass-10")
        stored = self.auth.repository.find_user("BAT")

        self.assertEqual(user["username"], "bat")
        self.assertNotIn("password_hash", user)
        self.assertNotEqual(stored["password_hash"], "strong-pass-10")
        self.assertTrue(check_password_hash(stored["password_hash"], "strong-pass-10"))

        self.auth.close()
        reopened = AuthService(self.database_path)
        try:
            self.assertEqual(reopened.repository.find_user("bat")["email"], "bat@example.com")
        finally:
            reopened.close()

    def test_login_records_success_and_failure_in_sqlite(self):
        self.auth.register("doglover", "dog@example.com", "adopt-a-pet-10")

        self.assertIsNone(self.auth.login("doglover", "wrong-password"))
        self.assertIsNone(self.auth.login("unknown", "anything-at-all"))
        session = self.auth.login("DOGLOVER", "adopt-a-pet-10")

        self.assertEqual(session["username"], "doglover")
        history = self.auth.login_history("doglover")
        self.assertEqual([row["succeeded"] for row in history], [True, False])
        self.assertEqual(len(self.auth.login_history("unknown")), 1)

    def test_registration_validates_fields_and_case_insensitive_duplicates(self):
        self.auth.register("cat_owner", "cat@example.com", "secure-pass-1")

        with self.assertRaises(UserAlreadyExistsError):
            self.auth.register("CAT_OWNER", "other@example.com", "secure-pass-2")
        with self.assertRaises(UserAlreadyExistsError):
            self.auth.register("other", "CAT@example.com", "secure-pass-2")
        with self.assertRaises(AuthenticationError):
            self.auth.register("xy", "bad-email", "short")

    def test_cli_supports_registration_login_history_logout_and_exit(self):
        inputs = iter(
            ["1", "cli_user", "cli@example.com", "2", "cli_user", "3", "4", "0"]
        )
        passwords = iter(["cli-password-1", "cli-password-1"])
        output = []

        run_menu(
            database_path=self.database_path,
            input_fn=lambda _prompt: next(inputs),
            output_fn=output.append,
            password_fn=lambda _prompt: next(passwords),
        )

        transcript = "\n".join(output)
        self.assertIn("Бүртгэл амжилттай", transcript)
        self.assertIn("Нэвтрэлт амжилттай", transcript)
        self.assertIn("Нэвтрэх оролдлогын түүх", transcript)
        self.assertIn("системээс гарлаа", transcript)

        reopened = AuthService(self.database_path)
        try:
            history = reopened.login_history("cli_user")
            self.assertEqual(len(history), 1)
            self.assertTrue(history[0]["succeeded"])
        finally:
            reopened.close()

    def test_menu_is_not_opened_when_integration_tests_fail(self):
        calls = []

        status = run_application(
            test_runner=lambda: calls.append("tests") or False,
            menu_runner=lambda: calls.append("menu"),
        )

        self.assertEqual(status, 1)
        self.assertEqual(calls, ["tests"])

    def test_menu_starts_only_after_integration_tests_pass(self):
        calls = []

        status = run_application(
            test_runner=lambda: calls.append("tests") or True,
            menu_runner=lambda: calls.append("menu"),
        )

        self.assertEqual(status, 0)
        self.assertEqual(calls, ["tests", "menu"])


if __name__ == "__main__":
    unittest.main()
