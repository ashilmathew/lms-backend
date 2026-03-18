from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.core.database import engine, Base

# ── Import ALL models first so SQLAlchemy knows about every class ─────────────
from app.models.user import User, UserRole, FacultyStatus       # noqa: F401
from app.models.course import Course, Module, Lab, Enrollment   # noqa: F401

# ── Then import routers (they reference the models above) ─────────────────────
from app.routers import auth, admin, courses

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="LMS API",
    description="Learning Management System — Faculty, Student, Admin",
    version="1.0.0",
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Static file serving ───────────────────────────────────────────────────────
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=UPLOAD_DIR), name="static")

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(courses.router)


@app.get("/health")
def health():
    return {"status": "ok"}