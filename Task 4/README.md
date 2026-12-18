# Task 4 — Study Planner

A full-stack, authenticated continuation of Task 3. Students can manage their
courses, assignments and tags in a personal workspace, publish selected
courses in a public catalog, and manage their own accounts.

**Stack:** FastAPI, Pydantic, PostgreSQL 17, psycopg (parameterized data access),
PyJWT, HTML/CSS/JavaScript, Nginx, Docker Compose.

## Quick start (Docker Desktop)

In the repository root:

```powershell
cd "Task 4"
docker compose up --build -d
docker compose ps
```

Wait until `db` and `backend` report healthy and `frontend` is running.
Open http://localhost:8004 in a browser.

- Public catalog: http://localhost:8004/#/catalog
- Sign in: http://localhost:8004/#/login
- Sign up: http://localhost:8004/#/signup
- Protected Planner: http://localhost:8004/#/planner
- Protected Profile: http://localhost:8004/#/profile
- Interactive API docs: http://localhost:8004/docs
- OpenAPI JSON: http://localhost:8004/openapi.json

Demo account: **demo01 / DemoPass123!** (prepopulated workspace with ten courses,
ten tasks and ten tags). Nine additional accounts, demo02–demo10, have profiles.
Sign up to get a separate, initially empty workspace.

Use `docker compose logs -f backend` for backend logs.
Stop with `docker compose down` (database data is preserved in a named volume).
To reset **all Task 4 data** to the seeded demo state, run
`docker compose down -v` and then `docker compose up --build -d`.
Do not use the reset command on a database containing data you intend to keep.

The default port is 8004 to avoid conflicts with Task 3. If occupied, change
only the host port in compose.yaml (e.g. `"8005:80"`) and update the Postman
baseUrl variable. The provided default credentials and JWT secret are for local
academic demonstration; configure your own values via .env for other deployments
(see .env.example; use a URL-safe database password because it is included in a
connection URL). Do not deploy the demo publicly.

## Architecture

```mermaid
flowchart LR
    B[Browser] -->|HTTP localhost:8004| F[Frontend / Nginx :80]
    F -->|/api and docs| A[FastAPI backend :8000]
    A -->|psycopg SQL| D[(PostgreSQL db :5432)]
    D --- V[(Persistent volume)]
```

Frontend, backend and database run as three independent Compose services on the
same internal network. Nginx serves the frontend and proxies API requests to the
backend by service name; PostgreSQL is not exposed on the host. The browser uses
same-origin requests and does not require CORS configuration. Startup health
checks ensure PostgreSQL is ready before API initialization and that the API
is ready before Nginx starts.

## Entities and relationships

```mermaid
erDiagram
    USERS ||--o| PROFILES : owns
    USERS ||--o{ COURSES : creates
    USERS ||--o{ TAGS : owns
    COURSES ||--o{ TASKS : contains
    TASKS ||--o{ TASK_TAGS : has
    TAGS ||--o{ TASK_TAGS : classifies
    USERS {
        int id PK
        string username UK
        string password_hash
        int token_version
    }
    PROFILES {
        int user_id PK,FK
        string display_name
        string bio
    }
    COURSES {
        int id PK
        int owner_id FK
        string title
        string description
        bool is_public
    }
    TASKS {
        int id PK
        int course_id FK
        string title
        date due_date
        bool completed
    }
    TAGS {
        int id PK
        int owner_id FK
        string name
    }
    TASK_TAGS {
        int task_id PK,FK
        int tag_id PK,FK
    }
```

- **One-to-one**: User ↔ Profile. Profiles use the user ID as their unique
  primary key; signup creates one automatically. Profile deletion does not
  delete the user; the user can recreate it.
- **One-to-many**: Course → Tasks. Each task belongs to exactly one course.
- **Many-to-many**: Tasks ↔ Tags through task_tags, whose composite primary key
  prevents duplicate links. Task POST, PUT, PATCH and DELETE manage these links;
  GET task / task tags reads them. One tag can label many tasks and one task can
  have many tags.
- Ownership: each course and tag belongs to its creating user; each task inherits
  ownership through its course. Tag associations are limited to that owner.

Seed data is inserted in one transaction at the first startup of an empty DB.

| Table | Initial records |
|---|---:|
| users | 10 |
| profiles | 10 |
| courses | 10 |
| tasks | 10 |
| tags | 10 |
| task_tags | 20 |

