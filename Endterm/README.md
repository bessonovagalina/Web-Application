# AstraLite — Web Development Endterm

AstraLite extends the Midterm mood API into a full-stack personal reflection application.
Guests can explore the zodiac catalog and reflection prompts. Registered users have a
private mood tracker, linked journal, profile and personalized mood overview.
The zodiac content is for reflection, not scientific prediction or health advice.

## Stack

React + Vite + React Router, Django REST Framework and Django ORM, PostgreSQL 16,
DRF token authentication, Docker Compose, Nginx, drf-spectacular OpenAPI and Postman.

## Run (Windows / Docker Desktop)

1. Clone the repository and enter the Endterm folder.
2. In PowerShell:
   ```powershell
   Copy-Item .env.example .env
   notepad .env
   ```
3. Fill in your own strong `DJANGO_SECRET_KEY` and `POSTGRES_PASSWORD` in .env.
   Generate random values, e.g. with Python: `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
   Do not commit .env.
4. Start Docker Desktop, then:
   ```powershell
   docker compose up --build -d
   docker compose logs -f backend
   ```
5. Open http://localhost:8080 and register a new account.
   Swagger: http://localhost:8080/api/docs/
   OpenAPI: http://localhost:8080/api/schema/

The backend automatically applies migrations and seeds the public zodiac catalog.
PostgreSQL data persists in a named volume. The backend and database do not expose
host ports; Nginx proxies /api/ and serves the React SPA (including refreshed routes).
Stop services with `docker compose down` (keeps data).

## Local development without Docker

Backend (SQLite fallback for development only): enter backend, create a virtual environment,
install `requirements.txt`, set DJANGO_SECRET_KEY as an environment variable,
then run `python manage.py migrate`, `python manage.py seed_signs`, and
`python manage.py runserver`.
Frontend: enter frontend, run `npm ci` and `npm run dev`; open http://localhost:5173.

## Data model

- User 1–1 Profile: display name, zodiac and bio.
- ZodiacSign 1–many Profile and MoodEntry.
- User 1–many MoodEntry and JournalEntry.
- MoodEntry 1–many JournalEntry (optional journal link, cleared on mood deletion).

Foreign keys enforce relationships; the database constrains mood intensity to 1–5.
The API validates data and scopes all personal records to the authenticated owner.

## API and tests

21 method/path operations are documented in [API.md](API.md) and [openapi.yaml](openapi.yaml).
Import [AstraLite.postman_collection.json](AstraLite.postman_collection.json) into Postman.
Run the full collection in order. It generates unique test signup credentials automatically,
stores the returned token, creates/updates/deletes data, logs out, and checks protected access.
No credentials are hardcoded. Test accounts remain in the database after the run.

Backend tests: inside backend, set DJANGO_SECRET_KEY and run `python manage.py test`.
Docker equivalent: `docker compose exec backend python manage.py test`.
Frontend build: inside frontend, `npm ci && npm run build`.

## Project organization

- backend/ — models, migrations, serializers, viewsets, API routing, tests
- frontend/ — React UI, routes, standalone API service, Nginx configuration
- compose.yaml — database, backend and frontend services
- API.md, openapi.yaml, AstraLite.postman_collection.json — API documentation and test collection

## Endterm checklist

- [x] SPA frontend, REST API and relational database
- [x] Four domain models plus built-in User with meaningful ORM relations
- [x] 21 meaningful API method/path operations
- [x] Validation, HTTP statuses and error handling
- [x] Signup/login/logout, token authentication and owner permissions
- [x] Different guest and authenticated features
- [x] Search, filtering, sorting and pagination through URL query parameters
- [x] Frontend view/create/edit/delete for moods and journal
- [x] API service separated from UI
- [x] URL-preserving SPA reload behavior configured
- [x] Docker configuration (validate containers in Docker Desktop)
- [x] OpenAPI, Swagger and Postman Collection
- [x] No committed secrets or predefined demo accounts

Development note: local browser/HTTP traffic is for the academic demonstration. For
public deployment, configure HTTPS, secure token handling, production host settings,
backups, monitoring, and an appropriate secret store.

## Verification

- Django system check, migrations and OpenAPI validation passed.
- 5 automated backend test cases passed (SQLite development database).
- Newman: all 25 collection requests and 28 assertions passed through the local Vite API proxy.
- React production build passed.
- Chromium smoke test passed: guest catalog, URL filter reload, signup, login/logout,
  protected routes, mood create/edit, journal create/delete/reload, profile update and
  responsive layout at 390 px.
- Docker/PostgreSQL runtime: configuration is included, but an actual container run
  still needs to be checked on a machine with Docker Desktop.
