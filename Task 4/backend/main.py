"""Study Planner Task 4: authenticated REST API backed by PostgreSQL."""
from contextlib import asynccontextmanager
from typing import Annotated

import jwt
import psycopg
from fastapi import Depends, FastAPI, HTTPException, Path, Response
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import ValidationError

from database import connect, initialize
from models import (Credentials, UserUpdate, PasswordChange, ProfileInput, ProfilePatch,
                    CourseInput, CoursePatch, TaskInput, TaskPatch, TagInput, TagPatch)
from security import decode_token, hash_password, issue_token, verify_password


@asynccontextmanager
async def lifespan(app):
    initialize()
    yield


app = FastAPI(title="Study Planner — Task 4", version="1.0.0", lifespan=lifespan)
bearer = HTTPBearer(auto_error=False)
ID = Annotated[int, Path(gt=0)]


def db_session():
    with connect() as db:
        yield db


DB = Annotated[psycopg.Connection, Depends(db_session)]


def fail(status, detail):
    raise HTTPException(status, detail, headers={"WWW-Authenticate": "Bearer"} if status == 401 else None)


def authenticated(db: DB, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None:
        fail(401, "Authentication required")
    try:
        claims = decode_token(credentials.credentials)
        uid = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        fail(401, "Invalid or expired access token")
    user = db.execute("SELECT id,username,token_version FROM users WHERE id=%s", (uid,)).fetchone()
    if not user or user["token_version"] != claims["ver"]:
        fail(401, "Access token no longer valid")
    return user


Current = Annotated[dict, Depends(authenticated)]


@app.exception_handler(psycopg.errors.UniqueViolation)
async def unique_error(request, exc):
    return JSONResponse(status_code=409, content={"detail": "A record with that unique value already exists"})


@app.exception_handler(psycopg.errors.ForeignKeyViolation)
async def fk_error(request, exc):
    return JSONResponse(status_code=409, content={"detail": "Related record was changed or deleted"})


def public_user(user):
    return {"id": user["id"], "username": user["username"]}


def merged(current, patch, schema):
    fields = schema.model_fields
    data = {key: current[key] for key in fields}
    data.update(patch.model_dump(exclude_unset=True))
    try:
        return schema.model_validate(data).model_dump()
    except ValidationError as e:
        fail(422, e.errors(include_context=False, include_url=False, include_input=False))


@app.get("/api/health", tags=["Public"])
def health(db: DB):
    db.execute("SELECT 1")
    return {"status": "healthy"}


@app.get("/api/catalog", tags=["Public"])
def catalog(db: DB):
    return db.execute("SELECT id,title,description FROM courses WHERE is_public=TRUE ORDER BY id").fetchall()


@app.post("/api/auth/signup", status_code=201, tags=["Authentication"])
def signup(body: Credentials, db: DB):
    with db.transaction():
        user = db.execute("INSERT INTO users(username,password_hash) VALUES(%s,%s) "
                          "RETURNING id,username,token_version",
                          (body.username, hash_password(body.password))).fetchone()
        db.execute("INSERT INTO profiles(user_id,display_name) VALUES(%s,%s)", (user["id"], body.username))
    return {**issue_token(user), "user": public_user(user)}


@app.post("/api/auth/login", tags=["Authentication"])
def login(body: Credentials, db: DB):
    user = db.execute("SELECT * FROM users WHERE username=%s", (body.username,)).fetchone()
    if not user or not verify_password(body.password, user["password_hash"]):
        fail(401, "Invalid username or password")
    return {**issue_token(user), "user": public_user(user)}


@app.get("/api/users/me", tags=["Account"])
def me(user: Current):
    return public_user(user)


def change_username(body, user, db):
    row = db.execute("UPDATE users SET username=%s WHERE id=%s RETURNING id,username",
                     (body.username, user["id"])).fetchone()
    if row is None:
        fail(404, "Account not found")
    return row


@app.put("/api/users/me", tags=["Account"])
def replace_user(body: UserUpdate, user: Current, db: DB):
    return change_username(body, user, db)


@app.patch("/api/users/me", tags=["Account"])
def patch_user(body: UserUpdate, user: Current, db: DB):
    return change_username(body, user, db)


@app.post("/api/users/me/password", tags=["Account"])
def change_password(body: PasswordChange, user: Current, db: DB):
    with db.transaction():
        current = db.execute("SELECT * FROM users WHERE id=%s FOR UPDATE", (user["id"],)).fetchone()
        if not current or not verify_password(body.current_password, current["password_hash"]):
            fail(400, "Current password is incorrect")
        if body.current_password == body.new_password:
            fail(422, "New password must differ from current password")
        row = db.execute("UPDATE users SET password_hash=%s,token_version=token_version+1 "
                         "WHERE id=%s RETURNING id,username,token_version",
                         (hash_password(body.new_password), user["id"])).fetchone()
    return {**issue_token(row), "user": public_user(row)}


@app.delete("/api/users/me", status_code=204, tags=["Account"])
def delete_user(user: Current, db: DB):
    db.execute("DELETE FROM users WHERE id=%s", (user["id"],))
    return Response(status_code=204)


def profile_row(db, uid):
    row = db.execute("SELECT * FROM profiles WHERE user_id=%s", (uid,)).fetchone()
    if row is None:
        fail(404, "Profile not found")
    return row


@app.get("/api/profile", tags=["Profile"])
def get_profile(user: Current, db: DB):
    return profile_row(db, user["id"])


@app.post("/api/profile", status_code=201, tags=["Profile"])
def create_profile(body: ProfileInput, user: Current, db: DB):
    return db.execute("INSERT INTO profiles(user_id,display_name,bio) VALUES(%s,%s,%s) RETURNING *",
                      (user["id"], body.display_name, body.bio)).fetchone()


def save_profile(data, uid, db):
    row = db.execute("UPDATE profiles SET display_name=%s,bio=%s WHERE user_id=%s RETURNING *",
                     (data["display_name"], data["bio"], uid)).fetchone()
    if row is None:
        fail(404, "Profile not found")
    return row


@app.put("/api/profile", tags=["Profile"])
def replace_profile(body: ProfileInput, user: Current, db: DB):
    return save_profile(body.model_dump(), user["id"], db)


@app.patch("/api/profile", tags=["Profile"])
def patch_profile(body: ProfilePatch, user: Current, db: DB):
    return save_profile(merged(profile_row(db, user["id"]), body, ProfileInput), user["id"], db)


@app.delete("/api/profile", status_code=204, tags=["Profile"])
def delete_profile(user: Current, db: DB):
    if not db.execute("DELETE FROM profiles WHERE user_id=%s", (user["id"],)).rowcount:
        fail(404, "Profile not found")
    return Response(status_code=204)


# All identifiers below are internal constants, never client-supplied SQL.
TASK_SELECT = """SELECT t.*, ARRAY(SELECT tt.tag_id FROM task_tags tt
                 WHERE tt.task_id=t.id ORDER BY tt.tag_id) AS tag_ids
                 FROM tasks t JOIN courses c ON c.id=t.course_id"""


def records(db, resource, uid, item_id=None):
    if resource == "tasks":
        sql = TASK_SELECT + " WHERE c.owner_id=%s"
        id_field = "t.id"
    else:
        sql = f"SELECT * FROM {resource} WHERE owner_id=%s"
        id_field = "id"
    if item_id is not None:
        row = db.execute(sql + f" AND {id_field}=%s", (uid, item_id)).fetchone()
        if not row:
            fail(404, f"{resource[:-1].capitalize()} not found")
        return row
    return db.execute(sql + f" ORDER BY {id_field}", (uid,)).fetchall()


def write_record(db, resource, uid, data, item_id=None):
    with db.transaction():
        if item_id is not None:
            records(db, resource, uid, item_id)
        if resource == "tasks":
            if not db.execute("SELECT 1 FROM courses WHERE id=%s AND owner_id=%s",
                              (data["course_id"], uid)).fetchone():
                fail(422, "Course must belong to the current user")
            tags = data.pop("tag_ids")
            if tags:
                count = db.execute("SELECT COUNT(*) AS n FROM tags WHERE owner_id=%s AND id=ANY(%s)",
                                   (uid, tags)).fetchone()["n"]
                if count != len(tags):
                    fail(422, "All tags must belong to the current user")
        else:
            data["owner_id"] = uid
        cols = list(data)
        values = tuple(data.values())
        if item_id is None:
            placeholders = ",".join(["%s"] * len(cols))
            item_id = db.execute(f"INSERT INTO {resource} ({','.join(cols)}) VALUES ({placeholders}) RETURNING id",
                                 values).fetchone()["id"]
        else:
            setters = ",".join(f"{key}=%s" for key in cols)
            db.execute(f"UPDATE {resource} SET {setters} WHERE id=%s", (*values, item_id))
        if resource == "tasks":
            db.execute("DELETE FROM task_tags WHERE task_id=%s", (item_id,))
            for tag_id in tags:
                db.execute("INSERT INTO task_tags(task_id,tag_id) VALUES(%s,%s)", (item_id, tag_id))
        return records(db, resource, uid, item_id)


def register_crud(resource, schema, patch_schema):
    """Register six typed, ownership-scoped routes per resource."""
    base = f"/api/{resource}"
    tag = [resource.capitalize()]

    def list_items(user: Current, db: DB):
        return records(db, resource, user["id"])

    def get_item(item_id: ID, user: Current, db: DB):
        return records(db, resource, user["id"], item_id)

    def create_item(body: schema, user: Current, db: DB):
        return write_record(db, resource, user["id"], body.model_dump())

    def replace_item(item_id: ID, body: schema, user: Current, db: DB):
        return write_record(db, resource, user["id"], body.model_dump(), item_id)

    def patch_item(item_id: ID, body: patch_schema, user: Current, db: DB):
        data = merged(records(db, resource, user["id"], item_id), body, schema)
        return write_record(db, resource, user["id"], data, item_id)

    def delete_item(item_id: ID, user: Current, db: DB):
        with db.transaction():
            records(db, resource, user["id"], item_id)
            db.execute(f"DELETE FROM {resource} WHERE id=%s", (item_id,))
        return Response(status_code=204)

    for fn, method, suffix, code in (
        (list_items, "GET", "", 200), (get_item, "GET", "/{item_id}", 200),
        (create_item, "POST", "", 201), (replace_item, "PUT", "/{item_id}", 200),
        (patch_item, "PATCH", "/{item_id}", 200), (delete_item, "DELETE", "/{item_id}", 204)
    ):
        app.add_api_route(base + suffix, fn, methods=[method], status_code=code,
                          name=f"{fn.__name__}_{resource}", tags=tag)


register_crud("courses", CourseInput, CoursePatch)
register_crud("tasks", TaskInput, TaskPatch)
register_crud("tags", TagInput, TagPatch)


@app.get("/api/courses/{course_id}/tasks", tags=["Courses"])
def course_tasks(course_id: ID, user: Current, db: DB):
    records(db, "courses", user["id"], course_id)
    return db.execute(TASK_SELECT + " WHERE c.owner_id=%s AND t.course_id=%s ORDER BY t.id",
                      (user["id"], course_id)).fetchall()


@app.get("/api/tasks/{task_id}/tags", tags=["Tasks"])
def task_tags(task_id: ID, user: Current, db: DB):
    records(db, "tasks", user["id"], task_id)
    return db.execute("SELECT g.* FROM tags g JOIN task_tags tt ON tt.tag_id=g.id "
                      "WHERE tt.task_id=%s AND g.owner_id=%s ORDER BY g.id", (task_id, user["id"])).fetchall()
