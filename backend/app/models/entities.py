from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class SelectionActivity(Base):
    __tablename__ = "selection_activity"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    grade: Mapped[str] = mapped_column(String(20), default="")
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    open_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    close_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    lock_minutes: Mapped[int] = mapped_column(Integer, default=5)
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    topics: Mapped[list["ThesisTopic"]] = relationship(back_populates="activity")


class ThesisTopic(Base):
    __tablename__ = "thesis_topic"
    __table_args__ = (
        Index("ix_topic_activity_status_id", "activity_id", "status", "id"),
        Index("ix_topic_activity_status_major", "activity_id", "status", "major_code", "major_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("selection_activity.id"), index=True)
    topic_no: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(300))
    teacher_name: Mapped[str] = mapped_column(String(80), default="")
    teacher_department: Mapped[str] = mapped_column(String(120), default="")
    topic_type: Mapped[str] = mapped_column(String(40), default="normal")
    major_code: Mapped[str] = mapped_column(String(32), default="ALL", index=True)
    major_name: Mapped[str] = mapped_column(String(100), default="All majors")
    capacity: Mapped[int] = mapped_column(Integer, default=1)
    selected_count: Mapped[int] = mapped_column(Integer, default=0)
    locked_count: Mapped[int] = mapped_column(Integer, default=0)
    intro: Mapped[str] = mapped_column(Text, default="")
    requirements: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="published", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

    activity: Mapped[SelectionActivity] = relationship(back_populates="topics")


class Student(Base):
    __tablename__ = "student"
    __table_args__ = (
        Index("ix_student_activity_major_active", "activity_id", "major_code", "active"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_no: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    major_code: Mapped[str] = mapped_column(String(32), index=True)
    major_name: Mapped[str] = mapped_column(String(100))
    grade: Mapped[str] = mapped_column(String(20), default="")
    squad: Mapped[str] = mapped_column(String(40), default="")
    activity_id: Mapped[int] = mapped_column(ForeignKey("selection_activity.id"), index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class UserAccount(Base):
    __tablename__ = "user_account"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(240))
    role: Mapped[str] = mapped_column(String(20), index=True)
    display_name: Mapped[str] = mapped_column(String(100), default="")
    student_id: Mapped[int | None] = mapped_column(ForeignKey("student.id"), nullable=True, index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class TopicReservation(Base):
    __tablename__ = "topic_reservation"
    __table_args__ = (
        Index("ix_reservation_activity_status_expires", "activity_id", "status", "expires_at"),
        Index("ix_reservation_activity_student_status", "activity_id", "student_id", "status"),
        Index("ix_reservation_activity_topic_status", "activity_id", "topic_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("selection_activity.id"), index=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("thesis_topic.id"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("student.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="locked", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    custom_title: Mapped[str] = mapped_column(String(300), default="")


class ThesisSelection(Base):
    __tablename__ = "thesis_selection"
    __table_args__ = (
        Index("ix_selection_activity_student_status", "activity_id", "student_id", "status"),
        Index("ix_selection_activity_topic_status", "activity_id", "topic_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("selection_activity.id"), index=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("thesis_topic.id"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("student.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="confirmed", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    confirmed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="student")
    reason: Mapped[str] = mapped_column(Text, default="")
    custom_title: Mapped[str] = mapped_column(String(300), default="")


class OperationLog(Base):
    __tablename__ = "operation_log"
    __table_args__ = (
        Index("ix_operation_log_module_object_created", "module", "object_no", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    operator: Mapped[str] = mapped_column(String(100))
    module: Mapped[str] = mapped_column(String(50))
    action: Mapped[str] = mapped_column(String(50))
    object_no: Mapped[str] = mapped_column(String(50), default="")
    before_value: Mapped[str] = mapped_column(Text, default="")
    after_value: Mapped[str] = mapped_column(Text, default="")
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
