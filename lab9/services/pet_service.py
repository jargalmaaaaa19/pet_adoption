"""SQLite-backed pet listing service with validation and rollback handling."""

import sqlite3
from threading import RLock

from lab9.exceptions import DatabaseError, NotFoundError, ValidationError


class PetService:
    """CRUD service for adoption listings, using a small SQLite database."""

    def __init__(self, database_path=":memory:"):
        self._lock = RLock()
        try:
            self._connection = sqlite3.connect(
                database_path, check_same_thread=False
            )
            self._connection.row_factory = sqlite3.Row
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS pets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    species TEXT NOT NULL,
                    age INTEGER NOT NULL CHECK (age >= 0),
                    is_adopted INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            self._connection.commit()
        except sqlite3.Error as error:
            raise DatabaseError("Амьтны мэдээллийн санг эхлүүлж чадсангүй") from error

    def list_pets(self):
        with self._lock:
            try:
                rows = self._connection.execute(
                    "SELECT id, name, species, age, is_adopted FROM pets ORDER BY id"
                ).fetchall()
                return [self._serialize(row) for row in rows]
            except sqlite3.Error as error:
                raise DatabaseError("Амьтдын жагсаалтыг авахад алдаа гарлаа") from error

    def get_pet(self, pet_id):
        pet_id = self._validate_id(pet_id)
        with self._lock:
            try:
                row = self._connection.execute(
                    "SELECT id, name, species, age, is_adopted FROM pets WHERE id = ?",
                    (pet_id,),
                ).fetchone()
            except sqlite3.Error as error:
                raise DatabaseError("Амьтны мэдээллийг авахад алдаа гарлаа") from error
        if row is None:
            raise NotFoundError("Амьтан", pet_id)
        return self._serialize(row)

    def create_pet(self, name, species, age):
        values = self._validate_pet_data(name, species, age)
        with self._lock:
            try:
                cursor = self._connection.execute(
                    "INSERT INTO pets (name, species, age) VALUES (?, ?, ?)", values
                )
                self._connection.commit()
                pet_id = cursor.lastrowid
            except sqlite3.Error as error:
                self._connection.rollback()
                raise DatabaseError("Амьтны зарлал үүсгэхэд алдаа гарлаа") from error
        return self.get_pet(pet_id)

    def update_pet(self, pet_id, **changes):
        pet_id = self._validate_id(pet_id)
        current = self.get_pet(pet_id)
        allowed = {"name", "species", "age", "is_adopted"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValidationError("Зөвшөөрөөгүй талбар байна", {"fields": sorted(unknown)})

        name = changes.get("name", current["name"])
        species = changes.get("species", current["species"])
        age = changes.get("age", current["age"])
        name, species, age = self._validate_pet_data(name, species, age)
        is_adopted = changes.get("is_adopted", current["is_adopted"])
        if not isinstance(is_adopted, bool):
            raise ValidationError("is_adopted талбар true эсвэл false байна")

        with self._lock:
            try:
                self._connection.execute(
                    """UPDATE pets SET name = ?, species = ?, age = ?, is_adopted = ?
                       WHERE id = ?""",
                    (name, species, age, int(is_adopted), pet_id),
                )
                self._connection.commit()
            except sqlite3.Error as error:
                self._connection.rollback()
                raise DatabaseError("Амьтны зарлал шинэчлэхэд алдаа гарлаа") from error
        return self.get_pet(pet_id)

    def delete_pet(self, pet_id):
        pet = self.get_pet(pet_id)
        with self._lock:
            try:
                self._connection.execute("DELETE FROM pets WHERE id = ?", (pet["id"],))
                self._connection.commit()
            except sqlite3.Error as error:
                self._connection.rollback()
                raise DatabaseError("Амьтны зарлалыг устгахад алдаа гарлаа") from error
        return pet

    @staticmethod
    def _validate_id(pet_id):
        if isinstance(pet_id, bool) or not isinstance(pet_id, int) or pet_id < 1:
            raise ValidationError("Амьтны ID эерэг бүхэл тоо байх ёстой")
        return pet_id

    @staticmethod
    def _validate_pet_data(name, species, age):
        if not isinstance(name, str) or not name.strip():
            raise ValidationError("Амьтны нэр хоосон байж болохгүй", {"field": "name"})
        if not isinstance(species, str) or not species.strip():
            raise ValidationError("Амьтны төрөл хоосон байж болохгүй", {"field": "species"})
        if isinstance(age, bool) or not isinstance(age, int) or age < 0:
            raise ValidationError("Нас 0 эсвэл түүнээс дээш бүхэл тоо байх ёстой", {"field": "age"})
        return name.strip(), species.strip(), age

    @staticmethod
    def _serialize(row):
        return {
            "id": row["id"],
            "name": row["name"],
            "species": row["species"],
            "age": row["age"],
            "is_adopted": bool(row["is_adopted"]),
        }
