import base64
import binascii
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import sqlite3
import sys
import time
from datetime import date
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from backend import database as db
from backend.demo_data import PHOTO_FILENAMES
from frontend import views as ui

STATIC_DIR = Path(__file__).resolve().parents[1] / "frontend" / "static"
STATIC_FILES = {
    "/site.css": "text/css",
    "/site.js": "text/javascript",
    "/pets.svg": "image/svg+xml",
    "/lab-style.css": "text/css",
}
DEMO_PHOTO_ROUTES = {f"/demo-photos/{name}": db.DEMO_PHOTOS / name for name in PHOTO_FILENAMES}

MAX_PHOTO = 1_500_000
MAX_FORM = 6_100_000
COOKIE_SECURE = os.environ.get("PET_SECURE_COOKIE") == "1"
PAGE_SIZE = 12
NOTICE = {
    "published": "Зарлал нийтлэгдлээ.", "sent": "Хүсэлт эзэнд илгээгдлээ.",
    "saved": "Өөрчлөлт хадгалагдлаа.", "closed": "Зарлал хаагдлаа.",
    "deleted": "Бүртгэл устлаа.", "hidden": "Зарлал бууж, үйлдэл бүртгэгдлээ.",
    "signed-in": "Нэвтэрлээ.", "listing-deleted": "Зарлал болон холбоотой хүсэлтүүд устлаа.",
    "role-updated": "Хэрэглэгчийн эрх шинэчлэгдлээ.", "request-cancelled": "Хүсэлтийг буцаалаа.",
    "notification-read": "Мэдэгдлийг уншсан гэж тэмдэглэлээ.",
}
LISTING = "SELECT listings.*, photo IS NOT NULL AS has_photo FROM listings"
CATALOG_LISTING = ("SELECT id,owner_id,title,kind,species,breed,age,location,"
                   "photo IS NOT NULL AS has_photo,demo_photo FROM listings")


class Problem(Exception):
    def __init__(self, status, message):
        self.status = status
        self.message = message


def now():
    return int(time.time())


def add_notification(conn, user_id, kind, message, href):
    conn.execute(
        "INSERT INTO notifications(user_id,kind,message,href,created_at) VALUES (?,?,?,?,?)",
        (user_id, kind, message, href, now())
    )


def safe_return_path(value):
    allowed = {"/", "/pets", "/adopt", "/lost", "/found", "/favorites"}
    if not isinstance(value, str) or len(value) > 2048:
        return "/pets"
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc or parsed.path not in allowed or parsed.fragment:
        return "/pets"
    return parsed.path + (("?" + parsed.query) if parsed.query else "")


def password_digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()


def hash_token(value):
    return hashlib.sha256(value.encode()).hexdigest()


def password_ok(password, user):
    salt = user["salt"] if user else "00" * 16
    digest = password_digest(password, salt)
    return user is not None and hmac.compare_digest(digest, user["password"])


def new_password(value):
    if not 10 <= len(value) <= 128:
        raise Problem(400, "Нууц үг 10–128 тэмдэгттэй байх ёстой.")
    salt = secrets.token_hex(16)
    return salt, password_digest(value, salt)


def image_data(value):
    if not value:
        return None, None
    prefix, sep, encoded = value.partition(",")
    formats = {"data:image/jpeg;base64": "image/jpeg", "data:image/png;base64": "image/png",
               "data:image/webp;base64": "image/webp"}
    if not sep or prefix not in formats:
        raise Problem(400, "Зураг JPEG, PNG эсвэл WebP форматтай байна.")
    try:
        blob = base64.b64decode(encoded, validate=True)
    except binascii.Error:
        raise Problem(400, "Зургийг уншиж чадсангүй.") from None
    signatures = {
        "image/jpeg": blob.startswith(b"\xff\xd8\xff"),
        "image/png": blob.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/webp": blob[:4] == b"RIFF" and blob[8:12] == b"WEBP",
    }
    mime = formats[prefix]
    if not signatures[mime] or len(blob) > MAX_PHOTO:
        raise Problem(400, "Зургийн төрөл буруу эсвэл 1.5 MB-аас том байна.")
    return blob, mime


def bounded(fields, name, limit, required=False):
    value = fields.get(name, "").strip()
    if (required and not value) or len(value) > limit:
        raise Problem(400, "Заавал бөглөх талбарууд болон бичвэрийн уртыг шалгана уу.")
    return value


def age_value(value):
    if not value:
        return None
    if not re.fullmatch(r"[0-9]{1,2}", value) or int(value) > 50:
        raise Problem(400, "Насыг 0–50 хооронд бүхэл тоогоор оруулна уу.")
    return int(value)


def enforce_login_limit(conn, ip, identity):
    expiry = now() + 900
    keys = ["ip:" + ip, "account:" + identity.casefold()]
    conn.execute("DELETE FROM login_limits WHERE expires <= ?", (now(),))
    for key, max_attempts in zip(keys, (35, 8)):
        entry = conn.execute("SELECT count FROM login_limits WHERE key=?", (key,)).fetchone()
        if entry and entry["count"] >= max_attempts:
            conn.commit()
            raise Problem(429, "Хэт олон оролдлого хийлээ. Түр хүлээгээд дахин оролдоно уу.")
    for key in keys:
        conn.execute(
            """INSERT INTO login_limits VALUES (?,1,?)
               ON CONFLICT(key) DO UPDATE SET count=count+1""", (key, expiry)
        )
    conn.commit()


def client_info(user_agent):
    browsers = (("Edg", "Edge"), ("OPR", "Opera"), ("Firefox", "Firefox"),
                ("Chrome", "Chrome"), ("Safari", "Safari"))
    systems = (("Android", "Android"), ("iPhone", "iOS"), ("iPad", "iPadOS"),
               ("Windows", "Windows"), ("Macintosh", "macOS"), ("Linux", "Linux"))
    browser = next((name for marker, name in browsers if marker in user_agent), "Тодорхойгүй")
    platform = next((name for marker, name in systems if marker in user_agent), "Тодорхойгүй")
    return browser, platform


