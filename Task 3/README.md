# Task 3 — Study Planner REST API

A standalone backend for organizing university courses, modules and assignments.
Built with **Python, FastAPI, Pydantic and SQLite**. The parameterized
`Repository` class is the data-access mechanism (no ORM required).
There are **19 business API operations (10 distinct URL patterns)** including complete CRUD for all three
entities and four endpoints for related data.

## Data model

```mermaid
erDiagram
    COURSE ||--o{ MODULE : contains
    MODULE ||--o{ ASSIGNMENT : includes
    COURSE {
        int id PK
        string title
        string description
    }
    MODULE {
        int id PK
        int course_id FK
        string title
        int position
    }
    ASSIGNMENT {
        int id PK
        int module_id FK
        string title
        date due_date
        boolean completed
    }
```

Both relationships are one-to-many. Every module belongs to exactly one course;
every assignment belongs to exactly one module. SQLite enforces foreign keys,
unique module positions within a course, and restrictive parent deletion.
Related lists are sorted by ID. Data persists in a SQLite file.

## Run locally

With Python 3.10+ (tested on 3.12), open a terminal in the repository:

```powershell
cd "Task 3"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8003
```

On macOS/Linux use `source .venv/bin/activate` instead of the PowerShell
activation command. The database schema is created automatically on startup;
no manual migrations or seed data are required.

- Base URL: http://localhost:8003
- Swagger UI: http://localhost:8003/docs
- ReDoc: http://localhost:8003/redoc
- OpenAPI schema: http://localhost:8003/openapi.json

Alternatively, with Docker Desktop installed, run `docker compose up --build -d`
from this folder. The API is served on the same port, with a persistent database
volume. Stop it with `docker compose down`. Do not start the local and Docker
versions simultaneously on the same port. Docker is optional.

## API reference

All URLs below are relative to the base URL. Requests with bodies use
`Content-Type: application/json`. Path IDs must be positive integers.
There are no query parameters. PUT replaces the resource using the same body
schema as POST; optional omitted fields use their defaults.

| Method | URL | Parameters/body | Expected success response |
|---|---|---|---|
| GET | /api/courses | None | 200, array of Courses |
| POST | /api/courses | Course input | 201, created Course |
| GET | /api/courses/{course_id} | course_id | 200, Course |
| PUT | /api/courses/{course_id} | course_id + Course input | 200, updated Course |
| DELETE | /api/courses/{course_id} | course_id | 204, empty body |
| GET | /api/courses/{course_id}/modules | course_id | 200, array of Modules |
| GET | /api/courses/{course_id}/assignments | course_id | 200, array of Assignments across all course modules |
| GET | /api/modules | None | 200, array of Modules |
| POST | /api/modules | Module input | 201, created Module |
| GET | /api/modules/{module_id} | module_id | 200, Module |
| PUT | /api/modules/{module_id} | module_id + Module input | 200, updated Module |
| DELETE | /api/modules/{module_id} | module_id | 204, empty body |
| GET | /api/modules/{module_id}/course | module_id | 200, parent Course |
| GET | /api/modules/{module_id}/assignments | module_id | 200, array of Assignments |
| GET | /api/assignments | None | 200, array of Assignments |
| POST | /api/assignments | Assignment input | 201, created Assignment |
| GET | /api/assignments/{assignment_id} | assignment_id | 200, Assignment |
| PUT | /api/assignments/{assignment_id} | assignment_id + Assignment input | 200, updated Assignment |
| DELETE | /api/assignments/{assignment_id} | assignment_id | 204, empty body |

### Request bodies and response examples

**Course input:**

```json
{"title":"Web Application Development","description":"REST API fundamentals"}
```

**Course response:**

```json
{"id":1,"title":"Web Application Development","description":"REST API fundamentals"}
```

**Module input:**

```json
{"course_id":1,"title":"REST and ORM","position":1}
```

**Module response:**

```json
{"id":1,"course_id":1,"title":"REST and ORM","position":1}
```

**Assignment input:**

```json
{"module_id":1,"title":"Task 3","due_date":"2026-12-18","completed":false}
```

**Assignment response:**

```json
{"id":1,"module_id":1,"title":"Task 3","due_date":"2026-12-18","completed":false}
```

A list response is a JSON array of the corresponding objects, or `[]` when
there are no records. Replace example IDs with IDs returned by POST.

### Validation rules

- All titles: non-blank after trimming, maximum 120 characters.
- Course description: optional string, maximum 1000 characters, defaults to empty.
- Module: existing positive integer course_id and positive integer position,
  unique within that course.
- Assignment: existing positive integer module_id; due_date (ISO date,
  YYYY-MM-DD); completed is a JSON boolean (default false).
- Unexpected body fields are rejected; IDs are database-generated.
- A course cannot be deleted while it has modules; a module cannot be deleted
  while it has assignments. Delete children first.

### Errors

| Status | Meaning |
|---|---|
| 404 Not Found | A requested resource or nested endpoint parent ID does not exist |
| 409 Conflict | Duplicate module position, or deleting a parent that still has children |
| 422 Unprocessable Entity | Invalid JSON/body/path fields or nonexistent foreign key |
| 405 Method Not Allowed | HTTP method not supported for this route |

Examples: `{"detail":"Course 999999 not found"}` (404);
`{"detail":"Module position already exists in this course"}` (409).
FastAPI/Pydantic validation errors return a JSON `detail` array identifying
invalid fields; foreign key errors return a string in `detail`.

## Postman

1. Start the API.
2. Import `Study Planner.postman_collection.json` in Postman.
3. Confirm the collection variable `baseUrl` is `http://localhost:8003`.
4. Run the whole collection in its saved order using Collection Runner.

The collection creates its own course, module and assignment, stores returned IDs
in collection variables, exercises all 19 operations, checks validation errors,
and deletes only the test records in child-to-parent order. It can be rerun
without assuming any preexisting IDs. Individual detail requests require the
corresponding creation request to have run first.

## Automated tests

```powershell
python -m unittest -v
```

Tests use isolated temporary databases, verify the requests in the Postman
collection, check relationship integrity and persistent data, and compare
collection coverage against OpenAPI.

This is a local academic API without user authentication; it is not meant for
public production deployment.

## Verification

- 3 automated integration tests passed using temporary SQLite databases.
- All 19 API operations across 10 URL patterns are covered by the collection.
- The 27-request collection was replayed twice in Python integration tests, then
  once against a live Uvicorn HTTP server with a Node.js harness executing its
  38 Postman-style assertions; all passed.
- Postman/Newman itself and Docker runtime were not available in the test
  environment. The collection uses standard Postman 2.1 format and Docker
  configuration is provided for a local run.
