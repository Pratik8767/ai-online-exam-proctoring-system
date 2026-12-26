"""Creates the application and connects all of its parts."""

import asyncio
import mimetypes
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.config import FRONTEND_DIR, settings
from app.core.database import create_tables
from app.core.handlers import register_error_handlers
from app.core.scheduler import submit_expired_regularly
from app.pages import admin, public, student, teacher
from app.routers import (
    analytics,
    attempts,
    auth,
    certificates,
    exams,
    monitoring,
    questions,
    results,
    reviews,
    subjects,
    users,
)
from app.websocket import monitoring_socket

ROUTER_MODULES = (
    auth,
    users,
    subjects,
    questions,
    exams,
    attempts,
    monitoring,
    reviews,
    results,
    analytics,
    certificates,
)
PAGE_MODULES = (public, admin, teacher, student)

# Windows may map .js to text/plain, and browsers then refuse to run the scripts.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/javascript", ".mjs")
mimetypes.add_type("application/wasm", ".wasm")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Prepare the database, and submit expired exams while the server runs."""
    create_tables()
    task = asyncio.create_task(submit_expired_regularly())
    yield
    task.cancel()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
register_error_handlers(app)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR / "static"), name="static")

for api_module in ROUTER_MODULES:
    app.include_router(api_module.router)
app.include_router(monitoring_socket.router)

for page_module in PAGE_MODULES:
    app.include_router(page_module.router, include_in_schema=False)
