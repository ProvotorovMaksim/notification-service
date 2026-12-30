"""Public notification submission is retired. Use the private consumer."""
from fastapi import FastAPI

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/health/live")
def live():
    return {"status": "live"}
