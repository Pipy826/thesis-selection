from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.security import require_student
from ..db import get_session
from ..models import SelectionActivity, Student, ThesisSelection, ThesisTopic, TopicReservation, UserAccount
from ..schemas.student import (
    ConfirmRequest,
    ConfirmResult,
    CancelSelectionRequest,
    ReservationRequest,
    StudentActivityOut,
    StudentMineOut,
    StudentMineTopic,
    StudentProfileOut,
    StudentSelectionOut,
    StudentTopic,
    TopicReservationOut,
)
from ..services.selection import _activity_as_utc, _as_utc, confirm_reservation, create_reservation, expire_reservations, list_student_topics, release_student_reservation
from ..services.selection import cancel_student_selection

router = APIRouter(prefix="/api/student", tags=["student"])


def get_current_student(
    session: Session = Depends(get_session),
    user: UserAccount = Depends(require_student),
) -> Student:
    student = session.get(Student, user.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="未找到学生数据")
    return student


def activity_phase(activity: SelectionActivity | None, now: datetime | None = None) -> str:
    if not activity:
        return "not_started"
    now = now or datetime.now(timezone.utc)
    open_at = _activity_as_utc(activity.open_at)
    close_at = _activity_as_utc(activity.close_at)
    if activity.status in {"draft", "paused"} or now < open_at:
        return "not_started"
    if activity.status == "ended" or now >= close_at:
        return "ended"
    return "ongoing"


def serialize_topic(topic: ThesisTopic) -> StudentTopic:
    return StudentTopic(
        id=topic.id,
        topic_no=topic.topic_no,
        title=topic.title,
        teacher_name=topic.teacher_name,
        teacher_department=topic.teacher_department,
        topic_type=topic.topic_type,
        major_code=topic.major_code,
        major_name=topic.major_name,
        capacity=topic.capacity,
        selected_count=topic.selected_count,
        locked_count=topic.locked_count,
        remaining=max(0, topic.capacity - topic.selected_count - topic.locked_count),
        intro=topic.intro,
        requirements=topic.requirements,
        status=topic.status,
    )


def serialize_reservation(reservation: TopicReservation) -> TopicReservationOut:
    return TopicReservationOut(
        id=reservation.id,
        topic_id=reservation.topic_id,
        status=reservation.status,
        expires_at=_as_utc(reservation.expires_at),
        custom_title=reservation.custom_title,
    )


@router.get("/topics", response_model=list[StudentTopic])
def topics(session: Session = Depends(get_session), student: Student = Depends(get_current_student)) -> list[StudentTopic]:
    topic_rows = list_student_topics(session, student)
    session.commit()
    return [serialize_topic(topic) for topic in topic_rows]


@router.get("/mine", response_model=StudentMineOut)
def mine(session: Session = Depends(get_session), student: Student = Depends(get_current_student)) -> StudentMineOut:
    expire_reservations(session, activity_id=student.activity_id)
    activity = session.get(SelectionActivity, student.activity_id)
    selection = (
        session.query(ThesisSelection)
        .filter(
            ThesisSelection.student_id == student.id,
            ThesisSelection.activity_id == student.activity_id,
            ThesisSelection.status == "confirmed",
        )
        .order_by(ThesisSelection.id.desc())
        .first()
    )
    reservation = (
        session.query(TopicReservation)
        .filter(
            TopicReservation.student_id == student.id,
            TopicReservation.activity_id == student.activity_id,
            TopicReservation.status == "locked",
        )
        .order_by(TopicReservation.id.desc())
        .first()
    )
    session.commit()

    selection_out = None
    if selection:
        topic = session.get(ThesisTopic, selection.topic_id)
        if topic:
            selection_out = StudentSelectionOut(
                id=selection.id,
                topic_id=selection.topic_id,
                status=selection.status,
                confirmed_at=selection.confirmed_at,
                topic=StudentMineTopic(
                    id=topic.id,
                    topic_no=topic.topic_no,
                    title=topic.title,
                    teacher_name=topic.teacher_name,
                    teacher_department=topic.teacher_department,
                    major_name=topic.major_name,
                    topic_type=topic.topic_type,
                    intro=topic.intro,
                    requirements=topic.requirements,
                    custom_title=selection.custom_title,
                ),
            )
            selection_out.custom_title = selection.custom_title

    reservation_out = None
    if reservation:
        reservation_out = serialize_reservation(reservation)
    activity_out = None
    if activity:
        activity_out = StudentActivityOut(
            id=activity.id,
            code=activity.code,
            name=activity.name,
            grade=activity.grade,
            status=activity.status,
            open_at=activity.open_at,
            close_at=activity.close_at,
            lock_minutes=activity.lock_minutes,
            description=activity.description,
            phase=activity_phase(activity),
        )
    student_out = StudentProfileOut(
        id=student.id,
        student_no=student.student_no,
        name=student.name,
        major_code=student.major_code,
        major_name=student.major_name,
        grade=student.grade,
    )
    return StudentMineOut(activity=activity_out, student=student_out, selection=selection_out, reservation=reservation_out)


@router.post("/reservations", response_model=TopicReservationOut)
def reserve(
    payload: ReservationRequest,
    session: Session = Depends(get_session),
    student: Student = Depends(get_current_student),
) -> TopicReservationOut:
    reservation = create_reservation(session, student, payload.topic_id)
    session.commit()
    return serialize_reservation(reservation)


@router.post("/reservations/{reservation_id}/release")
def release_reservation_action(
    reservation_id: int,
    session: Session = Depends(get_session),
    student: Student = Depends(get_current_student),
) -> dict[str, bool]:
    release_student_reservation(session, student, reservation_id)
    session.commit()
    return {"ok": True}


@router.post("/confirm", response_model=ConfirmResult)
def confirm(
    payload: ConfirmRequest,
    session: Session = Depends(get_session),
    student: Student = Depends(get_current_student),
) -> ConfirmResult:
    selection = confirm_reservation(session, student, payload.reservation_id, payload.custom_title)
    session.commit()
    return ConfirmResult(selection_id=selection.id, topic_id=selection.topic_id, status=selection.status)


@router.post("/selections/{selection_id}/cancel")
def cancel_selection_action(
    selection_id: int,
    payload: CancelSelectionRequest,
    session: Session = Depends(get_session),
    student: Student = Depends(get_current_student),
) -> dict[str, bool]:
    cancel_student_selection(session, student, selection_id, payload.reason)
    session.commit()
    return {"ok": True}
