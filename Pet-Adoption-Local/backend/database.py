import os
import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from backend.demo_data import demo_listings

DB = Path(os.environ.get("PET_DB", "data/pet-adoption.sqlite"))
DEMO_PHOTOS = Path(__file__).with_name("demo_photos")
KINDS = {"adopt": "Үрчлүүлэх", "lost": "Алга болсон", "found": "Олдсон"}
STATUS = {"open": "Идэвхтэй", "closed": "Хаасан", "hidden": "Буусан",
          "pending": "Хүлээгдэж байна", "accepted": "Зөвшөөрсөн", "denied": "Татгалзсан"}
SPECIES = {"dog": "Нохой", "cat": "Муур", "other": "Бусад"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, username TEXT NOT NULL COLLATE NOCASE UNIQUE,
 email TEXT NOT NULL COLLATE NOCASE UNIQUE, name TEXT NOT NULL,
 salt TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'member'
 CHECK(role IN ('member','admin'))
);
CREATE TABLE IF NOT EXISTS sessions (
 token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users ON DELETE CASCADE,
 expiry INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS notifications (
 id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users ON DELETE CASCADE,
 kind TEXT NOT NULL CHECK(kind IN ('request_received','request_accepted','request_declined',
  'listing_closed','listing_removed','request_withdrawn')),
 message TEXT NOT NULL, href TEXT NOT NULL, created_at INTEGER NOT NULL, read_at INTEGER
);
CREATE INDEX IF NOT EXISTS notifications_user_unread ON notifications(user_id,read_at,id DESC);
CREATE TABLE IF NOT EXISTS favorites (
 user_id INTEGER NOT NULL REFERENCES users ON DELETE CASCADE,
 listing_id INTEGER NOT NULL REFERENCES listings ON DELETE CASCADE,
 created_at INTEGER NOT NULL,
 PRIMARY KEY(user_id, listing_id)
);
CREATE TABLE IF NOT EXISTS login_history (
 id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users ON DELETE CASCADE,
 occurred_at INTEGER NOT NULL, browser TEXT NOT NULL, platform TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS login_history_user ON login_history(user_id, id DESC);
CREATE TABLE IF NOT EXISTS listings (
 id INTEGER PRIMARY KEY, owner_id INTEGER REFERENCES users ON DELETE CASCADE,
 title TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('adopt','lost','found')),
 species TEXT NOT NULL CHECK(species IN ('dog','cat','other')),
 breed TEXT NOT NULL, age INTEGER CHECK(age BETWEEN 0 AND 50), location TEXT NOT NULL,
 event_date TEXT NOT NULL DEFAULT '', description TEXT NOT NULL,
 contact TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'open'
 CHECK(status IN ('open','closed','hidden')),
 photo BLOB, photo_type TEXT, demo_photo TEXT, created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS requests (
 id INTEGER PRIMARY KEY, listing_id INTEGER NOT NULL REFERENCES listings ON DELETE CASCADE,
 requester_id INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, message TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','accepted','denied')),
 created_at INTEGER NOT NULL, UNIQUE(listing_id, requester_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS requests_one_accepted ON requests(listing_id)
 WHERE status='accepted';
CREATE TABLE IF NOT EXISTS moderation (
 id INTEGER PRIMARY KEY, listing_id INTEGER REFERENCES listings ON DELETE SET NULL,
 admin_id INTEGER REFERENCES users ON DELETE SET NULL, admin_name TEXT NOT NULL,
 listing_title TEXT NOT NULL, reason TEXT NOT NULL, created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS login_limits (
 key TEXT PRIMARY KEY, count INTEGER NOT NULL, expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY);
"""

@contextmanager
def connect():
    conn = sqlite3.connect(DB, timeout=8)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with connect() as conn:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript(SCHEMA)
        conn.execute("BEGIN IMMEDIATE")
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(listings)")}
        if "demo_photo" not in columns:
            conn.execute("ALTER TABLE listings ADD COLUMN demo_photo TEXT")
        if os.environ.get("PET_DEMO_DATA", "1") == "1":
            seed(conn)
            seed_catalog(conn)
        backfill_demo_photos(conn)


def seed(conn):
    if conn.execute("INSERT OR IGNORE INTO metadata VALUES ('sample-v1')").rowcount:
        samples = [
            ("Бороо", "adopt", "dog", "Монгол банхар", 2, "Улаанбаатар", "", "Тайван нохой. Каталогийн жишээ зарлал."),
            ("Цасхан", "adopt", "cat", "Холимог", 1, "Улаанбаатар", "", "Гэрийн нөхцөлд дассан муур. Каталогийн жишээ зарлал."),
            ("Сондор", "lost", "dog", "Холимог", 4, "Дархан", "2026-12-01", "Улаан хүзүүвчтэй нохой. Каталогийн жишээ зарлал."),
            ("Мишээл", "found", "cat", "Холимог", None, "Эрдэнэт", "2026-12-02", "Саарал үстэй муур. Каталогийн жишээ зарлал."),
        ]
        conn.executemany(
            """INSERT INTO listings(title,kind,species,breed,age,location,event_date,description,created_at)
               VALUES (?,?,?,?,?,?,?,?,?)""", [(*row, int(time.time())) for row in samples]
        )
    if not conn.execute("INSERT OR IGNORE INTO metadata VALUES ('sample-v2')").rowcount:
        return
    more_samples = [
        ("Бөмбий", "adopt", "dog", "Холимог", 3, "Улаанбаатар", "", "Хүүхдэд ээлтэй, тоглох дуртай жишээ нохой."),
        ("Намуун", "adopt", "cat", "Шар муур", 2, "Дархан", "", "Тайван зантай, гэрийн орчинд дассан жишээ муур."),
        ("Азтай", "found", "dog", "Холимог", None, "Эрдэнэт", "2026-12-12", "Олдсон нохой. Жишээ зарлалын өгөгдөл."),
        ("Сүүдэр", "lost", "cat", "Саарал табби", None, "Улаанбаатар", "2026-12-10", "Саарал муур алга болсон. Жишээ зарлалын өгөгдөл."),
    ]
    conn.executemany(
        """INSERT INTO listings(title,kind,species,breed,age,location,event_date,description,created_at)
           VALUES (?,?,?,?,?,?,?,?,?)""", [(*row, int(time.time())) for row in more_samples]
    )


def seed_catalog(conn):
    if conn.execute("INSERT OR IGNORE INTO metadata VALUES ('sample-v3')").rowcount:
        conn.executemany(
            """INSERT INTO listings(title,kind,species,breed,age,location,event_date,description,demo_photo,created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            demo_listings(int(time.time())),
        )


def backfill_demo_photos(conn):
    files_by_title = {
        "Бороо": "boroo.jpg",
        "Цасхан": "tsaskhan.jpg",
        "Сондор": "sondor.jpg",
        "Мишээл": "misheel.jpg",
        "Бөмбий": "bombii.jpg",
        "Намуун": "namuun.jpg",
        "Азтай": "aztai.jpg",
        "Сүүдэр": "suuder.jpg",
    }
    for title, in conn.execute(
        "SELECT DISTINCT title FROM listings WHERE owner_id IS NULL AND photo IS NULL AND demo_photo IS NULL"
    ):
        filename = files_by_title.get(title)
        if filename:
            conn.execute(
                """UPDATE listings SET photo=?, photo_type='image/jpeg'
                   WHERE owner_id IS NULL AND title=? AND photo IS NULL""",
                ((DEMO_PHOTOS / filename).read_bytes(), title),
            )


def valid_username(value):
    return bool(re.fullmatch(r"[\w.-]{3,32}", value))


def valid_email(value):
    return len(value) <= 128 and bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value))
