from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ReservationRequest(BaseModel):
    topic_id: int = Field(gt=0)


class ConfirmRequest(BaseModel):
    reservation_id: int = Field(gt=0)
    custom_title: str = Field(default="", max_length=300)


class CancelSelectionRequest(BaseModel):
    reason: str = Field(default="学生自行取消", max_length=500)


class StudentTopic(BaseModel):
    id: int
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


class TopicReservationOut(BaseModel):
    id: int
    topic_id: int
    status: str
    expires_at: datetime
    custom_title: str = ""


class ConfirmResult(BaseModel):
    selection_id: int
    topic_id: int
    status: str


class StudentMineTopic(BaseModel):
    id: int
    topic_no: str
    title: str
    teacher_name: str
    teacher_department: str
    major_name: str
    topic_type: str
    intro: str
    requirements: str
    custom_title: str = ""


class StudentSelectionOut(BaseModel):
    id: int
    topic_id: int
    status: str
    confirmed_at: datetime
    custom_title: str = ""
    topic: StudentMineTopic


class StudentActivityOut(BaseModel):
    id: int
    code: str
    name: str
    grade: str
    status: str
    open_at: datetime
    close_at: datetime
    lock_minutes: int
    description: str
    phase: str


class StudentProfileOut(BaseModel):
    id: int
    student_no: str
    name: str
    major_code: str
    major_name: str
    grade: str


class StudentMineOut(BaseModel):
    activity: StudentActivityOut | None = None
    student: StudentProfileOut | None = None
    selection: StudentSelectionOut | None = None
    reservation: TopicReservationOut | None = None
