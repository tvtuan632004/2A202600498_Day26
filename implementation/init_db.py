from __future__ import annotations

import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "school.sqlite3"

SCHEMA_SQL = """
DROP TABLE IF EXISTS enrollments;
DROP TABLE IF EXISTS courses;
DROP TABLE IF EXISTS students;

CREATE TABLE students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    cohort TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);

CREATE TABLE courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    credits INTEGER NOT NULL CHECK (credits > 0)
);

CREATE TABLE enrollments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    score REAL NOT NULL CHECK (score >= 0 AND score <= 100),
    status TEXT NOT NULL CHECK (status IN ('active', 'completed', 'dropped')),
    FOREIGN KEY (student_id) REFERENCES students(id),
    FOREIGN KEY (course_id) REFERENCES courses(id),
    UNIQUE (student_id, course_id)
);
"""

SEED_SQL = """
INSERT INTO students (name, cohort, email) VALUES
    ('An Nguyen', 'A1', 'an.nguyen@example.com'),
    ('Binh Tran', 'A1', 'binh.tran@example.com'),
    ('Chi Pham', 'B2', 'chi.pham@example.com'),
    ('Dung Le', 'B2', 'dung.le@example.com');

INSERT INTO courses (code, title, credits) VALUES
    ('MCP101', 'Model Context Protocol Basics', 3),
    ('SQL201', 'Practical SQLite', 4),
    ('PY150', 'Python Automation', 3);

INSERT INTO enrollments (student_id, course_id, score, status) VALUES
    (1, 1, 91.5, 'completed'),
    (1, 2, 87.0, 'active'),
    (2, 1, 78.5, 'completed'),
    (2, 3, 82.0, 'active'),
    (3, 2, 94.0, 'completed'),
    (4, 3, 69.5, 'active');
"""


def create_database(db_path: str | Path = DB_PATH) -> Path:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(SCHEMA_SQL)
        conn.executescript(SEED_SQL)
        conn.commit()
    return path


if __name__ == "__main__":
    created = create_database()
    print(f"Created database at {created}")
