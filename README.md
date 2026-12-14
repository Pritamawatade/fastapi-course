# FastAPI course

Practice project for learning FastAPI: path operations, request data, Pydantic response models, and how sync and async endpoints run.

Longer notes on WSGI, ASGI, Starlette, and the event loop are in [notes.md](notes.md).

## Setup

Requires Python 3.14+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

## Run an app

Each file is its own FastAPI app. Start one at a time:

```bash
uv run fastapi dev main.py
uv run fastapi dev chai.py
```

The server listens on http://127.0.0.1:8000. Interactive docs are at http://127.0.0.1:8000/docs.

| App | File | What it covers |
| --- | --- | --- |
| Course foundation | `main.py` | Path and query parameters, a sync endpoint, and an `async` request inspector |
| Chai menu | `chai.py` | In-memory menu, category filter, lookup by id, and a Pydantic response model |

## Endpoints

**main.py**

- `GET /` — hello response
- `GET /items/{item_id}?q=` — path and optional query parameter
- `GET /orders` — static order list
- `GET /debug-request` — method, path, headers, query, and URL from the incoming request

**chai.py**

- `GET /` — health message
- `GET /menu?category=` — full menu, or items in one category
- `GET /menu/{item_id}` — one menu item
