"""Creates the application and connects all of its parts."""

import mimetypes
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.config import FRONTEND_DIR, settings
from app.core.database import create_tables
from app.core.handlers import register_error_handlers
from app.pages import admin, public, student, teacher
from app.routers import auth, exams, questions, subjects, users

# Windows may map .js to text/plain, and browsers then refuse to run the scripts.
mimetypes.add_type("text/javascript", ".js")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Prepare the database before the first request."""
    create_tables()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
register_error_handlers(app)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR / "static"), name="static")

for api_module in (auth, users, subjects, questions, exams):
    app.include_router(api_module.router)

for page_module in (public, admin, teacher, student):
    app.include_router(page_module.router, include_in_schema=False)
