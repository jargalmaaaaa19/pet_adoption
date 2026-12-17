"""Pet adoption demo server. Run with python -m app.server."""
import argparse
import base64
import binascii
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from contextlib import closing
from datetime import date
from functools import partial
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


CATALOG = Path(__file__).resolve().parent / 'catalog'
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
 salt TEXT NOT NULL, password TEXT NOT NULL, admin INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sessions (
 token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
 expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS listings (
 id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id),
 kind TEXT NOT NULL, name TEXT NOT NULL, species TEXT NOT NULL,
 age INTEGER, breed TEXT NOT NULL, health TEXT NOT NULL, location TEXT NOT NULL,
 event_date TEXT NOT NULL, photo TEXT NOT NULL, contact TEXT NOT NULL,
 description TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open'
);
CREATE TABLE IF NOT EXISTS applications (
 id INTEGER PRIMARY KEY, listing INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
 applicant INTEGER NOT NULL REFERENCES users(id), message TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending', UNIQUE(listing, applicant)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_approval ON applications(listing) WHERE status='approved';
CREATE TABLE IF NOT EXISTS comments (
 id INTEGER PRIMARY KEY, listing INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
 author INTEGER NOT NULL REFERENCES users(id), message TEXT NOT NULL
);
"""


class RequestError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def require(condition, message, status=400):
    if not condition:
        raise RequestError(message, status)


def field(data, key, limit, required=True):
    value = data.get(key, '')
    require(isinstance(value, str), f'{key}: текст оруулна уу')
    value = value.strip()
    require(len(value) <= limit and (value or not required), f'{key}: утгаа шалгана уу')
    return value


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 600_000).hex()


def create_user(db, name, email, password, admin=0):
    salt = secrets.token_hex(16)
    db.execute('INSERT INTO users(name,email,salt,password,admin) VALUES(?,?,?,?,?)',
               (name, email, salt, password_hash(password, salt), admin))


def listing_fields(data):
    kind = field(data, 'kind', 12)
    require(kind in {'adoption', 'lost', 'found'}, 'Зарын ангиллаа сонгоно уу')
    age = data.get('age')
    require((age is None and kind != 'adoption') or
            (type(age) is int and 0 <= age <= 1200), 'Насыг сараар оруулна уу')
    event_date = field(data, 'event_date', 10, kind != 'adoption')
    if event_date:
        try:
            require(date.fromisoformat(event_date).isoformat() == event_date,
                    'Огнооны хэлбэр буруу байна')
        except ValueError as exc:
            raise RequestError('Огноогоо шалгана уу') from exc
    photo = field(data, 'photo', 1_400_000)
    mime, _, encoded = photo.partition(',')
    signatures = {'data:image/jpeg;base64': b'\xff\xd8\xff',
                  'data:image/png;base64': b'\x89PNG\r\n\x1a\n',
                  'data:image/webp;base64': b'RIFF'}
    require(mime in signatures, 'JPEG, PNG эсвэл WebP зураг оруулна уу')
    try:
        decoded = base64.b64decode(encoded, validate=True)
    except binascii.Error as exc:
        raise RequestError('Зургийн өгөгдөл буруу байна') from exc
    require(len(decoded) <= 1_000_000 and decoded.startswith(signatures[mime]) and
            (mime != 'data:image/webp;base64' or decoded[8:12] == b'WEBP'),
            'Зургийн төрөл эсвэл хэмжээ буруу байна')
    return (kind, field(data, 'name', 100), field(data, 'species', 50), age,
            field(data, 'breed', 100, kind == 'adoption'),
            field(data, 'health', 1000, kind == 'adoption'), field(data, 'location', 150),
            event_date, photo, field(data, 'contact', 150, kind != 'adoption'),
            field(data, 'description', 2000, False))


class Handler(SimpleHTTPRequestHandler):
    STATIC = {'/index.html', '/community.html', '/community.js',
              '/demoPetListings.js', '/petFilters.js', '/petListingPrice.js'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(CATALOG), **kwargs)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path.startswith('/api/'):
            self.api(path)
        else:
            self.serve_static(super().do_GET)

    def do_HEAD(self):
        self.serve_static(super().do_HEAD)

    def serve_static(self, respond):
        path = urlsplit(self.path).path
        if path == '/':
            self.path = '/community.html'
            respond()
        elif path in self.STATIC:
            respond()
        else:
            self.send_error(404)

    def do_POST(self):
        self.api(urlsplit(self.path).path)

    def api(self, path):
        cookie = SimpleCookie(self.headers.get('Cookie', '')).get('pet_session')
        token = hashlib.sha256(cookie.value.encode()).hexdigest() if cookie else ''
        self.session_cookie = None
        try:
            data = {}
            if self.command == 'POST':
                require(self.headers.get_content_type() == 'application/json', 'JSON шаардлагатай', 415)
                length = self.headers.get('Content-Length', '')
                require(length.isdecimal() and 0 < int(length) <= 1_500_000,
                        'Өгөгдлийн хэмжээ тохирохгүй', 413)
                data = json.loads(self.rfile.read(int(length)))
                require(isinstance(data, dict), 'JSON объект шаардлагатай')
            with closing(sqlite3.connect(self.server.database)) as db, db:
                db.row_factory = sqlite3.Row
                db.execute('PRAGMA foreign_keys = ON')
                if self.command == 'POST':
                    db.execute('BEGIN IMMEDIATE')
                else:
                    db.execute('BEGIN')
                current = db.execute(
                    'SELECT users.id, name, admin FROM users JOIN sessions ON users.id=user_id '
                    'WHERE token=? AND expires > unixepoch()', (token,)).fetchone()
                result = self.dispatch(db, current, token, path, data)
            status = HTTPStatus.OK
        except RequestError as exc:
            status, result = exc.status, {'error': str(exc)}
        except (ValueError, UnicodeError):
            status, result = 400, {'error': 'Өгөгдлийн формат буруу байна'}
        except sqlite3.IntegrityError:
            status, result = 409, {'error': 'Энэ мэдээлэл давхардсан эсвэл төлөв нь өөрчлөгдсөн байна'}
        except sqlite3.OperationalError:
            status, result = 503, {'error': 'Түр хүлээгээд дахин оролдоно уу'}
        body = json.dumps(result, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        if status == 200 and self.session_cookie:
            self.send_header('Set-Cookie', self.session_cookie)
        self.end_headers()
        self.wfile.write(body)

    def dispatch(self, db, current, token, path, data):
        if self.command == 'GET':
            require(path == '/api/state', 'Хуудас олдсонгүй', 404)
            user_id = current['id'] if current else None
            listings = [dict(row) for row in db.execute(
                'SELECT listings.*, users.name AS owner_name FROM listings '
                'JOIN users ON owner=users.id ORDER BY listings.id DESC')]
            applications = [dict(row) for row in db.execute(
                'SELECT applications.*, listings.name AS pet, listings.owner, users.name AS applicant_name '
                'FROM applications JOIN listings ON listing=listings.id '
                'JOIN users ON applicant=users.id WHERE applicant=? OR owner=? ORDER BY applications.id DESC',
                (user_id, user_id))]
            comments = [dict(row) for row in db.execute(
                'SELECT comments.id, listing, message, name AS author FROM comments '
                'JOIN users ON author=users.id ORDER BY comments.id')]
            return {'user': dict(current) if current else None, 'listings': listings,
                    'applications': applications, 'comments': comments}
        if path in {'/api/register', '/api/login'}:
            email, password = field(data, 'email', 254).casefold(), field(data, 'password', 128)
            if path == '/api/register':
                require('@' in email and not any(ch.isspace() for ch in email) and len(password) >= 10,
                        'И-мэйл болон 10-аас доошгүй тэмдэгттэй нууц үг оруулна уу')
                create_user(db, field(data, 'name', 100), email, password)
            user = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
            digest = password_hash(password, user['salt'] if user else '00' * 16)
            require(user and hmac.compare_digest(digest, user['password']),
                    'И-мэйл эсвэл нууц үг буруу байна', 401)
            secret = secrets.token_urlsafe(32)
            db.execute('DELETE FROM sessions WHERE token=? OR expires <= unixepoch()', (token,))
            db.execute('INSERT INTO sessions VALUES(?,?,unixepoch()+43200)',
                       (hashlib.sha256(secret.encode()).hexdigest(), user['id']))
            secure = '; Secure' if os.getenv('PET_SECURE_COOKIE') == '1' else ''
            self.session_cookie = f'pet_session={secret}; Path=/; HttpOnly; SameSite=Lax; Max-Age=43200{secure}'
            return {'ok': True}
        require(current, 'Эхлээд нэвтэрнэ үү', 401)
        user_id = current['id']
        if path == '/api/logout':
            db.execute('DELETE FROM sessions WHERE token=?', (token,))
            self.session_cookie = 'pet_session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0'
            return {'ok': True}
        if path == '/api/listings/create':
            db.execute('INSERT INTO listings(owner,kind,name,species,age,breed,health,location,event_date,'
                       'photo,contact,description) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                       (user_id, *listing_fields(data)))
            return {'ok': True}
        group, _, action = path.removeprefix('/api/').partition('/')
        require(group in {'listings', 'applications'}, 'Үйлдэл олдсонгүй', 404)
        identifier = data.get('id')
        require(type(identifier) is int and 0 < identifier < 2**63, 'Дугаар буруу байна')
        if group == 'applications':
            self.application_action(db, user_id, identifier, action, data)
        else:
            self.listing_action(db, current, identifier, action, data)
        return {'ok': True}

    def listing_action(self, db, current, identifier, action, data):
        listing = db.execute('SELECT * FROM listings WHERE id=?', (identifier,)).fetchone()
        require(listing, 'Зар олдсонгүй', 404)
        owner = listing['owner'] == current['id']
        if action == 'delete':
            require(owner or current['admin'], 'Устгах эрхгүй', 403)
            db.execute('DELETE FROM listings WHERE id=?', (identifier,))
        elif action == 'close':
            require(owner, 'Зөвхөн зарын эзэн хаах боломжтой', 403)
            require(listing['status'] == 'open', 'Зар аль хэдийн хаагдсан', 409)
            status = 'adopted' if listing['kind'] == 'adoption' else 'resolved'
            db.execute('UPDATE listings SET status=? WHERE id=?', (status, identifier))
            db.execute("UPDATE applications SET status='rejected' WHERE listing=? AND status='pending'",
                       (identifier,))
        elif action == 'edit':
            require(owner, 'Зөвхөн зарын эзэн засах боломжтой', 403)
            fields = listing_fields({**data, 'kind': listing['kind'],
                                     'photo': data.get('photo') or listing['photo']})
            db.execute('UPDATE listings SET kind=?,name=?,species=?,age=?,breed=?,health=?,location=?,'
                       'event_date=?,photo=?,contact=?,description=? WHERE id=?', (*fields, identifier))
        elif action == 'apply':
            require(not owner, 'Өөрийн зар дээр хүсэлт илгээх боломжгүй', 403)
            require(listing['kind'] == 'adoption' and listing['status'] == 'open',
                    'Нээлттэй үрчлүүлэх зар сонгоно уу', 409)
            require(not db.execute("SELECT 1 FROM applications WHERE listing=? AND status='approved'",
                                   (identifier,)).fetchone(), 'Эзэн хүсэлт сонгосон байна', 409)
            db.execute('INSERT INTO applications(listing,applicant,message) VALUES(?,?,?)',
                       (identifier, current['id'], field(data, 'message', 1500)))
        elif action == 'comment':
            require(listing['kind'] in {'lost', 'found'} and listing['status'] == 'open',
                    'Нээлттэй алга болсон эсвэл олдсон зар сонгоно уу', 409)
            db.execute('INSERT INTO comments(listing,author,message) VALUES(?,?,?)',
                       (identifier, current['id'], field(data, 'message', 1000)))
        else:
            raise RequestError('Үйлдэл олдсонгүй', 404)

    def application_action(self, db, user_id, identifier, action, data):
        row = db.execute(
            'SELECT applications.*, owner, listings.status AS listing_status FROM applications '
            'JOIN listings ON listing=listings.id WHERE applications.id=?', (identifier,)).fetchone()
        require(row, 'Хүсэлт олдсонгүй', 404)
        require(action in {'edit', 'delete', 'approve', 'reject'}, 'Үйлдэл олдсонгүй', 404)
        expected_user = row['applicant'] if action in {'edit', 'delete'} else row['owner']
        require(user_id == expected_user, 'Хүсэлтийг өөрчлөх эрхгүй', 403)
        require(row['status'] == 'pending' and row['listing_status'] == 'open',
                'Зөвхөн хүлээгдэж буй хүсэлтийг өөрчилнө', 409)
        if action == 'edit':
            db.execute('UPDATE applications SET message=? WHERE id=?',
                       (field(data, 'message', 1500), identifier))
        elif action == 'delete':
            db.execute('DELETE FROM applications WHERE id=?', (identifier,))
        else:
            db.execute('UPDATE applications SET status=? WHERE id=?',
                       ('approved' if action == 'approve' else 'rejected', identifier))
            if action == 'approve':
                db.execute("UPDATE applications SET status='rejected' WHERE listing=? AND status='pending'",
                           (row['listing'],))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', default=3000, type=int)
    parser.add_argument('--database', default='pet-adoption.sqlite3')
    args = parser.parse_args()
    with closing(sqlite3.connect(args.database)) as db, db:
        db.executescript(SCHEMA)
        admin_email = os.getenv('PET_ADMIN_EMAIL', '').strip().casefold()
        admin_password = os.getenv('PET_ADMIN_PASSWORD', '')
        if admin_email and admin_password:
            if len(admin_password) < 10:
                parser.error('PET_ADMIN_PASSWORD must be at least 10 characters')
            existing = db.execute('SELECT admin FROM users WHERE email=?', (admin_email,)).fetchone()
            if existing is None:
                create_user(db, 'Администратор', admin_email, admin_password, 1)
            elif not existing[0]:
                parser.error('The configured admin email belongs to a regular account')
    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        server.database = args.database
        print(f'Pet Adoption: http://{args.host}:{server.server_port}/community.html', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
