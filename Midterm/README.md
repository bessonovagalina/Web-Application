# AstraLite API — Web Development Midterm

## Project Description

AstraLite API is a RESTful backend application developed using Flask and PostgreSQL. It allows users to create, view, update, and delete mood records associated with zodiac signs.

The project demonstrates CRUD operations, database integration, REST API development, and Docker containerization.

## Technologies

- Python 3.11
- Flask
- PostgreSQL 16
- psycopg2
- Docker and Docker Compose
- Postman

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Check API status |
| GET | `/moods` | Get all mood records |
| GET | `/moods/{id}` | Get a mood by ID |
| POST | `/moods` | Create a new mood |
| PUT | `/moods/{id}` | Update an existing mood |
| DELETE | `/moods/{id}` | Delete a mood |

### Example Request

POST `/moods`

```json
{
  "mood": "Happy",
  "zodiac": "Scorpio"
}
```

## Database

The application uses PostgreSQL with a `moods` table containing:

- `id` — primary key, automatically generated
- `mood` — mood name
- `zodiac` — zodiac sign

The database initialization SQL script is provided in `init.sql`.

## Running with Docker

1. Make sure Docker Desktop is running.
2. Copy `.env.example` to `.env` and configure the database credentials.
3. Run:

```bash
docker compose up --build -d
```

4. Access the API at:

`http://localhost:5001`

5. Test the endpoints using Postman.

PostgreSQL is available on host port `5433`, while the backend connects to PostgreSQL internally using `db:5432`.

## Postman Collection

The repository includes `Astralite API.postman_collection.json` with five CRUD requests.

Import the collection into Postman to test the API.

## Project Structure

```text
Midterm/
├── app.py
├── compose.yaml
├── Dockerfile
├── init.sql
├── requirements.txt
├── .env.example
├── .gitignore
├── Astralite API.postman_collection.json
└── README.md
```

## Author

Galina Bessonova

Web Development Midterm Project
