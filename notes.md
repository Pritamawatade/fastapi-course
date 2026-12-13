# FastAPI course notes

## WSGI

**WSGI** (Web Server Gateway Interface) is the older Python standard for connecting a web server to a Python web app. PEP 3333 defines it.

A WSGI app is a normal function:

```python
def application(environ, start_response):
    start_response("200 OK", [("Content-Type", "text/plain")])
    return [b"Hello"]
```

- `environ` is a dict of the request (method, path, headers, body).
- `start_response` sends the status and headers.
- The return value is the body.

The whole request is handled **synchronously**. The worker that picked up the request stays busy until the function returns. While it waits on a database or an HTTP call, that worker cannot serve another request.

Typical stack: **Gunicorn** or **uWSGI** in front of **Flask** or **Django**.

WSGI does not speak WebSockets, and it has no built-in idea of `async` / `await`.

## ASGI

**ASGI** (Asynchronous Server Gateway Interface) is the newer standard. FastAPI is an ASGI app. The server you usually run it with is **Uvicorn**.

An ASGI app is an async callable with three arguments:

```python
async def application(scope, receive, send):
    ...
```

- `scope` describes the connection: HTTP or WebSocket, path, headers, and so on.
- `receive` is an async function that pulls the next event (request body, disconnect, WebSocket message).
- `send` is an async function that pushes the next event (status, body chunk, WebSocket frame).

Because the app can `await`, one process can keep thousands of connections open. While one request waits on the database, the server moves on to other requests. ASGI also covers:

- HTTP
- WebSockets
- **lifespan** events (startup and shutdown)

FastAPI builds the ASGI app for you. `app = FastAPI()` is that app. Uvicorn calls it.

```text
Browser  →  Uvicorn (ASGI server)  →  FastAPI app  →  your path function
```

## Starlette

**Starlette** is the ASGI toolkit FastAPI is built on. (The spelling is Starlette, not “starlet”.)

FastAPI does not reimplement HTTP from scratch. It uses Starlette for the web layer and adds its own layer on top.

| Starlette gives you | FastAPI adds |
| --- | --- |
| Routing | Automatic request validation with Pydantic |
| `Request` and `Response` | Automatic JSON response models |
| Middleware | Dependency injection (`Depends`) |
| WebSockets | OpenAPI schema, Swagger (`/docs`), ReDoc |
| Background tasks | `async def` and `def` path functions handled correctly |
| Static files, sessions | Extra response classes and security helpers |

When you write `@app.get("/")`, FastAPI registers a Starlette route. `Request` in your `debug_request` endpoint is Starlette’s request object.

You rarely import Starlette directly in a small app. You still depend on it: every FastAPI app is a Starlette app.

## How FastAPI runs your functions

Uvicorn runs **one event loop** per worker process. That loop is a single thread that jumps between tasks whenever one of them hits `await`.

FastAPI looks at how you declared the path function and chooses where to run it.

### `async def` runs on the event loop

```python
@app.get("/debug-request")
async def debug_request(request: Request):
    return {"method": request.method}
```

FastAPI calls this **directly on the event loop**, the same way it calls its own async code. That is the right place for code that uses `await`:

- `await` on an async database driver
- `httpx.AsyncClient`
- `await asyncio.sleep(...)`
- reading the body with `await request.body()`

While this function is waiting at `await`, the loop is free to run other requests. That is the concurrency ASGI is for.

`await` is only legal inside `async def`.

### `def` runs in a thread pool

```python
@app.get("/")
def read_root():
    return {"Hello": "World"}
```

A normal `def` cannot be awaited, and it might call blocking libraries (`requests`, `time.sleep`, a sync SQLAlchemy session, a normal `open()` on a slow disk). If FastAPI ran that on the event loop, it would freeze every other request.

FastAPI sees `def` and runs it in a **thread pool** (Starlette’s `run_in_threadpool`, backed by AnyIO). The event loop stays free. The blocking work occupies one worker thread until it finishes.

You do not start that thread yourself. Declaring the endpoint with `def` is enough.

The pool is not unlimited. AnyIO’s default limit is about **40** threads. A `def` endpoint that blocks for a long time uses one of those threads for the whole call. Forty slow sync endpoints at once means further sync calls wait for a free thread. The event loop itself still runs.

### Mixing both in one app

Your `main.py` already does this. `/`, `/items/{item_id}`, and `/orders` are `def`. `/debug-request` is `async def`. That is normal. Pick the style that matches the work inside the function.

Use `async def` when the body uses `await` and async libraries. Use `def` when the body calls blocking sync libraries. FastAPI will put that call on the thread pool.

## Blocking the event loop

This is the case to avoid:

```python
import time
import requests

@app.get("/slow")
async def slow():
    time.sleep(5)                 # blocks the loop
    requests.get("https://example.com")  # blocks the loop
    return {"ok": True}
```

`async def` means “run me on the event loop.” `time.sleep` and `requests.get` never `await`. They hold the loop thread until they return. For those 5 seconds **no other request in that worker moves**: other `async def` endpoints, WebSockets, and even the scheduling of new `def` endpoints all wait.

That is the performance problem in the original note. One blocking call inside `async def` stalls the whole worker, not just that one request.

Fix it in one of these ways:

1. **Stay sync and let FastAPI use the thread pool.**

```python
@app.get("/slow")
def slow():
    time.sleep(5)
    requests.get("https://example.com")
    return {"ok": True}
```

2. **Stay async and use async libraries.**

```python
import asyncio
import httpx

@app.get("/slow")
async def slow():
    await asyncio.sleep(5)
    async with httpx.AsyncClient() as client:
        await client.get("https://example.com")
    return {"ok": True}
```

3. **You are already inside `async def` and must call one blocking function.** Hand that one call to a thread so the loop can continue:

```python
import asyncio

@app.get("/slow")
async def slow():
    await asyncio.to_thread(some_blocking_function)
    return {"ok": True}
```

## Short rules

- **WSGI** is the sync server interface. One request occupies the worker until the function returns.
- **ASGI** is the async server interface. Uvicorn speaks ASGI. FastAPI is an ASGI app.
- **Starlette** is the ASGI framework underneath FastAPI. FastAPI adds validation, dependencies, and the docs.
- **`async def`** runs on the main event loop. Use it with `await`.
- **`def`** runs in a thread pool. FastAPI does that for you. Use it for blocking sync code.
- **`async def` plus blocking sync code** freezes that worker’s event loop. Use a sync endpoint, an async library, or `asyncio.to_thread`.