class Handler(BaseHTTPRequestHandler):
    def cookie(self, name, value, max_age=None):
        parts = [f"{name}={value}", "Path=/", "HttpOnly", "SameSite=Lax"]
        if COOKIE_SECURE:
            parts.append("Secure")
        if max_age is not None:
            parts.append(f"Max-Age={max_age}")
        self.cookies.append("; ".join(parts))

    def reply(self, status, payload=b"", content_type="text/html; charset=utf-8", location=None, cache="no-store"):
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Cache-Control", cache)
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if location:
            self.send_header("Location", location)
        for cookie in self.cookies:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(payload)

    def page(self, title, body, status=200):
        self.reply(status, ui.layout(title, body, self.user, self.csrf, NOTICE.get(self.query.get("msg"), ""), urlsplit(self.path).path))

    def redirect(self, location):
        self.reply(303, location=location)

    def session(self, conn, user_id, remember=False):
        raw = secrets.token_hex(32)
        seconds = 30 * 86400 if remember else 8 * 3600
        conn.execute("DELETE FROM sessions WHERE expiry < ? OR token = ?", (now(), self.session_hash))
        conn.execute("INSERT INTO sessions VALUES (?,?,?)", (hash_token(raw), user_id, now() + seconds))
        conn.commit()
        self.cookie("pet_session", raw, seconds if remember else None)

    def require(self, admin=False):
        if not self.user:
            raise Problem(401, "Үргэлжлүүлэхийн тулд нэвтэрнэ үү.")
        if admin and self.user["role"] != "admin":
            raise Problem(403, "Энэ үйлдэлд модераторын эрх хэрэгтэй.")
        return self.user["id"]

    def run(self, post=False):
        self.cookies = []
        self.user = None
        path = urlsplit(self.path)
        self.query = {key: vals[-1] for key, vals in parse_qs(path.query, keep_blank_values=True).items()}
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except CookieError:
            pass
        self.csrf = cookie["pet_csrf"].value if "pet_csrf" in cookie else ""
        if not re.fullmatch(r"[0-9a-f]{64}", self.csrf):
            self.csrf = secrets.token_hex(32)
            self.cookie("pet_csrf", self.csrf)
        raw_session = cookie["pet_session"].value if "pet_session" in cookie else ""
        self.session_hash = hash_token(raw_session) if re.fullmatch(r"[0-9a-f]{64}", raw_session) else ""
        submitted = {}
        try:
            with db.connect() as conn:
                if self.session_hash:
                    self.user = conn.execute(
                        """SELECT users.*,
                           (SELECT count(*) FROM notifications
                            WHERE notifications.user_id=users.id AND read_at IS NULL) AS unread_count
                           FROM sessions JOIN users ON user_id=users.id
                           WHERE token=? AND expiry>?""", (self.session_hash, now())
                    ).fetchone()
                if post:
                    submitted = self.parse_form()
                    self.post_route(conn, path.path, submitted)
                else:
                    self.get_route(conn, path.path)
        except Problem as error:
            if path.path in ("/login", "/register"):
                title = "Нэвтрэх" if path.path == "/login" else "Бүртгүүлэх"
                body = ui.auth_view(path.path[1:], self.csrf, error.message, submitted)
                self.page(title, body, error.status)
            elif path.path == "/new":
                self.page("Зарлал нэмэх", ui.new_listing(self.csrf, submitted, error.message), error.status)
            elif match := re.fullmatch(r"/listing/([0-9]{1,12})/edit", path.path):
                listing_id = int(match[1])
                with db.connect() as conn:
                    listing = conn.execute(LISTING + " WHERE id=? AND owner_id=?",
                                           (listing_id, self.user["id"] if self.user else -1)).fetchone()
                if listing and listing["status"] != "hidden":
                    self.page("Зарлал засах", ui.new_listing(self.csrf, submitted, error.message, listing), error.status)
                else:
                    self.page("Үйлдэл гүйцэтгэсэнгүй",
                              f'<section class="panel narrow"><h1>{ui.h(error.message)}</h1><a class="btn ghost" href="/desk">Ажлын хэсэг рүү буцах</a></section>',
                              error.status)
            elif match := re.fullmatch(r"/requests/([0-9]{1,12})/edit", path.path):
                with db.connect() as conn:
                    request = self.request_for_edit(conn, int(match[1]), self.user["id"] if self.user else -1)
                if request and request["status"] == "pending" and request["listing_status"] == "open":
                    self.page("Үрчлүүлэх хүсэлт засах",
                              ui.request_editor(request, self.csrf, submitted.get("message", request["message"]), error.message),
                              error.status)
                else:
                    self.page("Үйлдэл гүйцэтгэсэнгүй",
                              f'<section class="panel narrow"><h1>{ui.h(error.message)}</h1><a class="btn ghost" href="/desk">Ажлын хэсэг рүү буцах</a></section>',
                              error.status)
            else:
                link, label = ("/login", "Нэвтрэх") if error.status == 401 else ("/", "Каталог руу буцах")
                self.page("Үйлдэл гүйцэтгэсэнгүй",
                          f'<section class="panel narrow"><h1>{ui.h(error.message)}</h1><a class="btn ghost" href="{link}">{label}</a></section>',
                          error.status)
        except sqlite3.Error as error:
            print(f"SQLite error: {error}", file=sys.stderr)
            self.reply(500, "Өгөгдлийг боловсруулахад алдаа гарлаа.", "text/plain; charset=utf-8")

    def parse_form(self):
        if self.headers.get_content_type() != "application/x-www-form-urlencoded":
            raise Problem(415, "Маягтын формат буруу байна.")
        raw_size = self.headers.get("Content-Length", "")
        if not raw_size.isdecimal():
            raise Problem(400, "Маягтын хэмжээ буруу байна.")
        size = int(raw_size)
        if size > MAX_FORM:
            raise Problem(413, "Файл эсвэл маягт хэт том байна.")
        try:
            raw = self.rfile.read(size).decode("utf-8")
            parsed = parse_qs(raw, keep_blank_values=True, max_num_fields=30)
        except (ValueError, UnicodeError):
            raise Problem(400, "Маягтын өгөгдөл буруу байна.") from None
        form = {key: vals[-1] for key, vals in parsed.items()}
        if not hmac.compare_digest(form.get("_csrf", "").encode(), self.csrf.encode()):
            raise Problem(403, "Хуудас шинэчлэх шаардлагатай. Дахин нээгээд оролдоно уу.")
        return form

    def do_GET(self):
        self.run()

    def do_POST(self):
        self.run(post=True)

    def get_route(self, conn, path):
        if path in STATIC_FILES:
            file = STATIC_DIR / path[1:]
            self.reply(200, file.read_bytes(), STATIC_FILES[path] + "; charset=utf-8")
        elif path in DEMO_PHOTO_ROUTES:
            self.reply(200, DEMO_PHOTO_ROUTES[path].read_bytes(), "image/jpeg", cache="private, max-age=3600")
        elif path == "/health":
            conn.execute("SELECT 1").fetchone()
            self.reply(200, b"ok", "text/plain")
        elif path in ("/", "/pets", "/adopt", "/lost", "/found"):
            catalog_query = any(self.query.get(key) for key in
                                ("kind", "species", "q", "breed", "location", "min_age", "max_age", "sort", "page"))
            if path == "/" and not catalog_query:
                self.homepage(conn)
            else:
                self.catalog(conn, path)
        elif path == "/favorites":
            self.page("Таалагдсан амьтад", ui.favorites())
        elif path == "/about":
            self.page("Бидний тухай", ui.about_page())
        elif path == "/faq":
            self.page("Түгээмэл асуулт", ui.faq_page())
        elif path == "/notifications":
            self.notifications(conn)
        elif path == "/favorites/data":
            self.favorite_data(conn)
        elif path == "/favorites/cards":
            self.favorite_cards(conn)
        elif path in ("/login", "/register"):
            if self.user:
                self.redirect("/desk")
            else:
                title = "Нэвтрэх" if path == "/login" else "Бүртгүүлэх"
                self.page(title, ui.auth_view(path[1:], self.csrf))
        elif path == "/new":
            self.require()
            self.page("Зарлал нэмэх", ui.new_listing(self.csrf))
        elif path == "/desk":
            self.dashboard(conn)
        elif match := re.fullmatch(r"/listing/([0-9]{1,12})/edit", path):
            uid = self.require()
            listing = conn.execute(LISTING + " WHERE id=? AND owner_id=?",
                                   (int(match[1]), uid)).fetchone()
            if not listing or listing["status"] == "hidden":
                raise Problem(404, "Засах боломжтой зарлал олдсонгүй.")
            self.page("Зарлал засах", ui.new_listing(self.csrf, listing=listing))
        elif match := re.fullmatch(r"/requests/([0-9]{1,12})/edit", path):
            uid = self.require()
            request = self.request_for_edit(conn, int(match[1]), uid)
            if not request or request["status"] != "pending" or request["listing_status"] != "open":
                raise Problem(404, "Засах боломжтой хүсэлт олдсонгүй.")
            self.page("Үрчлүүлэх хүсэлт засах", ui.request_editor(request, self.csrf))
        elif path in ("/profile", "/profile/logins"):
            uid = self.require()
            limit = 5 if path == "/profile" else 100
            history = conn.execute(
                "SELECT * FROM login_history WHERE user_id=? ORDER BY id DESC LIMIT ?",
                (uid, limit)
            ).fetchall()
            if path == "/profile":
                self.page("Профайл", ui.profile(self.user, self.csrf, history))
            else:
                self.page("Миний нэвтрэлтийн түүх", ui.personal_login_history(history))
        elif path == "/admin/logins":
            self.require(admin=True)
            history = conn.execute(
                """SELECT login_history.*, users.username, users.name FROM login_history
                   JOIN users ON login_history.user_id=users.id ORDER BY login_history.id DESC LIMIT 100"""
            ).fetchall()
            self.page("Нэвтрэлтийн түүх", ui.admin_login_history(history))
        elif path == "/admin":
            self.require(admin=True)
            filters = {"q": self.query.get("q", "")[:80],
                       "kind": self.query.get("kind", "") if self.query.get("kind", "") in db.KINDS else ""}
            clauses = ["status='open'", "owner_id IS NOT NULL"]
            values = []
            if filters["q"]:
                clauses.append("(instr(lower(title),lower(?))>0 OR instr(lower(location),lower(?))>0)")
                values.extend((filters["q"], filters["q"]))
            if filters["kind"]:
                clauses.append("kind=?")
                values.append(filters["kind"])
            listings = conn.execute(
                "SELECT id,title,kind,location FROM listings WHERE " + " AND ".join(clauses)
                + " ORDER BY id DESC LIMIT 200", values
            ).fetchall()
            events = conn.execute("SELECT *, datetime(created_at,'unixepoch') AS at FROM moderation ORDER BY id DESC LIMIT 200").fetchall()
            stats = {
                "users": conn.execute("SELECT count(*) FROM users").fetchone()[0],
                "listings": conn.execute("SELECT count(*) FROM listings WHERE status='open'").fetchone()[0],
                "requests": conn.execute("SELECT count(*) FROM requests WHERE status='pending'").fetchone()[0],
            }
            self.page("Удирдлагын самбар", ui.admin_page(listings, events, self.csrf, filters, stats))
        elif path == "/admin/users":
            self.require(admin=True)
            filters = {"q": self.query.get("q", "")[:80],
                       "role": self.query.get("role", "") if self.query.get("role", "") in ("member", "admin") else "",
                       "current_user_id": self.user["id"]}
            clauses, values = [], []
            if filters["q"]:
                clauses.append("(instr(lower(name),lower(?))>0 OR instr(lower(username),lower(?))>0 "
                               "OR instr(lower(email),lower(?))>0)")
                values.extend((filters["q"], filters["q"], filters["q"]))
            if filters["role"]:
                clauses.append("role=?")
                values.append(filters["role"])
            where = " WHERE " + " AND ".join(clauses) if clauses else ""
            users = conn.execute(
                """SELECT users.id,users.username,users.name,users.email,users.role,
                   (SELECT count(*) FROM listings WHERE owner_id=users.id) AS listing_count,
                   (SELECT count(*) FROM requests WHERE requester_id=users.id) AS request_count
                   FROM users""" + where + " ORDER BY users.id DESC LIMIT 200", values
            ).fetchall()
            self.page("Хэрэглэгчид", ui.admin_users(users, self.csrf, filters))
        elif path == "/admin/requests":
            self.require(admin=True)
            filters = {"q": self.query.get("q", "")[:80],
                       "status": self.query.get("status", "")
                       if self.query.get("status", "") in ("pending", "accepted", "denied") else ""}
            clauses, values = [], []
            if filters["q"]:
                clauses.append("(instr(lower(listings.title),lower(?))>0 OR "
                               "instr(lower(requester.name),lower(?))>0 OR "
                               "instr(lower(requester.username),lower(?))>0)")
                values.extend((filters["q"], filters["q"], filters["q"]))
            if filters["status"]:
                clauses.append("requests.status=?")
                values.append(filters["status"])
            where = " WHERE " + " AND ".join(clauses) if clauses else ""
            requests = conn.execute(
                """SELECT requests.id,requests.listing_id,requests.requester_id,requests.message,
                   requests.status,requests.created_at,listings.title,requester.name AS requester_name,
                   requester.username AS requester_username,owner.name AS owner_name
                   FROM requests JOIN listings ON listings.id=requests.listing_id
                   JOIN users AS requester ON requester.id=requests.requester_id
                   LEFT JOIN users AS owner ON owner.id=listings.owner_id"""
                + where + " ORDER BY requests.id DESC LIMIT 200", values
            ).fetchall()
            self.page("Үрчлүүлэх хүсэлтүүд", ui.admin_requests(requests, filters))
        elif match := re.fullmatch(r"/(listing|photo)/([0-9]{1,12})", path):
            self.detail(conn, int(match[2]), match[1] == "photo")
        else:
            raise Problem(404, "Хуудас олдсонгүй.")

    def homepage(self, conn):
        preview = conn.execute(
            CATALOG_LISTING
            + " WHERE status='open' ORDER BY created_at DESC,id DESC LIMIT 4"
        ).fetchall()
        featured = conn.execute(
            CATALOG_LISTING
            + " WHERE status='open' AND kind='adopt' AND (photo IS NOT NULL OR demo_photo IS NOT NULL)"
            + " ORDER BY created_at DESC,id DESC LIMIT 10"
        ).fetchall()
        if preview and featured and preview[0]["id"] == featured[0]["id"]:
            featured = featured[1:]
        open_count = conn.execute("SELECT count(*) FROM listings WHERE status='open'").fetchone()[0]
        self.page("Нүүр", ui.homepage(preview, featured, open_count))

    def catalog(self, conn, path="/pets"):
        limits = {"kind": 10, "species": 20, "q": 80, "breed": 60, "location": 60,
                  "min_age": 3, "max_age": 3, "sort": 10, "date_from": 32, "date_to": 32}
        filters = {key: self.query.get(key, "")[:limit] for key, limit in limits.items()}
        route = "/pets" if path == "/" else path
        route_kind = {"/adopt": "adopt", "/lost": "lost", "/found": "found"}.get(route)
        if route_kind:
            filters["kind"] = route_kind
        elif filters["kind"] not in db.KINDS:
            filters["kind"] = ""
        event_filter = route in ("/lost", "/found") or filters["kind"] in ("lost", "found")
        if not event_filter:
            filters["date_from"] = filters["date_to"] = ""
        orders = {"new": "created_at DESC, id DESC", "old": "created_at, id", "young": "age IS NULL, age, id"}
        clauses = ["status='open'"]
        args = []
        min_age = age_value(filters["min_age"])
        max_age = age_value(filters["max_age"])
        filter_error = ""
        if (filters["min_age"] and min_age is None) or (filters["max_age"] and max_age is None):
            filter_error = "Насны шүүлтүүр 0–50 жилийн хооронд байна."
        elif min_age is not None and max_age is not None and min_age > max_age:
            filter_error = "Доод нас нь дээд наснаас их байж болохгүй."
        date_values = {}
        if event_filter and not filter_error:
            for key, label in (("date_from", "Эхлэх өдөр"), ("date_to", "Дуусах өдөр")):
                value = filters[key]
                if not value:
                    continue
                try:
                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                        raise ValueError
                    date_values[key] = date.fromisoformat(value).isoformat()
                except ValueError:
                    filter_error = f"{label}-ийг зөв огноогоор сонгоно уу."
                    break
            if (not filter_error and date_values.get("date_from") and date_values.get("date_to")
                    and date_values["date_from"] > date_values["date_to"]):
                filter_error = "Эхлэх өдөр нь дуусах өдрөөс хойш байж болохгүй."
        for key, valid in (("kind", db.KINDS), ("species", db.SPECIES)):
            if filters[key] in valid:
                clauses.append(f"{key}=?")
                args.append(filters[key])
        for key, col in (("q", "title"), ("breed", "breed"), ("location", "location")):
            if filters[key]:
                clauses.append(f"instr(lower({col}),lower(?))>0")
                args.append(filters[key][:80])
        if filter_error:
            clauses.append("1=0")
        if not filter_error:
            for value, op in ((min_age, ">="), (max_age, "<=")):
                if value is not None:
                    clauses.append(f"age{op}?")
                    args.append(value)
            for key, op in (("date_from", ">="), ("date_to", "<=")):
                if key in date_values:
                    clauses.append(f"event_date{op}?")
                    args.append(date_values[key])
        where = " WHERE " + " AND ".join(clauses)
        total = conn.execute("SELECT count(*) FROM listings" + where, args).fetchone()[0]
        pages = max(1, math.ceil(total / PAGE_SIZE))
        raw = self.query.get("page", "1")
        page = min(pages, max(1, int(raw))) if raw.isascii() and raw.isdecimal() and len(raw) < 9 else 1
        sort = orders.get(filters["sort"], orders["new"])
        rows = conn.execute(CATALOG_LISTING + where + f" ORDER BY {sort} LIMIT ? OFFSET ?",
                            (*args, PAGE_SIZE, (page - 1) * PAGE_SIZE)).fetchall()
        titles = {"/adopt": "Үрчлүүлэх амьтад", "/lost": "Алга болсон амьтад", "/found": "Олдсон амьтад"}
        self.page(titles.get(route, "Амьтдын зар"),
                  ui.catalog(rows, filters, page, pages, total, route, filter_error))

    def favorite_cards(self, conn):
        ids = [
            int(value) for value in self.query.get("ids", "").split(",", 50)[:50]
            if re.fullmatch(r"[1-9][0-9]{0,11}", value)
        ]
        cards = ""
        if ids:
            placeholders = ",".join("?" for _ in ids)
            rows = conn.execute(
                CATALOG_LISTING + f" WHERE status='open' AND id IN ({placeholders})", ids
            ).fetchall()
            cards = "".join(ui.listing_card(row, removable=True) for row in rows)
        self.reply(200, cards)

    def detail(self, conn, listing_id, is_photo=False):
        row = conn.execute(LISTING + " WHERE id=?", (listing_id,)).fetchone()
        visible_to_owner = row and self.user and (row["owner_id"] == self.user["id"] or self.user["role"] == "admin")
        if not row or (row["status"] == "hidden" and not visible_to_owner):
            raise Problem(404, "Зарлал олдсонгүй.")
        if is_photo:
            if row["photo"] is None:
                raise Problem(404, "Зураг олдсонгүй.")
            self.reply(200, row["photo"], row["photo_type"])
            return
        existing = None
        if self.user:
            existing = conn.execute("SELECT status FROM requests WHERE listing_id=? AND requester_id=?",
                                    (listing_id, self.user["id"])).fetchone()
        accepted = conn.execute("SELECT 1 FROM requests WHERE listing_id=? AND status='accepted'", (listing_id,)).fetchone()
        related = conn.execute(
            CATALOG_LISTING
            + " WHERE status='open' AND species=? AND id!=? ORDER BY created_at DESC,id DESC LIMIT 3",
            (row["species"], listing_id)
        ).fetchall()
        return_to = safe_return_path(self.query.get("next", "/pets"))
        self.page(row["title"], ui.listing_page(row, self.user, self.csrf, existing, accepted, related, return_to))

    def dashboard(self, conn):
        uid = self.require()
        mine = conn.execute(
            """SELECT listings.id,listings.title,listings.status,
               EXISTS(SELECT 1 FROM requests WHERE listing_id=listings.id AND status='accepted') AS has_accepted
               FROM listings WHERE owner_id=? ORDER BY id DESC""", (uid,)
        ).fetchall()
        incoming = conn.execute(
            """SELECT requests.*, listings.title, listings.status listing_status, users.name person
               FROM requests JOIN listings ON listing_id=listings.id JOIN users ON requester_id=users.id
               WHERE listings.owner_id=? ORDER BY requests.id DESC""", (uid,)
        ).fetchall()
        outgoing = conn.execute(
            """SELECT requests.*, listings.title, listings.status listing_status, users.name person
               FROM requests JOIN listings ON listing_id=listings.id JOIN users ON listings.owner_id=users.id
               WHERE requester_id=? ORDER BY requests.id DESC""", (uid,)
        ).fetchall()
        self.page("Миний зарлал ба хүсэлт", ui.dashboard(mine, incoming, outgoing, self.csrf))

    def request_for_edit(self, conn, request_id, requester_id):
        return conn.execute(
            """SELECT requests.*, listings.title, listings.owner_id, listings.status AS listing_status
               FROM requests JOIN listings ON listings.id=requests.listing_id
               WHERE requests.id=? AND requests.requester_id=?""",
            (request_id, requester_id)
        ).fetchone()

    def edit_request(self, conn, request_id, data):
        uid = self.require()
        message = bounded(data, "message", 1000, True)
        conn.execute("BEGIN IMMEDIATE")
        row = self.request_for_edit(conn, request_id, uid)
        if not row:
            raise Problem(404, "Таны хүсэлт олдсонгүй.")
        if row["status"] != "pending" or row["listing_status"] != "open":
            raise Problem(409, "Зөвхөн нээлттэй зарын хүлээгдэж буй хүсэлтийг засах боломжтой.")
        conn.execute("UPDATE requests SET message=? WHERE id=? AND requester_id=?",
                     (message, request_id, uid))
        conn.commit()
        self.redirect("/desk?msg=saved")

    def delete_request(self, conn, request_id, data):
        uid = self.require()
        if data.get("confirm") != "1":
            raise Problem(400, "Хүсэлт буцаахыг баталгаажуулна уу.")
        conn.execute("BEGIN IMMEDIATE")
        row = self.request_for_edit(conn, request_id, uid)
        if not row:
            raise Problem(404, "Таны хүсэлт олдсонгүй.")
        if row["status"] != "pending" or row["listing_status"] != "open":
            raise Problem(409, "Зөвхөн нээлттэй зарын хүлээгдэж буй хүсэлтийг буцаах боломжтой.")
        conn.execute("DELETE FROM requests WHERE id=? AND requester_id=?", (request_id, uid))
        if row["owner_id"]:
            add_notification(conn, row["owner_id"], "request_withdrawn",
                             "Үрчлүүлэх хүсэлтээ буцаалаа.", "/desk")
        conn.commit()
        self.redirect("/desk?msg=request-cancelled")

    def post_route(self, conn, path, data):
        if path == "/register":
            self.register(conn, data)
        elif path == "/login":
            self.login(conn, data)
        elif path == "/logout":
            conn.execute("DELETE FROM sessions WHERE token=?", (self.session_hash,))
            conn.commit()
            self.cookie("pet_session", "", 0)
            self.redirect("/")
        elif path == "/favorites/sync":
            self.sync_favorites(conn, data)
        elif path == "/new":
            self.publish(conn, data)
        elif match := re.fullmatch(r"/listing/([0-9]{1,12})/edit", path):
            self.edit_listing(conn, int(match[1]), data)
        elif path in ("/profile", "/profile/password", "/profile/delete"):
            self.change_profile(conn, path, data)
        elif match := re.fullmatch(r"/listing/([0-9]{1,12})/delete", path):
            self.delete_listing(conn, int(match[1]), data)
        elif match := re.fullmatch(r"/requests/([0-9]{1,12})/edit", path):
            self.edit_request(conn, int(match[1]), data)
        elif match := re.fullmatch(r"/requests/([0-9]{1,12})/delete", path):
            self.delete_request(conn, int(match[1]), data)
        elif match := re.fullmatch(r"/listing/([0-9]{1,12})/(request|close)", path):
            self.listing_action(conn, int(match[1]), match[2], data)
        elif match := re.fullmatch(r"/requests/([0-9]{1,12})/decision", path):
            self.decide(conn, int(match[1]), data)
        elif match := re.fullmatch(r"/admin/([0-9]{1,12})/hide", path):
            self.hide_listing(conn, int(match[1]), data)
        elif match := re.fullmatch(r"/admin/users/([0-9]{1,12})/role", path):
            self.change_admin_role(conn, int(match[1]), data)
        elif path == "/notifications/read-all":
            self.read_all_notifications(conn)
        elif match := re.fullmatch(r"/notifications/([0-9]{1,12})/open", path):
            self.open_notification(conn, int(match[1]))
        else:
            raise Problem(404, "Үйлдэл олдсонгүй.")

    def favorite_data(self, conn):
        uid = self.require()
        favorites = conn.execute(
            """SELECT listings.id, listings.title FROM favorites
               JOIN listings ON listing_id=listings.id
               WHERE user_id=? AND listings.status!='hidden'
               ORDER BY favorites.created_at DESC, listings.id DESC""", (uid,)
        ).fetchall()
        payload = json.dumps(
            {"favorites": [{"id": str(row["id"]), "title": row["title"]} for row in favorites]},
            ensure_ascii=False
        )
        self.reply(200, payload, "application/json; charset=utf-8")

    def notifications(self, conn):
        uid = self.require()
        rows = conn.execute(
            """SELECT id,kind,message,href,created_at,read_at FROM notifications
               WHERE user_id=? ORDER BY id DESC LIMIT 100""", (uid,)
        ).fetchall()
        self.page("Мэдэгдэл", ui.notifications(rows, self.csrf))

    def read_all_notifications(self, conn):
        uid = self.require()
        conn.execute("UPDATE notifications SET read_at=? WHERE user_id=? AND read_at IS NULL", (now(), uid))
        self.redirect("/notifications?msg=notification-read")

    def open_notification(self, conn, notification_id):
        uid = self.require()
        row = conn.execute("SELECT href FROM notifications WHERE id=? AND user_id=?",
                           (notification_id, uid)).fetchone()
        if not row:
            raise Problem(404, "Мэдэгдэл олдсонгүй.")
        if not re.fullmatch(r"/(?:listing/[1-9][0-9]{0,11}|desk|notifications)", row["href"]):
            raise Problem(400, "Мэдэгдлийн холбоос буруу байна.")
        conn.execute("UPDATE notifications SET read_at=COALESCE(read_at,?) WHERE id=? AND user_id=?",
                     (now(), notification_id, uid))
        self.redirect(row["href"])

    def sync_favorites(self, conn, data):
        uid = self.require()
        try:
            values = json.loads(data.get("favorites", ""))
        except (json.JSONDecodeError, TypeError):
            raise Problem(400, "Хадгалсан зарын жагсаалт буруу байна.") from None
        if not isinstance(values, list) or len(values) > 500:
            raise Problem(400, "500 хүртэлх хадгалсан зар синхрончлох боломжтой.")
        if any(not isinstance(value, str) or not re.fullmatch(r"[1-9][0-9]{0,11}", value)
               for value in values):
            raise Problem(400, "Зарын дугаар буруу байна.")
        ids = list(dict.fromkeys(int(value) for value in values))
        existing = set()
        if ids:
            marks = ",".join("?" for _ in ids)
            existing = {row["id"] for row in conn.execute(
                f"SELECT id FROM listings WHERE status!='hidden' AND id IN ({marks})", ids
            )}
        if existing:
            marks = ",".join("?" for _ in existing)
            conn.execute(
                f"DELETE FROM favorites WHERE user_id=? AND listing_id NOT IN ({marks})",
                (uid, *existing)
            )
            conn.executemany(
                "INSERT OR IGNORE INTO favorites(user_id,listing_id,created_at) VALUES (?,?,?)",
                ((uid, listing_id, now()) for listing_id in existing)
            )
        else:
            conn.execute("DELETE FROM favorites WHERE user_id=?", (uid,))
        self.reply(204)

    def register(self, conn, data):
        name = bounded(data, "name", 80, True)
        username = bounded(data, "username", 32, True)
        email = bounded(data, "email", 128, True).lower()
        if not db.valid_username(username) or not db.valid_email(email):
            raise Problem(400, "Нэвтрэх нэр (3–32 тэмдэгт) эсвэл имэйл хаягаа шалгана уу.")
        value = data.get("password", "")
        if value != data.get("confirm"):
            raise Problem(400, "Давтан бичсэн нууц үг тохирохгүй байна.")
        # Bound registration attempts before performing the password hash.
        enforce_login_limit(conn, self.client_address[0], "register:" + email)
        salt, digest = new_password(value)
        try:
            cursor = conn.execute("INSERT INTO users(username,email,name,salt,password) VALUES (?,?,?,?,?)",
                                  (username, email, name, salt, digest))
        except sqlite3.IntegrityError:
            raise Problem(409, "Энэ нэвтрэх нэр эсвэл имэйл ашиглагдаж байна.") from None
        self.record_login(conn, cursor.lastrowid)
        self.session(conn, cursor.lastrowid)
        self.redirect("/desk?msg=signed-in")

    def login(self, conn, data):
        identity = bounded(data, "identity", 128, True)
        value = data.get("password", "")
        if not 1 <= len(value) <= 128:
            raise Problem(400, "Нэвтрэх нэр эсвэл нууц үг буруу байна.")
        enforce_login_limit(conn, self.client_address[0], identity)
        user = conn.execute("SELECT * FROM users WHERE username=? OR email=?", (identity, identity)).fetchone()
        if not password_ok(value, user):
            raise Problem(401, "Нэвтрэх нэр эсвэл нууц үг буруу байна.")
        conn.execute("DELETE FROM login_limits WHERE key=?", ("account:" + identity.casefold(),))
        self.record_login(conn, user["id"])
        self.session(conn, user["id"], data.get("remember") == "1")
        self.redirect("/desk?msg=signed-in")

    def record_login(self, conn, user_id):
        browser, platform = client_info(self.headers.get("User-Agent", ""))
        conn.execute(
            "INSERT INTO login_history(user_id,occurred_at,browser,platform) VALUES (?,?,?,?)",
            (user_id, now(), browser, platform)
        )

    def publish(self, conn, data):
        uid = self.require()
        title = bounded(data, "title", 80, True)
        location = bounded(data, "location", 80, True)
        description = bounded(data, "description", 2000, True)
        kind, species = data.get("kind"), data.get("species")
        if kind not in db.KINDS or species not in db.SPECIES:
            raise Problem(400, "Зарлалын болон амьтны төрлийг зөв сонгоно уу.")
        photo, photo_type = image_data(data.get("photo", ""))
        event_date = bounded(data, "event_date", 10) if kind != "adopt" else ""
        if event_date:
            try:
                date.fromisoformat(event_date)
            except ValueError:
                raise Problem(400, "Огноог зөв оруулна уу.") from None
        if kind == "lost" and not event_date:
            raise Problem(400, "Алга болсон огноог оруулна уу.")
        if kind in ("lost", "adopt") and not photo:
            raise Problem(400, "Үрчлүүлэх болон алга болсон зарлалд зураг оруулна уу.")
        contact = bounded(data, "contact", 128) if kind != "adopt" and data.get("share_contact") == "1" else ""
        if contact and not (db.valid_email(contact) or re.fullmatch(r"[+0-9() -]{8,20}", contact)):
            raise Problem(400, "Холбоо барих утас эсвэл имэйлээ шалгана уу.")
        cursor = conn.execute(
            """INSERT INTO listings(owner_id,title,kind,species,breed,age,location,event_date,description,contact,
               photo,photo_type,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (uid, title, kind, species, bounded(data, "breed", 60), age_value(data.get("age", "")),
             location, event_date, description, contact, photo, photo_type, now())
        )
        conn.commit()
        self.redirect(f"/listing/{cursor.lastrowid}?msg=published")

    def edit_listing(self, conn, listing_id, data):
        uid = self.require()
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(LISTING + " WHERE id=? AND owner_id=?", (listing_id, uid)).fetchone()
        if not row or row["status"] == "hidden":
            raise Problem(404, "Засах боломжтой зарлал олдсонгүй.")
        title = bounded(data, "title", 80, True)
        location = bounded(data, "location", 80, True)
        description = bounded(data, "description", 2000, True)
        kind, species = data.get("kind"), data.get("species")
        if kind not in db.KINDS or species not in db.SPECIES:
            raise Problem(400, "Зарлалын болон амьтны төрлийг зөв сонгоно уу.")
        if data.get("remove_photo", "") not in ("", "1"):
            raise Problem(400, "Зураг арилгах үйлдэл буруу байна.")
        uploaded_photo, uploaded_type = image_data(data.get("photo", ""))
        if uploaded_photo:
            photo, photo_type = uploaded_photo, uploaded_type
        elif data.get("remove_photo") == "1":
            photo, photo_type = None, None
        else:
            photo, photo_type = row["photo"], row["photo_type"]
        event_date = bounded(data, "event_date", 10) if kind != "adopt" else ""
        if event_date:
            try:
                date.fromisoformat(event_date)
            except ValueError:
                raise Problem(400, "Огноог зөв оруулна уу.") from None
        if kind == "lost" and not event_date:
            raise Problem(400, "Алга болсон огноог оруулна уу.")
        if kind in ("lost", "adopt") and not photo:
            raise Problem(400, "Үрчлүүлэх болон алга болсон зарлалд зураг оруулна уу.")
        contact = bounded(data, "contact", 128) if kind != "adopt" and data.get("share_contact") == "1" else ""
        if contact and not (db.valid_email(contact) or re.fullmatch(r"[+0-9() -]{8,20}", contact)):
            raise Problem(400, "Холбоо барих утас эсвэл имэйлээ шалгана уу.")
        conn.execute(
            """UPDATE listings SET title=?,kind=?,species=?,breed=?,age=?,location=?,event_date=?,
               description=?,contact=?,photo=?,photo_type=?,demo_photo=NULL WHERE id=? AND owner_id=?""",
            (title, kind, species, bounded(data, "breed", 60), age_value(data.get("age", "")),
             location, event_date, description, contact, photo, photo_type, listing_id, uid)
        )
        conn.commit()
        self.redirect(f"/listing/{listing_id}?msg=saved")

    def delete_listing(self, conn, listing_id, data):
        uid = self.require()
        if data.get("confirm") != "1":
            raise Problem(400, "Зарлал устгахыг баталгаажуулна уу.")
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT id FROM listings WHERE id=? AND owner_id=?", (listing_id, uid)
        ).fetchone()
        if not row:
            raise Problem(404, "Таны зарлал олдсонгүй.")
        if conn.execute(
            "SELECT 1 FROM requests WHERE listing_id=? AND status='accepted'", (listing_id,)
        ).fetchone():
            raise Problem(409, "Зөвшөөрсөн хүсэлттэй зарлалыг устгах боломжгүй.")
        pending = conn.execute(
            "SELECT requester_id FROM requests WHERE listing_id=? AND status='pending'", (listing_id,)
        ).fetchall()
        for request in pending:
            add_notification(conn, request["requester_id"], "listing_removed",
                             "Таны хүсэлт илгээсэн зар устгагдлаа.", "/notifications")
        conn.execute("DELETE FROM listings WHERE id=? AND owner_id=?", (listing_id, uid))
        conn.commit()
        self.redirect("/desk?msg=listing-deleted")

    def listing_action(self, conn, listing_id, action, data):
        uid = self.require()
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT id,owner_id,status,kind FROM listings WHERE id=?", (listing_id,)).fetchone()
        if not row or row["status"] != "open":
            raise Problem(404, "Идэвхтэй зарлал олдсонгүй.")
        if action == "close":
            if row["owner_id"] != uid:
                raise Problem(403, "Зөвхөн зарлалын эзэн хааж болно.")
            pending = conn.execute(
                "SELECT requester_id FROM requests WHERE listing_id=? AND status='pending'", (listing_id,)
            ).fetchall()
            conn.execute("UPDATE listings SET status='closed' WHERE id=?", (listing_id,))
            conn.execute("UPDATE requests SET status='denied' WHERE listing_id=? AND status='pending'", (listing_id,))
            for request in pending:
                add_notification(conn, request["requester_id"], "listing_closed",
                                 "Зар хаагдсан тул үрчлүүлэх хүсэлт цуцлагдлаа.", "/desk")
            conn.commit()
            self.redirect("/desk?msg=closed")
            return
        if not row["owner_id"] or row["owner_id"] == uid or row["kind"] != "adopt":
            raise Problem(403, "Энэ зарлалд үрчлүүлэх хүсэлт илгээх боломжгүй.")
        if conn.execute("SELECT 1 FROM requests WHERE listing_id=? AND status='accepted'", (listing_id,)).fetchone():
            raise Problem(409, "Зарлалын эзэн өөр хүсэлтийг зөвшөөрсөн байна.")
        msg = bounded(data, "message", 1000, True)
        try:
            conn.execute("INSERT INTO requests(listing_id,requester_id,message,created_at) VALUES (?,?,?,?)",
                         (listing_id, uid, msg, now()))
        except sqlite3.IntegrityError:
            raise Problem(409, "Энэ зарлалд та хүсэлт илгээсэн байна.") from None
        add_notification(conn, row["owner_id"], "request_received",
                         "Таны зар дээр шинэ үрчлүүлэх хүсэлт ирлээ.", "/desk")
        conn.commit()
        self.redirect(f"/listing/{listing_id}?msg=sent")

    def decide(self, conn, request_id, data):
        uid = self.require()
        decision = data.get("decision")
        if decision not in {"accepted", "denied"}:
            raise Problem(400, "Хүсэлтийн шийдвэрийг сонгоно уу.")
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            """SELECT requests.*, listings.owner_id, listings.title listing_title,
               listings.status listing_status FROM requests
               JOIN listings ON listing_id=listings.id WHERE requests.id=?""", (request_id,)
        ).fetchone()
        if not row or row["owner_id"] != uid:
            raise Problem(404, "Таны удирдах хүсэлт олдсонгүй.")
        if row["status"] != "pending" or row["listing_status"] != "open":
            raise Problem(409, "Энэ хүсэлтийн төлөв аль хэдийн өөрчлөгдсөн.")
        pending = conn.execute(
            "SELECT id,requester_id FROM requests WHERE listing_id=? AND status='pending'",
            (row["listing_id"],)
        ).fetchall()
        conn.execute("UPDATE requests SET status=? WHERE id=?", (decision, request_id))
        if decision == "accepted":
            conn.execute("UPDATE requests SET status='denied' WHERE listing_id=? AND status='pending'", (row["listing_id"],))
            conn.execute("UPDATE listings SET status='closed' WHERE id=?", (row["listing_id"],))
        for request in pending:
            accepted = decision == "accepted" and request["id"] == request_id
            kind = "request_accepted" if accepted else "request_declined"
            message = ("Таны үрчлүүлэх хүсэлтийг зөвшөөрлөө." if accepted
                       else f'“{row["listing_title"]}” зарын үрчлүүлэх хүсэлт цуцлагдлаа.'
                       if decision == "accepted" else "Таны үрчлүүлэх хүсэлтэд татгалзлаа.")
            add_notification(conn, request["requester_id"], kind, message, "/desk")
        conn.commit()
        self.redirect("/desk?msg=saved")

    def change_profile(self, conn, path, data):
        uid = self.require()
        value = data.get("password", "")
        if not 1 <= len(value) <= 128:
            raise Problem(400, "Одоогийн нууц үг буруу байна.")
        enforce_login_limit(conn, self.client_address[0], "profile:" + str(uid))
        if not password_ok(value, self.user):
            raise Problem(400, "Одоогийн нууц үг буруу байна.")
        conn.execute("DELETE FROM login_limits WHERE key=?", ("account:profile:" + str(uid),))
        if path == "/profile/delete":
            if data.get("confirm") != "1":
                raise Problem(400, "Бүртгэл устгахыг баталгаажуулна уу.")
            conn.execute("DELETE FROM users WHERE id=?", (uid,))
            conn.commit()
            self.cookie("pet_session", "", 0)
            self.redirect("/?msg=deleted")
            return
        if path == "/profile/password":
            salt, digest = new_password(data.get("new_password", ""))
            conn.execute("UPDATE users SET salt=?, password=? WHERE id=?", (salt, digest, uid))
            conn.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
            self.session(conn, uid)
        else:
            email = bounded(data, "email", 128, True).lower()
            if not db.valid_email(email):
                raise Problem(400, "Имэйл хаягаа шалгана уу.")
            try:
                conn.execute("UPDATE users SET name=?,email=? WHERE id=?",
                             (bounded(data, "name", 80, True), email, uid))
            except sqlite3.IntegrityError:
                raise Problem(409, "Энэ имэйл ашиглагдаж байна.") from None
            conn.commit()
        self.redirect("/profile?msg=saved")

    def hide_listing(self, conn, listing_id, data):
        uid = self.require(admin=True)
        reason = bounded(data, "reason", 500, True)
        if len(reason) < 5:
            raise Problem(400, "Буух шалтгааныг дор хаяж 5 тэмдэгтээр бичнэ үү.")
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT title FROM listings WHERE id=? AND status='open' AND owner_id IS NOT NULL",
                           (listing_id,)).fetchone()
        if not row:
            raise Problem(404, "Идэвхтэй хэрэглэгчийн зарлал олдсонгүй.")
        conn.execute("UPDATE listings SET status='hidden' WHERE id=?", (listing_id,))
        pending = conn.execute(
            "SELECT requester_id FROM requests WHERE listing_id=? AND status='pending'", (listing_id,)
        ).fetchall()
        conn.execute("UPDATE requests SET status='denied' WHERE listing_id=? AND status='pending'", (listing_id,))
        for request in pending:
            add_notification(conn, request["requester_id"], "listing_removed",
                             "Зар модерацийн улмаас буусан тул хүсэлт цуцлагдлаа.", "/notifications")
        conn.execute(
            "INSERT INTO moderation(listing_id,admin_id,admin_name,listing_title,reason,created_at) VALUES (?,?,?,?,?,?)",
            (listing_id, uid, self.user["username"], row["title"], reason, now())
        )
        conn.commit()
        self.redirect("/admin?msg=hidden")

    def change_admin_role(self, conn, target_id, data):
        uid = self.require(admin=True)
        role = data.get("role")
        if role not in ("member", "admin"):
            raise Problem(400, "Хэрэглэгчийн эрхийн сонголт буруу байна.")
        if target_id == uid:
            raise Problem(409, "Өөрийн эрхийг энэ хэсгээс өөрчлөх боломжгүй.")
        conn.execute("BEGIN IMMEDIATE")
        target = conn.execute("SELECT id,role FROM users WHERE id=?", (target_id,)).fetchone()
        if not target:
            raise Problem(404, "Хэрэглэгч олдсонгүй.")
        if target["role"] == "admin" and role == "member":
            admin_count = conn.execute("SELECT count(*) FROM users WHERE role='admin'").fetchone()[0]
            if admin_count <= 1:
                raise Problem(409, "Сүүлчийн админы эрхийг цуцлах боломжгүй.")
        if target["role"] != role:
            conn.execute("UPDATE users SET role=? WHERE id=?", (role, target_id))
            if role == "member":
                conn.execute("DELETE FROM sessions WHERE user_id=?", (target_id,))
        conn.commit()
        self.redirect("/admin/users?msg=role-updated")


def main():
    db.init()
    if len(sys.argv) > 1:
        if len(sys.argv) == 2 and sys.argv[1] == "create-local-admin":
            password = sys.stdin.readline().rstrip("\r\n")
            salt, digest = new_password(password)
            with db.connect() as conn:
                conn.execute("BEGIN IMMEDIATE")
                if conn.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
                    raise SystemExit("Admin already configured")
                conn.execute(
                    "INSERT INTO users(username,email,name,salt,password,role) VALUES (?,?,?,?,?,'admin')",
                    ("admin", "admin@example.local", "Локал админ", salt, digest)
                )
            print("Local admin created.")
            return
        if len(sys.argv) != 3 or sys.argv[1] != "promote-admin":
            raise SystemExit("Usage: server.py promote-admin USERNAME")
        with db.connect() as conn:
            if not conn.execute("UPDATE users SET role='admin' WHERE username=?", (sys.argv[2],)).rowcount:
                raise SystemExit("User not found")
        print("Admin role granted.")
        return
    host = os.environ.get("PET_HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "3000"))
    with ThreadingHTTPServer((host, port), Handler) as app:
        print(f"Pet Adoption on {host}:{port}", flush=True)
        app.serve_forever()


if __name__ == "__main__":
    main()