Primary/foreign keys enforce referential integrity. Deleting a course deletes
its tasks and their tag links; deleting a tag detaches it from tasks, without
deleting the tasks. Deleting an account removes all its owned data. The UI
confirms destructive actions.

## Authentication and authorization

Signup and login are public by necessity. All other POST, PUT, PATCH and DELETE
operations require a valid JWT. The two public GET endpoints are health and
catalog; other GETs require authentication, including reads of private entities.

Passwords are stored as salted scrypt hashes, never plaintext. After signup or
successful login, the API signs an HS256 JWT with a subject (user ID), issuer,
issue time, expiry (one hour) and token version. Requests send:

```http
Authorization: Bearer <access_token>
```

The backend validates the signature, expiry, issuer and token version, and
checks database ownership independently of the frontend. Invalid, expired and
revoked tokens return 401. Attempts to access another user's private resource
return 404 to avoid revealing whether it exists. When the password changes,
token_version increments and the API issues a new token: earlier tokens are
invalidated. Token storage is per tab using sessionStorage; logout clears it.
There is no refresh token: after expiry the user signs in again.

The app uses a client-side hash router. Its route guard redirects an anonymous
visitor away from Planner and Profile to Login; the central API wrapper also
clears invalid tokens on a 401 response. The backend remains the real security
boundary; a user cannot bypass authorization by calling endpoints directly.

## API reference (34 operations)

Base URL: http://localhost:8004. Send JSON request bodies with
Content-Type: application/json. Every endpoint except the four public routes
requires the Bearer token above. No query parameters.

### Public and authentication

| Method | URL | Body | Success |
|---|---|---|---|
| GET | /api/health | — | 200 status |
| GET | /api/catalog | — | 200 public courses array |
| POST | /api/auth/signup | Credentials | 201 token and user |
| POST | /api/auth/login | Credentials | 200 token and user |

### Current user and profile

| Method | URL | Body | Success |
|---|---|---|---|
| GET | /api/users/me | — | 200 user |
| PUT | /api/users/me | Username | 200 updated user |
| PATCH | /api/users/me | Username | 200 updated user |
| POST | /api/users/me/password | Password change | 200 new token and user |
| DELETE | /api/users/me | — | 204 no content |
| GET | /api/profile | — | 200 profile |
| POST | /api/profile | Profile | 201 created profile |
| PUT | /api/profile | Profile | 200 updated profile |
| PATCH | /api/profile | Partial profile | 200 updated profile |
| DELETE | /api/profile | — | 204 no content |

### Courses, tasks and tags

| Method | URL | Body | Success |
|---|---|---|---|
| GET | /api/courses | — | 200 owned courses |
| POST | /api/courses | Course | 201 course |
| GET | /api/courses/{item_id} | — | 200 course |
| PUT | /api/courses/{item_id} | Course | 200 course |
| PATCH | /api/courses/{item_id} | Partial course | 200 course |
| DELETE | /api/courses/{item_id} | — | 204 no content |
| GET | /api/tasks | — | 200 owned tasks |
| POST | /api/tasks | Task | 201 task |
| GET | /api/tasks/{item_id} | — | 200 task |
| PUT | /api/tasks/{item_id} | Task | 200 task |
| PATCH | /api/tasks/{item_id} | Partial task | 200 task |
| DELETE | /api/tasks/{item_id} | — | 204 no content |
| GET | /api/tags | — | 200 owned tags |
| POST | /api/tags | Tag | 201 tag |
| GET | /api/tags/{item_id} | — | 200 tag |
| PUT | /api/tags/{item_id} | Tag | 200 tag |
| PATCH | /api/tags/{item_id} | Partial tag | 200 tag |
| DELETE | /api/tags/{item_id} | — | 204 no content |
| GET | /api/courses/{course_id}/tasks | — | 200 tasks in course |
| GET | /api/tasks/{task_id}/tags | — | 200 related tags |

Path IDs are positive integers. POST/PUT use the full input schema (optional
values default as shown below). PATCH accepts only the fields to change.
List endpoints return JSON arrays; the create/read/update responses include
the saved object and its ID. Profile uses user_id instead of a separate ID.

### Example JSON bodies

