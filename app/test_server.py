"""HTTP acceptance tests for the backlog workflows."""
import json
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener

from app.server import Handler, SCHEMA, ThreadingHTTPServer, create_user


PHOTO = ('data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42'
         'mP8/x8AAwMCAO+jT1sAAAAASUVORK5CYII=')
PASSWORD = 'demo-account-2026'


class BacklogTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        database = Path(directory.name) / 'test.sqlite3'
        with closing(sqlite3.connect(database)) as db, db:
            db.executescript(SCHEMA)
            create_user(db, 'Moderator', 'admin@example.test', PASSWORD, 1)
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.addCleanup(server.server_close)
        server.database = database
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(server.shutdown)
        self.base = f'http://127.0.0.1:{server.server_port}'

    def client(self):
        return build_opener(HTTPCookieProcessor(CookieJar()))

    def api(self, client, path, data=None, expected=200):
        payload = None if data is None else json.dumps(data).encode()
        request = Request(self.base + '/api/' + path, payload, {'Content-Type': 'application/json'})
        try:
            response = client.open(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            self.assertEqual(response.status, expected, path)
            return json.load(response)

    def register(self, name):
        client = self.client()
        self.api(client, 'register', {'email': name + '@example.test',
                                      'name': name, 'password': PASSWORD})
        return client

    def test_end_to_end(self):
        owner, applicant, other = (self.register(name) for name in ('owner', 'applicant', 'other'))
        guest = self.client()
        with guest.open(self.base + '/community.html', timeout=5) as response:
            self.assertIn(b'community.js', response.read())
        self.api(owner, 'logout', {})
        self.assertIsNone(self.api(owner, 'state')['user'])
        self.api(owner, 'login', {'email': 'owner@example.test', 'password': 'bad'}, 401)
        self.api(owner, 'login', {'email': 'owner@example.test', 'password': PASSWORD})
        self.api(guest, 'register', {'email': 'owner@example.test', 'name': 'duplicate',
                                     'password': PASSWORD}, 409)
        pet = {'kind': 'adoption', 'name': 'Bongo', 'species': 'Dog', 'age': 24,
               'breed': 'Mixed', 'health': 'Vaccinated', 'location': 'Bayanzurkh', 'photo': PHOTO}
        self.api(guest, 'listings/create', pet, 401)
        self.api(owner, 'listings/create', pet)
        listing = self.api(guest, 'state')['listings'][0]
        self.assertEqual(listing['photo'], PHOTO)
        listing_id = listing['id']
        self.api(other, 'listings/delete', {'id': listing_id}, 403)
        self.api(owner, 'listings/edit', {**pet, 'id': listing_id, 'name': 'Bongo II', 'photo': ''})
        message = {'id': listing_id, 'message': 'I can provide a home.'}
        self.api(applicant, 'listings/apply', message)
        self.api(applicant, 'listings/apply', message, 409)
        application_id = self.api(applicant, 'state')['applications'][0]['id']
        self.assertEqual(self.api(other, 'state')['applications'], [])
        self.api(other, 'applications/approve', {'id': application_id}, 403)
        self.api(applicant, 'applications/edit', {'id': application_id, 'message': 'Updated.'})
        self.assertEqual(self.api(owner, 'state')['applications'][0]['message'], 'Updated.')
        self.api(applicant, 'applications/delete', {'id': application_id})
        self.api(applicant, 'listings/apply', message)
        self.api(other, 'listings/apply', message)
        incoming = self.api(owner, 'state')['applications']
        rejected = next(item for item in incoming if item['applicant_name'] == 'other')
        self.api(owner, 'applications/reject', {'id': rejected['id']})
        self.assertEqual(self.api(other, 'state')['applications'][0]['status'], 'rejected')
        competing = self.register('competing')
        self.api(competing, 'listings/apply', message)
        selected = next(item for item in incoming if item['applicant_name'] == 'applicant')
        self.api(owner, 'applications/approve', {'id': selected['id']})
        self.assertEqual(self.api(competing, 'state')['applications'][0]['status'], 'rejected')
        self.api(owner, 'listings/close', {'id': listing_id})
        self.assertEqual(self.api(guest, 'state')['listings'][0]['status'], 'adopted')

        for kind in ('lost', 'found'):
            notice = {**pet, 'kind': kind, 'event_date': '2026-12-17', 'contact': 'demo@example.test'}
            self.api(owner, 'listings/create', notice)
            new_listing = self.api(guest, 'state')['listings'][0]
            identifier = new_listing['id']
            self.assertEqual(new_listing['contact'], notice['contact'])
            self.api(applicant, 'listings/comment', {'id': identifier, 'message': 'I saw this pet.'})
            self.assertEqual(self.api(guest, 'state')['comments'][-1]['listing'], identifier)
            self.api(owner, 'listings/close', {'id': identifier})
            self.assertEqual(self.api(guest, 'state')['listings'][0]['status'], 'resolved')
        self.api(owner, 'listings/delete', {'id': identifier})
        moderator = self.client()
        self.api(moderator, 'login', {'email': 'admin@example.test', 'password': PASSWORD})
        targets = self.api(moderator, 'state')['listings']
        for target in targets:
            self.api(moderator, 'listings/delete', {'id': target['id']})
        self.assertEqual(self.api(guest, 'state')['listings'], [])
        self.assertEqual(self.api(guest, 'state')['comments'], [])
        self.assertEqual(self.api(applicant, 'state')['applications'], [])
