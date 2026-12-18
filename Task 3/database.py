"""SQLite relational schema and parameterized data-access layer."""
import sqlite3
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL CHECK(length(trim(title)) BETWEEN 1 AND 120),
    description TEXT NOT NULL CHECK(length(description) <= 1000)
);
CREATE TABLE IF NOT EXISTS modules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE RESTRICT,
    title TEXT NOT NULL CHECK(length(trim(title)) BETWEEN 1 AND 120),
    position INTEGER NOT NULL CHECK(position > 0),
    UNIQUE(course_id, position)
);
CREATE TABLE IF NOT EXISTS assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    module_id INTEGER NOT NULL REFERENCES modules(id) ON DELETE RESTRICT,
    title TEXT NOT NULL CHECK(length(trim(title)) BETWEEN 1 AND 120),
    due_date TEXT NOT NULL,
    completed INTEGER NOT NULL CHECK(completed IN (0, 1))
);
CREATE INDEX IF NOT EXISTS idx_assignments_module ON assignments(module_id);
"""


class NotFound(Exception):
    pass


class Conflict(Exception):
    pass


class InvalidReference(Exception):
    pass


def connect(path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize(path: str | Path) -> None:
    conn = connect(path)
    try:
        conn.executescript(SCHEMA)
    finally:
        conn.close()


class Repository:
    # Identifiers are application constants, never user-provided SQL.
    COLUMNS = {
        "courses": ("title", "description"),
        "modules": ("course_id", "title", "position"),
        "assignments": ("module_id", "title", "due_date", "completed"),
    }
    PARENTS = {"modules": ("course_id", "courses"),
               "assignments": ("module_id", "modules")}

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    @staticmethod
    def _record(row: sqlite3.Row) -> dict:
        record = dict(row)
        if "completed" in record:
            record["completed"] = bool(record["completed"])
        return record

    def list_records(self, table: str, parent_id: int | None = None) -> list[dict]:
        self.COLUMNS[table]
        if parent_id is not None:
            field, parent = self.PARENTS[table]
            self.get(parent, parent_id)
            rows = self.conn.execute(
                f"SELECT * FROM {table} WHERE {field}=? ORDER BY id", (parent_id,))
        else:
            rows = self.conn.execute(f"SELECT * FROM {table} ORDER BY id")
        return [self._record(row) for row in rows]

    def course_assignments(self, course_id: int) -> list[dict]:
        self.get("courses", course_id)
        rows = self.conn.execute(
            "SELECT a.* FROM assignments AS a JOIN modules AS m ON a.module_id=m.id "
            "WHERE m.course_id=? ORDER BY a.id", (course_id,))
        return [self._record(row) for row in rows]

    def get(self, table: str, item_id: int) -> dict:
        self.COLUMNS[table]
        row = self.conn.execute(
            f"SELECT * FROM {table} WHERE id=?", (item_id,)).fetchone()
        if row is None:
            raise NotFound(f"{table[:-1].capitalize()} {item_id} not found")
        return self._record(row)

    def _write(self, sql: str, params: tuple) -> sqlite3.Cursor:
        try:
            with self.conn:
                return self.conn.execute(sql, params)
        except sqlite3.IntegrityError as exc:
            if "UNIQUE constraint failed" in str(exc):
                raise Conflict("Module position already exists in this course") from exc
            if "FOREIGN KEY constraint failed" in str(exc):
                if sql.startswith("DELETE"):
                    raise Conflict("Delete related records before deleting this record") from exc
                raise InvalidReference("Referenced parent does not exist") from exc
            raise Conflict("Data violates a database constraint") from exc

    def _values(self, table: str, data: dict[str, Any]) -> tuple:
        return tuple(data[column] for column in self.COLUMNS[table])

    def create(self, table: str, data: dict) -> dict:
        cols = self.COLUMNS[table]
        placeholders = ", ".join("?" for _ in cols)
        cursor = self._write(
            f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders})",
            self._values(table, data))
        return self.get(table, cursor.lastrowid)

    def update(self, table: str, item_id: int, data: dict) -> dict:
        cols = self.COLUMNS[table]
        setters = ", ".join(f"{column}=?" for column in cols)
        cursor = self._write(f"UPDATE {table} SET {setters} WHERE id=?",
                             (*self._values(table, data), item_id))
        if cursor.rowcount == 0:
            raise NotFound(f"{table[:-1].capitalize()} {item_id} not found")
        return self.get(table, item_id)

    def delete(self, table: str, item_id: int) -> None:
        self.COLUMNS[table]
        cursor = self._write(f"DELETE FROM {table} WHERE id=?", (item_id,))
        if cursor.rowcount == 0:
            raise NotFound(f"{table[:-1].capitalize()} {item_id} not found")
