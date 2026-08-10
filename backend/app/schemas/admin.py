from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ActivityPayload(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=200)
    grade: str = Field(default="", max_length=20)
    status: str = Field(default="draft", max_length=20)
    open_at: datetime
    close_at: datetime
    lock_minutes: int = Field(default=5, ge=1, le=120)
    description: str = ""


class AdminActionPayload(BaseModel):
    reason: str = Field(default="", max_length=500)


class ActivityOut(BaseModel):
    id: int
    code: str
    name: str
    grade: str
    status: str
    open_at: datetime
    close_at: datetime
    lock_minutes: int
    description: str


class TopicPayload(BaseModel):
    activity_id: int = Field(gt=0)
    topic_no: str | None = Field(default=None, max_length=32)
    title: str = Field(min_length=1, max_length=300)
    teacher_name: str = Field(default="", max_length=80)
    teacher_department: str = Field(default="", max_length=120)
    topic_type: str = Field(default="normal", max_length=40)
    major_code: str = Field(default="ALL", max_length=32)
    major_name: str = Field(default="All majors", max_length=100)
    capacity: int = Field(default=1, ge=1, le=99)
    intro: str = ""
    requirements: str = ""
    status: str = Field(default="published", max_length=20)


class TopicOut(BaseModel):
    id: int
    activity_id: int
    topic_no: str
    title: str
    teacher_name: str
    teacher_department: str
    topic_type: str
    major_code: str
    major_name: str
    capacity: int
    selected_count: int
    locked_count: int
    remaining: int
    intro: str
    requirements: str
    status: str


class ActivityProgress(BaseModel):
    activity_id: int
    topic_count: int
    capacity_total: int
    selected_total: int
    locked_total: int
    remaining_total: int


class ReservationAdminOut(BaseModel):
    id: int
    student_no: str
    student_name: str
    topic_no: str
    topic_title: str
    teacher_name: str
    expires_at: datetime
    remaining_seconds: int


class StudentProgressOut(BaseModel):
    student_id: int
    student_no: str
    student_name: str
    major_name: str
    grade: str
    squad: str
    status: str
    selection_id: int | None = None
    topic_no: str | None = None
    topic_title: str | None = None
    teacher_name: str | None = None
    reservation_id: int | None = None
    reservation_remaining_seconds: int | None = None
    confirmed_at: datetime | None = None


class SelectionResultOut(BaseModel):
    id: int
    student_no: str
    student_name: str
    squad: str = ""
    major_name: str
    topic_no: str
    topic_title: str
    custom_title: str = ""
    teacher_name: str
    confirmed_at: datetime


class OperationLogOut(BaseModel):
    id: int
    operator: str
    action: str
    object_no: str
    before_value: str
    after_value: str
    reason: str
    created_at: datetime
