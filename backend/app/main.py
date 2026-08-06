from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from .api.admin import router as admin_router
from .api.auth import router as auth_router
from .api.student import router as student_router
from .core.config import settings
from .db import engine
from .models import Base

app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5174", "http://localhost:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(student_router)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    ensure_lightweight_columns()
    ensure_lightweight_indexes()


def ensure_lightweight_columns() -> None:
    inspector = inspect(engine)
    if "student" not in inspector.get_table_names():
        return
    student_columns = {column["name"] for column in inspector.get_columns("student")}
    if "squad" not in student_columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE student ADD COLUMN squad VARCHAR(40) DEFAULT ''"))
    for table_name in ("topic_reservation", "thesis_selection"):
        if table_name not in inspector.get_table_names():
            continue
        columns = {column["name"] for column in inspector.get_columns(table_name)}
        if "custom_title" not in columns:
            with engine.begin() as connection:
                connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN custom_title VARCHAR(300) DEFAULT ''"))


def ensure_lightweight_indexes() -> None:
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())
    index_specs = {
        "thesis_topic": [
            ("ix_topic_activity_status_id", "activity_id, status, id"),
            ("ix_topic_activity_status_major", "activity_id, status, major_code, major_name"),
        ],
        "student": [
            ("ix_student_activity_major_active", "activity_id, major_code, active"),
        ],
        "topic_reservation": [
            ("ix_reservation_activity_status_expires", "activity_id, status, expires_at"),
            ("ix_reservation_activity_student_status", "activity_id, student_id, status"),
            ("ix_reservation_activity_topic_status", "activity_id, topic_id, status"),
        ],
        "thesis_selection": [
            ("ix_selection_activity_student_status", "activity_id, student_id, status"),
            ("ix_selection_activity_topic_status", "activity_id, topic_id, status"),
        ],
        "operation_log": [
            ("ix_operation_log_module_object_created", "module, object_no, created_at"),
        ],
    }
    with engine.begin() as connection:
        for table_name, indexes in index_specs.items():
            if table_name not in table_names:
                continue
            existing_indexes = {index["name"] for index in inspector.get_indexes(table_name)}
            for index_name, columns in indexes:
                if index_name not in existing_indexes:
                    connection.execute(text(f"CREATE INDEX {index_name} ON {table_name} ({columns})"))


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
