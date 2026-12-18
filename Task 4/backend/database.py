"""PostgreSQL schema, persistent storage and idempotent demonstration seed."""
import os

import psycopg
from psycopg.rows import dict_row

from security import hash_password

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username VARCHAR(30) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    token_version INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS profiles (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    display_name VARCHAR(80) NOT NULL,
    bio VARCHAR(500) NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS courses (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(120) NOT NULL,
    description VARCHAR(500) NOT NULL DEFAULT '',
    is_public BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    title VARCHAR(120) NOT NULL,
    due_date DATE NOT NULL,
    completed BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE TABLE IF NOT EXISTS tags (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(40) NOT NULL,
    UNIQUE(owner_id, name)
);
CREATE TABLE IF NOT EXISTS task_tags (
    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY(task_id, tag_id)
);
CREATE INDEX IF NOT EXISTS courses_owner_idx ON courses(owner_id);
CREATE INDEX IF NOT EXISTS tasks_course_idx ON tasks(course_id);
CREATE INDEX IF NOT EXISTS task_tags_tag_idx ON task_tags(tag_id);
"""

DEMO_COURSES = [
    ("Web Application Development", "REST APIs, authentication and Docker"),
    ("Software Architecture", "Design patterns and maintainable systems"),
    ("Machine Learning", "Classification and evaluation"),
    ("Database Systems", "Relational modeling and SQL"),
    ("Mobile Programming", "Kotlin and Jetpack Compose"),
    ("Computer Networks", "Protocols and distributed communication"),
    ("Operating Systems", "Processes, memory and concurrency"),
    ("Cloud Computing", "Containers and deployment"),
    ("Research Methods", "Literature review and experimental design"),
    ("Game Development", "Game systems and technical prototypes"),
]
DEMO_TASKS = [
    "Implement JWT authentication", "Draw component diagram", "Evaluate classification model",
    "Design normalized schema", "Build profile screen", "Review HTTP and TCP",
    "Practice scheduling algorithms", "Write Docker Compose file", "Draft methodology",
    "Prototype inventory system",
]
DEMO_TAGS = ["Backend", "Frontend", "Research", "Database", "Reading", "Lab",
             "Testing", "Docker", "Presentation", "Review"]


def connect():
    return psycopg.connect(os.environ.get("DATABASE_URL",
        "postgresql://planner:planner_local@localhost:5432/planner"), row_factory=dict_row,
        autocommit=True)


def initialize():
    with connect() as db, db.transaction():
        # Serialize initialization if two backend processes start at the same time.
        db.execute("SELECT pg_advisory_xact_lock(702040)")
        db.execute(SCHEMA)
        if db.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]:
            return
        owner = None
        for i in range(1, 11):
            user = db.execute("INSERT INTO users(username,password_hash) VALUES(%s,%s) RETURNING id",
                              (f"demo{i:02}", hash_password("DemoPass123!"))).fetchone()
            db.execute("INSERT INTO profiles(user_id,display_name,bio) VALUES(%s,%s,%s)",
                       (user["id"], f"Demo Student {i:02}", "Study Planner demonstration profile."))
            if i == 1:
                owner = user["id"]
        tag_ids = [db.execute("INSERT INTO tags(owner_id,name) VALUES(%s,%s) RETURNING id",
                              (owner, name)).fetchone()["id"] for name in DEMO_TAGS]
        for i, (title, description) in enumerate(DEMO_COURSES):
            course = db.execute("INSERT INTO courses(owner_id,title,description,is_public) "
                                "VALUES(%s,%s,%s,TRUE) RETURNING id",
                                (owner, title, description)).fetchone()["id"]
            task = db.execute("INSERT INTO tasks(course_id,title,due_date,completed) "
                              "VALUES(%s,%s,%s,%s) RETURNING id",
                              (course, DEMO_TASKS[i], f"2026-12-{20+i:02}", i in (3, 5, 7))).fetchone()["id"]
            for tag in (tag_ids[i], tag_ids[(i+1) % len(tag_ids)]):
                db.execute("INSERT INTO task_tags(task_id,tag_id) VALUES(%s,%s)", (task, tag))
