from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from .datasets import UploadLimit, router

app = FastAPI(title="InsightIQ", version="0.1.0")
app.add_middleware(UploadLimit)
app.include_router(router)


class Health(BaseModel):
    status: Literal["ok"]
    service: Literal["insightiq"]


@app.get("/api/health", tags=["Operations"])
def health() -> Health:
    """Check API liveness independently of dataset and model availability."""
    return Health(status="ok", service="insightiq")
