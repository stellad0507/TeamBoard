# TeamBoard

Backend for a B2B knowledge-base API, built with Django, Django REST Framework, SimpleJWT and PostgreSQL.

## Endpoints

| Method | Path | Access |
|---|---|---|
| POST | `/api/auth/register/` | Public |
| POST | `/api/auth/login/` | Public |
| POST | `/api/kb/query/` | Bearer token |
| GET | `/api/admin/usage-summary/` | Bearer token, `admin` role |

Protected requests send `Authorization: Bearer <access token>`. Tokens last 60 minutes (`JWT_ACCESS_MINUTES`).

## Requirements

Python 3.10 or newer, and Docker.

## Set up

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

```bash
cp .env.example .env
```

Edit `.env` and replace every `change-me` value.

## Set up the database

```bash
docker compose up -d
```

This starts PostgreSQL on `localhost:5432` and pgAdmin on <http://localhost:5050>. Sign in to pgAdmin with `PGADMIN_DEFAULT_EMAIL` and `PGADMIN_DEFAULT_PASSWORD`, then add a server with host `db`, port `5432` and the `POSTGRES_*` credentials.

## Apply migrations

```bash
python manage.py migrate
```

## Seed the knowledge base

```bash
python manage.py seed_kb
```

Adds 13 entries. Running it again adds no duplicates.

## Run the server

```bash
python manage.py runserver
```

## Create the admin

Register a company, then promote it:

```bash
curl -X POST http://127.0.0.1:8000/api/auth/register/ -H "Content-Type: application/json" -d '{"username":"platformadmin","password":"securepass123","company_name":"TeamBoard","email":"admin@example.com"}'
```

In pgAdmin's Query Tool:

```sql
UPDATE api_company SET role = 'admin'
WHERE user_id = (SELECT id FROM auth_user WHERE username = 'platformadmin');
```

The password above is for local testing only.

## Tests

```bash
python manage.py test api
```

## Postman

Import `postman/TeamBoard.postman_collection.json`, create the admin (above), then run the whole collection in order with the Collection Runner.

| # | Scenario | Expected |
|---|---|---|
| 1 | Register | 201 |
| 2 | Register with a taken username | 400 |
| 3 | Login | 200 |
| 4 | Login with a wrong password | 401 |
| 5 | Query with matches | 200 |
| 6 | Query with no matches | 200, count 0 |
| 7 | Query without `search` | 400 |
| 8 | Query with blank `search` | 400 |
| 9 | Query without a token | 401 |
| 10 | Usage summary as a client | 403 |
| 11 | Usage summary as an admin | 200 |

## Notes

- **Signal:** the receiver checks `created`, not `instance._state.adding`. Django sets `_state.adding` to `False` before `post_save` fires, so that check would never create a Company.
- **API key:** it is issued and returned as specified, but requests are authenticated with the JWT. No endpoint accepts the API key as a credential yet.
- **Search:** matches the whole search string as one case-insensitive substring of the question or answer.
- **Before production:** set `DJANGO_DEBUG=False`, and add rate limiting and password validation; neither is in this version.