Credentials:
```json
{"username":"student01","password":"ExamplePass123!"}
```
Username:
```json
{"username":"student02"}
```
Password change:
```json
{"current_password":"ExamplePass123!","new_password":"NewPass456!"}
```
Profile:
```json
{"display_name":"Student","bio":"Learning web development"}
```
Course:
```json
{"title":"Web Development","description":"REST and JWT","is_public":false}
```
Tag:
```json
{"name":"Backend"}
```
Task:
```json
{"course_id":1,"title":"Implement JWT","due_date":"2026-12-22","completed":false,"tag_ids":[1,2]}
```
Task PATCH:
```json
{"completed":true}
```

Example successful authentication response:
```json
{"access_token":"<signed JWT>","token_type":"bearer","expires_in":3600,"user":{"id":11,"username":"student01"}}
```
The actual IDs depend on the database; use IDs returned by successful POST
requests. A task response includes its tag_ids array; the related tag endpoint
returns the full tag objects.

Validation: username is 3–30 alphanumeric/underscore characters, passwords are
8–128 characters, course/task title is 1–120 characters, bio/description up to
500 characters, tag name 1–40 characters. Dates use YYYY-MM-DD, tag IDs are unique
positive integers; courses and tags must belong to the current user.
Unrecognized properties or invalid null values are rejected.

| Status | Meaning |
|---|---|
| 400 | Incorrect current password on password change |
| 401 | Missing, invalid, expired, revoked JWT or incorrect login |
| 404 | Missing resource or resource owned by another user |
| 409 | Duplicate username, tag name or existing profile; reference conflict |
| 422 | Invalid request, malformed date, invalid/foreign related ID |
| 405 | Unsupported method |

Error responses contain a detail field (a message or a list of field errors).
The frontend handles network failures, API errors, loading and disabled submit
states; expired authentication redirects to login.

## Postman Collection

Import **Study Planner Task 4.postman_collection.json** into Postman.
Check collection variable baseUrl = http://localhost:8004.
Run the complete collection in order. It creates a unique test account, logs in,
saves token and resource IDs automatically, exercises all 34 operations and
negative cases, changes the password, verifies the old token is revoked,
and deletes its own test records and account. The demo records are not modified.
The isolation checks assume the initial demo records (IDs 1) still exist.

## Tests

With Compose already running, run the integration suite inside the backend:

```powershell
docker compose exec backend python -m unittest -v
```

It checks seeded records, public routes, JWT authentication, expiry, password
rotation, CRUD, ownership and relationship behavior. The test-created accounts
are cleaned up. Run these tests against a local demo database.

Optional UI smoke test (install Playwright and Chromium on the host first):

```powershell
python -m pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```

The script checks public and protected routes, signup, CRUD, profile updates,
password change, login/logout and mobile layout, then deletes its test account.

## Defense walkthrough

1. Run Compose and show the three services in `docker compose ps`.
2. Open the public catalog without logging in. Visit #/planner or #/profile
   directly and show the redirect to Login.
3. Sign in as demo01 (or create a separate user). Explain login → JWT → Bearer
   header → signature/expiry/version validation → ownership check.
4. Show Planner: create a course, two tags and a task using the course and tags;
   edit the task, mark complete, then delete it. Explain the two relationships.
5. Open Profile, show the current user, update username and display name.
   Use a newly created disposable account for changing the password, so the demo
   credentials remain usable. Explain that the old token is rejected.
6. Log out and demonstrate that protected pages are no longer accessible.
7. Open Swagger and run the Postman collection; explain the 401, 404, 409 and
   422 error cases, particularly access without a token or to another user's data.

This is an academic local demonstration, not a production security configuration.

## Verification results

- PostgreSQL 17.12: all six tables seeded with 10/10/10/10/10/20 rows.
- 3 automated backend integration tests passed against real PostgreSQL.
- OpenAPI: all 34 business operations covered by Postman.
- Newman 6.2.3: 53 requests and 83 assertions passed with zero failures
  against a live Uvicorn server and PostgreSQL.
- Chromium / Playwright: public catalog, protected-route redirects, signup,
  login/logout, task create/edit/complete/delete, page reload, profile and
  password changes, and mobile-width check passed.
- Compose YAML parsed successfully. The verification server served the same
  static frontend and API on one origin; actual Nginx and Docker Compose
  container execution must be verified on Docker Desktop because the test
  environment did not have a Docker engine.
