- ASGI
- WSGI
- starlet

- async def runs on the main event loop.

- def runs on the thread pool. FastApi automatically handles it.

- if you use async def and called sync code inside it, you block the entire event loop = which is terrible performace.