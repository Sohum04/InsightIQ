from dataclasses import dataclass
from hashlib import sha256
from threading import Lock
from time import monotonic
from typing import Annotated
from uuid import uuid4

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from .profiling import Profile, profile_frame
from .ingest import MAX_BYTES, parse_file

router = APIRouter(prefix="/api/datasets", tags=["Datasets"])
TTL = 3600
CAPACITY = 128 * 1024**2


class Dataset(BaseModel):
    id: str
    name: str
    rows: int
    columns: int
    headers: list[str]
    preview: list[list[str | None]]


@dataclass
class Entry:
    owner: bytes
    metadata: Dataset
    frame: pd.DataFrame
    size: int
    expires: float


_store: dict[str, Entry] = {}
_lock = Lock()
_parser = Lock()
_profiler = Lock()


def session(auth: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())]) -> bytes:
    """Supply a random per-session bearer key with at least 32 characters."""
    if not 32 <= len(auth.credentials) <= 128:
        raise HTTPException(401, "Invalid workspace key.")
    return sha256(auth.credentials.encode()).digest()


Owner = Annotated[bytes, Depends(session)]


def expire():
    now = monotonic()
    for key in [key for key, entry in _store.items() if entry.expires <= now]:
        del _store[key]


@router.post("", status_code=201)
def upload(file: UploadFile, owner: Owner) -> Dataset:
    """Import one UTF-8 CSV or the first worksheet of an XLSX file."""
    with _parser:
        name = file.filename or ""
        frame = parse_file(name, file.file.read(MAX_BYTES + 1))
        preview = [
            [None if pd.isna(v) else str(v)[:160] for v in row]
            for row in frame.iloc[:5, :12].itertuples(index=False, name=None)
        ]
        info = Dataset(id=uuid4().hex, name=name, rows=len(frame),
                       columns=len(frame.columns), headers=list(frame.columns), preview=preview)
        size = int(frame.memory_usage(index=True, deep=True).sum())
        with _lock:
            expire()
            if (len(_store) >= 64 or sum(e.size for e in _store.values()) + size > CAPACITY
                    or sum(e.owner == owner for e in _store.values()) >= 10):
                raise HTTPException(429, "Workspace storage full. Remove a dataset and retry.")
            _store[info.id] = Entry(owner, info, frame, size, monotonic() + TTL)
        return info


@router.get("")
def datasets(owner: Owner) -> list[Dataset]:
    """Return this session's datasets, newest first."""
    with _lock:
        expire()
        return [e.metadata for e in reversed(_store.values()) if e.owner == owner]


def owned_entry(dataset_id: str, owner: bytes) -> Entry:
    """Caller holds the store lock."""
    expire()
    entry = _store.get(dataset_id)
    if entry is None or entry.owner != owner:
        raise HTTPException(404, "Dataset not found.")
    return entry


@router.get("/{dataset_id}/profile")
def profile(dataset_id: str, owner: Owner) -> Profile:
    """Describe every column in a session-owned dataset, excluding missing values."""
    # Bound concurrent working memory without blocking list/delete during profiling.
    with _profiler:
        with _lock:
            frame = owned_entry(dataset_id, owner).frame
        return profile_frame(frame)


@router.delete("/{dataset_id}", status_code=204)
def delete(dataset_id: str, owner: Owner):
    """Remove a dataset from this workspace."""
    with _lock:
        owned_entry(dataset_id, owner)
        del _store[dataset_id]


class UploadLimit:
    """Cap multipart bodies before parsing, including chunked transfers."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/datasets"):
            return await self.app(scope, receive, send)

        remaining = MAX_BYTES + 64 * 1024

        async def limited_receive():
            nonlocal remaining
            message = await receive()
            remaining -= len(message.get("body", b""))
            if remaining < 0:
                raise HTTPException(413, "Upload exceeds the request size limit.")
            return message

        async def private_send(message):
            if message["type"] == "http.response.start":
                message["headers"].append((b"cache-control", b"no-store"))
            await send(message)

        await self.app(scope, limited_receive, private_send)
