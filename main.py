from fastapi import FastAPI
from fastapi import Request
app = FastAPI(
    title="FastAPI course",
    description="This is a course about FastAPI",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/items/{item_id}")
def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}

@app.get("/orders")
def get_orders():
    """Get orders"""
    return {
        "order": [
            {"status": "delived"},
            {"status": "delived"},
            {"status": "delived"},
            {"status": "delived"},
            {"status": "delived"},
        ]
    }
    
@app.get("/debug-request")
async def debug_request(request: Request):
    return {
        "method": request.method,
        "path_params": request.path_params,
        "headers": dict(request.headers),
        "query_params": dict(request.query_params),
        "url": str(request.url)
    }