# AstraLite REST API

Base URL after Docker startup: `http://localhost:8080/api/`.

Interactive Swagger: [http://localhost:8080/api/docs/](http://localhost:8080/api/docs/).
OpenAPI: `/api/schema/` or the repository's `openapi.yaml`.

## Authentication

Register with a unique username and strong password, or log in with your own credentials.
Both successful responses contain `token` and `profile`. For protected endpoints send
`Authorization: Token <token>`. Logout revokes that token server-side.
All private records are scoped to the authenticated user; another user's record returns 404.
Use HTTPS in production and do not share API tokens.

## Endpoints

| Method | Path (relative to /api/) | Access | Result |
|---|---|---|---|
| POST | auth/signup/ | Public | 201, create account and return token |
| POST | auth/login/ | Public | 200, authenticate and obtain token |
| POST | auth/logout/ | Authenticated | 204, revoke token |
| GET | profile/ | Authenticated | 200, own profile |
| PUT | profile/ | Authenticated | 200, replace profile fields |
| PATCH | profile/ | Authenticated | 200, update profile fields |
| GET | signs/ | Public | 200, paginated zodiac catalog |
| GET | signs/{id}/ | Public | 200, zodiac detail |
| GET | moods/ | Authenticated | 200, own paginated mood entries |
| POST | moods/ | Authenticated | 201, create mood |
| GET | moods/{id}/ | Authenticated | 200, own mood detail |
| PUT | moods/{id}/ | Authenticated | 200, replace mood |
| PATCH | moods/{id}/ | Authenticated | 200, update mood fields |
| DELETE | moods/{id}/ | Authenticated | 204, delete mood |
| GET | moods/summary/ | Authenticated | 200, own mood counts and average intensity |
| GET | journal/ | Authenticated | 200, own paginated journal |
| POST | journal/ | Authenticated | 201, create journal entry |
| GET | journal/{id}/ | Authenticated | 200, own journal detail |
| PUT | journal/{id}/ | Authenticated | 200, replace journal entry |
| PATCH | journal/{id}/ | Authenticated | 200, update journal fields |
| DELETE | journal/{id}/ | Authenticated | 204, delete journal entry |

## Request bodies

Signup/login: `{"username":"your_username","password":"your_unique_password"}`
(use your own values, not example credentials).

Profile PATCH: `{"display_name":"Sky","zodiac":1,"bio":"Personal reflection"}`.
Zodiac can be null; valid IDs come from GET signs/.

Mood POST/PUT:
```json
{"mood":"calm","intensity":3,"zodiac":1,"date":"2026-12-16","note":"A quiet evening"}
```

Mood values: happy, calm, energetic, anxious, sad, tired. Intensity must be 1–5.
Date uses ISO YYYY-MM-DD. Note is optional (up to 500 characters).

Journal POST/PUT:
```json
{"title":"Evening reflection","body":"Thoughts from today","date":"2026-12-16","mood_entry":null}
```

Title up to 120 characters, body up to 10,000. mood_entry is optional and must reference
the current user's mood entry. Deleting a mood keeps linked journal entries but clears the link.

## Query parameters

All lists support `page` and `page_size` (default 8, maximum 100), `search` and `ordering`.
A leading minus sign reverses an ordering field.

| Resource | Exact filters | Search fields | Ordering |
|---|---|---|---|
| signs | element | name, description | position, name |
| moods | mood, zodiac, date, intensity | note, mood, zodiac name | date, intensity, created_at |
| journal | date, mood_entry | title, body | date, created_at, updated_at, title |

Example: `GET /api/moods/?mood=calm&search=quiet&ordering=-date&page=1&page_size=4`.

List response: `{"count":1,"next":null,"previous":null,"results":[...]}`.
Mood summary: `{"total":1,"average_intensity":3.0,"by_mood":[{"mood":"calm","count":1}]}`.

## Errors

400 validation failure; 401 missing/invalid token; 404 unknown or inaccessible object;
405 unsupported HTTP method; 429 too many authentication requests.
Field validation is returned as JSON, e.g. `{"intensity":["Ensure this value is less than or equal to 5."]}`.
