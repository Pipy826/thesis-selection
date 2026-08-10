from __future__ import annotations

import re

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.security import require_admin
from ..db import get_session
from ..models import OperationLog, SelectionActivity, Student, ThesisSelection, ThesisTopic, TopicReservation, UserAccount
from ..schemas.admin import (
    AdminActionPayload,
    ActivityOut,
    ActivityPayload,
    ActivityProgress,
    OperationLogOut,
    ReservationAdminOut,
    SelectionResultOut,
    StudentProgressOut,
    TopicOut,
    TopicPayload,
)
from ..services.selection import (
    cancel_selection,
    change_activity_status,
    expire_reservations,
    release_reservation,
    validate_activity_payload,
)
from ..services.topic_import import import_topics_from_workbook

router = APIRouter(prefix="/api/admin", tags=["admin"])


def serialize_activity(activity: SelectionActivity) -> ActivityOut:
    return ActivityOut(
        id=activity.id,
        code=activity.code,
        name=activity.name,
        grade=activity.grade,
        status=activity.status,
        open_at=activity.open_at,
        close_at=activity.close_at,
        lock_minutes=activity.lock_minutes,
        description=activity.description,
    )


def serialize_topic(topic: ThesisTopic) -> TopicOut:
    return TopicOut(
        id=topic.id,
        activity_id=topic.activity_id,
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


def get_activity_or_404(session: Session, activity_id: int) -> SelectionActivity:
    activity = session.get(SelectionActivity, activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail="选题活动不存在")
    return activity


def get_topic_or_404(session: Session, topic_id: int) -> ThesisTopic:
    topic = session.get(ThesisTopic, topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="题目不存在")
    return topic


def generate_topic_no(session: Session, activity_id: int) -> str:
    topic_nos = session.execute(
        select(ThesisTopic.topic_no).where(ThesisTopic.activity_id == activity_id)
    ).scalars().all()
    max_number = 0
    for topic_no in topic_nos:
        match = re.search(r"(\d+)$", str(topic_no or ""))
        if match:
            max_number = max(max_number, int(match.group(1)))
    while True:
        max_number += 1
        candidate = f"T{max_number:03d}"
        exists = session.execute(select(ThesisTopic.id).where(ThesisTopic.topic_no == candidate)).first()
        if not exists:
            return candidate


@router.get("/activities", response_model=list[ActivityOut])
def list_activities(
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> list[ActivityOut]:
    rows = session.execute(select(SelectionActivity).order_by(SelectionActivity.id.desc())).scalars().all()
    return [serialize_activity(row) for row in rows]


@router.post("/activities", response_model=ActivityOut)
def create_activity(
    payload: ActivityPayload,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> ActivityOut:
    existing = session.execute(select(SelectionActivity).where(SelectionActivity.code == payload.code)).scalars().first()
    if existing:
        raise HTTPException(status_code=400, detail="活动编码已存在")
    activity_data = payload.model_dump()
    activity_data["status"] = "draft"
    activity = SelectionActivity(**activity_data)
    validate_activity_payload(activity)
    session.add(activity)
    session.commit()
    session.refresh(activity)
    return serialize_activity(activity)


@router.put("/activities/{activity_id}", response_model=ActivityOut)
def update_activity(
    activity_id: int,
    payload: ActivityPayload,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> ActivityOut:
    activity = get_activity_or_404(session, activity_id)
    duplicate = session.execute(
        select(SelectionActivity).where(SelectionActivity.code == payload.code).where(SelectionActivity.id != activity_id)
    ).scalars().first()
    if duplicate:
        raise HTTPException(status_code=400, detail="活动编码已存在")
    for key, value in payload.model_dump().items():
        if key == "status":
            continue
        setattr(activity, key, value)
    validate_activity_payload(activity)
    session.commit()
    session.refresh(activity)
    return serialize_activity(activity)


@router.get("/topics", response_model=list[TopicOut])
def list_topics(
    activity_id: int | None = None,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> list[TopicOut]:
    stmt = select(ThesisTopic).where(ThesisTopic.status != "deleted").order_by(ThesisTopic.id.desc())
    if activity_id is not None:
        stmt = stmt.where(ThesisTopic.activity_id == activity_id)
    rows = session.execute(stmt).scalars().all()
    return [serialize_topic(row) for row in rows]


@router.post("/topics", response_model=TopicOut)
def create_topic(
    payload: TopicPayload,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> TopicOut:
    get_activity_or_404(session, payload.activity_id)
    topic_data = payload.model_dump()
    topic_no = str(payload.topic_no or "").strip()
    if not topic_no:
        topic_no = generate_topic_no(session, payload.activity_id)
    topic_data["topic_no"] = topic_no
    existing = session.execute(select(ThesisTopic).where(ThesisTopic.topic_no == topic_no)).scalars().first()
    if existing:
        raise HTTPException(status_code=400, detail="题目编号已存在")
    topic = ThesisTopic(**topic_data)
    session.add(topic)
    session.commit()
    session.refresh(topic)
    return serialize_topic(topic)


@router.post("/activities/{activity_id}/topics/import")
def import_topics(
    activity_id: int,
    content: bytes = Body(..., media_type="application/octet-stream"),
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> dict[str, int]:
    get_activity_or_404(session, activity_id)
    try:
        result = import_topics_from_workbook(session, activity_id, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    session.commit()
    return {"imported_count": result.imported_count, "skipped_count": result.skipped_count}


@router.put("/topics/{topic_id}", response_model=TopicOut)
def update_topic(
    topic_id: int,
    payload: TopicPayload,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> TopicOut:
    get_activity_or_404(session, payload.activity_id)
    topic = get_topic_or_404(session, topic_id)
    topic_no = str(payload.topic_no or topic.topic_no).strip()
    duplicate = session.execute(
        select(ThesisTopic).where(ThesisTopic.topic_no == topic_no).where(ThesisTopic.id != topic_id)
    ).scalars().first()
    if duplicate:
        raise HTTPException(status_code=400, detail="题目编号已存在")
    if payload.capacity < topic.selected_count + topic.locked_count:
        raise HTTPException(status_code=400, detail="题目容量不能小于当前占用数")
    topic_data = payload.model_dump()
    topic_data["topic_no"] = topic_no
    for key, value in topic_data.items():
        setattr(topic, key, value)
    session.commit()
    session.refresh(topic)
    return serialize_topic(topic)


@router.delete("/topics/{topic_id}")
def delete_topic(
    topic_id: int,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> dict[str, bool]:
    topic = get_topic_or_404(session, topic_id)
    expire_reservations(session, activity_id=topic.activity_id)
    if topic.selected_count > 0 or topic.locked_count > 0:
        raise HTTPException(status_code=400, detail="已有学生选择或临时锁定的题目不能删除")
    has_active_selection = session.execute(
        select(ThesisSelection.id)
        .where(ThesisSelection.topic_id == topic_id)
        .where(ThesisSelection.status == "confirmed")
    ).first()
    has_active_reservation = session.execute(
        select(TopicReservation.id)
        .where(TopicReservation.topic_id == topic_id)
        .where(TopicReservation.status == "locked")
    ).first()
    if has_active_selection or has_active_reservation:
        raise HTTPException(status_code=400, detail="已有学生选择或临时锁定的题目不能删除")
    has_history = session.execute(
        select(ThesisSelection.id).where(ThesisSelection.topic_id == topic_id)
    ).first() or session.execute(
        select(TopicReservation.id).where(TopicReservation.topic_id == topic_id)
    ).first()
    if has_history:
        topic.status = "deleted"
        session.commit()
        return {"ok": True}
    session.delete(topic)
    session.commit()
    return {"ok": True}





@router.delete("/activities/{activity_id}/topics")
def delete_activity_topics(
    activity_id: int,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> dict[str, int]:
    get_activity_or_404(session, activity_id)
    expire_reservations(session, activity_id=activity_id)
    topics = session.execute(
        select(ThesisTopic)
        .where(ThesisTopic.activity_id == activity_id)
        .where(ThesisTopic.status != "deleted")
    ).scalars().all()
    if not topics:
        return {"deleted_count": 0}
    if any(topic.selected_count > 0 or topic.locked_count > 0 for topic in topics):
        raise HTTPException(status_code=400, detail="已有学生选择或临时锁定的题目不能一键删除")
    has_active_selection = session.execute(
        select(ThesisSelection.id)
        .where(ThesisSelection.activity_id == activity_id)
        .where(ThesisSelection.status == "confirmed")
    ).first()
    has_active_reservation = session.execute(
        select(TopicReservation.id)
        .where(TopicReservation.activity_id == activity_id)
        .where(TopicReservation.status == "locked")
    ).first()
    if has_active_selection or has_active_reservation:
        raise HTTPException(status_code=400, detail="已有学生选择或临时锁定的题目不能一键删除")
    deleted_count = len(topics)
    for topic in topics:
        has_history = session.execute(
            select(ThesisSelection.id).where(ThesisSelection.topic_id == topic.id)
        ).first() or session.execute(
            select(TopicReservation.id).where(TopicReservation.topic_id == topic.id)
        ).first()
        if has_history:
            topic.status = "deleted"
        else:
            session.delete(topic)
    session.commit()
    return {"deleted_count": deleted_count}


@router.get("/activities/{activity_id}/progress", response_model=ActivityProgress)
def activity_progress(
    activity_id: int,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> ActivityProgress:
    get_activity_or_404(session, activity_id)
    expire_reservations(session, activity_id=activity_id)
    topics = session.execute(
        select(ThesisTopic)
        .where(ThesisTopic.activity_id == activity_id)
        .where(ThesisTopic.status != "deleted")
    ).scalars().all()
    capacity_total = sum(topic.capacity for topic in topics)
    selected_total = sum(topic.selected_count for topic in topics)
    locked_total = sum(topic.locked_count for topic in topics)
    return ActivityProgress(
        activity_id=activity_id,
        topic_count=len(topics),
        capacity_total=capacity_total,
        selected_total=selected_total,
        locked_total=locked_total,
        remaining_total=max(0, capacity_total - selected_total - locked_total),
    )


@router.post("/activities/{activity_id}/publish", response_model=ActivityOut)
def publish_activity_action(
    activity_id: int,
    payload: AdminActionPayload,
    session: Session = Depends(get_session),
    admin: UserAccount = Depends(require_admin),
) -> ActivityOut:
    activity = get_activity_or_404(session, activity_id)
    change_activity_status(session, activity, "published", admin, payload.reason)
    session.commit()
    session.refresh(activity)
    return serialize_activity(activity)


@router.post("/activities/{activity_id}/pause", response_model=ActivityOut)
def pause_activity_action(
    activity_id: int,
    payload: AdminActionPayload,
    session: Session = Depends(get_session),
    admin: UserAccount = Depends(require_admin),
) -> ActivityOut:
    activity = get_activity_or_404(session, activity_id)
    change_activity_status(session, activity, "paused", admin, payload.reason)
    session.commit()
    session.refresh(activity)
    return serialize_activity(activity)


@router.post("/activities/{activity_id}/resume", response_model=ActivityOut)
def resume_activity_action(
    activity_id: int,
    payload: AdminActionPayload,
    session: Session = Depends(get_session),
    admin: UserAccount = Depends(require_admin),
) -> ActivityOut:
    activity = get_activity_or_404(session, activity_id)
    change_activity_status(session, activity, "published", admin, payload.reason)
    session.commit()
    session.refresh(activity)
    return serialize_activity(activity)


@router.post("/activities/{activity_id}/end", response_model=ActivityOut)
def end_activity_action(
    activity_id: int,
    payload: AdminActionPayload,
    session: Session = Depends(get_session),
    admin: UserAccount = Depends(require_admin),
) -> ActivityOut:
    activity = get_activity_or_404(session, activity_id)
    change_activity_status(session, activity, "ended", admin, payload.reason)
    session.commit()
    session.refresh(activity)
    return serialize_activity(activity)


@router.get("/reservations", response_model=list[ReservationAdminOut])
def list_reservations(
    activity_id: int | None = None,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> list[ReservationAdminOut]:
    from datetime import datetime, timezone

    expire_reservations(session, activity_id=activity_id)
    now = datetime.now(timezone.utc)
    stmt = (
        select(TopicReservation, Student, ThesisTopic)
        .join(Student, Student.id == TopicReservation.student_id)
        .join(ThesisTopic, ThesisTopic.id == TopicReservation.topic_id)
        .where(TopicReservation.status == "locked")
        .order_by(TopicReservation.id.desc())
    )
    if activity_id is not None:
        stmt = stmt.where(TopicReservation.activity_id == activity_id)
    rows = session.execute(stmt).all()
    session.commit()
    return [
        ReservationAdminOut(
            id=reservation.id,
            student_no=student.student_no,
            student_name=student.name,
            topic_no=topic.topic_no,
            topic_title=topic.title,
            teacher_name=topic.teacher_name,
            expires_at=reservation.expires_at,
            remaining_seconds=max(0, int((reservation.expires_at.replace(tzinfo=timezone.utc) - now).total_seconds())),
        )
        for reservation, student, topic in rows
    ]


@router.get("/students/progress", response_model=list[StudentProgressOut])
def student_progress(
    activity_id: int,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> list[StudentProgressOut]:
    from datetime import datetime, timezone

    get_activity_or_404(session, activity_id)
    expire_reservations(session, activity_id=activity_id)
    now = datetime.now(timezone.utc)
    students = (
        session.execute(
            select(Student)
            .where(Student.activity_id == activity_id)
            .where(Student.active.is_(True))
            .order_by(Student.student_no.asc())
        )
        .scalars()
        .all()
    )
    selections = (
        session.execute(
            select(ThesisSelection, ThesisTopic)
            .join(ThesisTopic, ThesisTopic.id == ThesisSelection.topic_id)
            .where(ThesisSelection.activity_id == activity_id)
            .where(ThesisSelection.status == "confirmed")
        )
        .all()
    )
    reservations = (
        session.execute(
            select(TopicReservation, ThesisTopic)
            .join(ThesisTopic, ThesisTopic.id == TopicReservation.topic_id)
            .where(TopicReservation.activity_id == activity_id)
            .where(TopicReservation.status == "locked")
        )
        .all()
    )
    selection_by_student = {selection.student_id: (selection, topic) for selection, topic in selections}
    reservation_by_student = {reservation.student_id: (reservation, topic) for reservation, topic in reservations}
    session.commit()

    result = []
    for student in students:
        selected = selection_by_student.get(student.id)
        locked = reservation_by_student.get(student.id)
        if selected:
            selection, topic = selected
            result.append(
                StudentProgressOut(
                    student_id=student.id,
                    student_no=student.student_no,
                    student_name=student.name,
                    major_name=student.major_name,
                    grade=student.grade,
                    squad=student.squad,
                    status="selected",
                    selection_id=selection.id,
                    topic_no=topic.topic_no,
                    topic_title=topic.title,
                    teacher_name=topic.teacher_name,
                    confirmed_at=selection.confirmed_at,
                )
            )
        elif locked:
            reservation, topic = locked
            expires_at = reservation.expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            result.append(
                StudentProgressOut(
                    student_id=student.id,
                    student_no=student.student_no,
                    student_name=student.name,
                    major_name=student.major_name,
                    grade=student.grade,
                    squad=student.squad,
                    status="locked",
                    topic_no=topic.topic_no,
                    topic_title=topic.title,
                    teacher_name=topic.teacher_name,
                    reservation_id=reservation.id,
                    reservation_remaining_seconds=max(0, int((expires_at - now).total_seconds())),
                )
            )
        else:
            result.append(
                StudentProgressOut(
                    student_id=student.id,
                    student_no=student.student_no,
                    student_name=student.name,
                    major_name=student.major_name,
                    grade=student.grade,
                    squad=student.squad,
                    status="unselected",
                )
            )
    return result


@router.get("/activities/{activity_id}/history", response_model=list[OperationLogOut])
def activity_history(
    activity_id: int,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> list[OperationLogOut]:
    activity = get_activity_or_404(session, activity_id)
    actions = {"publish_activity", "paused_activity", "ended_activity"}
    rows = (
        session.execute(
            select(OperationLog)
            .where(OperationLog.module == "thesis_selection")
            .where(OperationLog.object_no == activity.code)
            .where(OperationLog.action.in_(actions))
            .order_by(OperationLog.id.desc())
        )
        .scalars()
        .all()
    )
    return [
        OperationLogOut(
            id=row.id,
            operator=row.operator,
            action=row.action,
            object_no=row.object_no,
            before_value=row.before_value,
            after_value=row.after_value,
            reason=row.reason,
            created_at=row.created_at,
        )
        for row in rows
    ]


@router.post("/reservations/{reservation_id}/release")
def release_reservation_action(
    reservation_id: int,
    payload: AdminActionPayload,
    session: Session = Depends(get_session),
    admin: UserAccount = Depends(require_admin),
) -> dict[str, bool]:
    release_reservation(session, reservation_id, admin, payload.reason or "管理员释放锁定")
    session.commit()
    return {"ok": True}


@router.post("/selections/{selection_id}/cancel")
def cancel_selection_action(
    selection_id: int,
    payload: AdminActionPayload,
    session: Session = Depends(get_session),
    admin: UserAccount = Depends(require_admin),
) -> dict[str, bool]:
    cancel_selection(session, selection_id, admin, payload.reason)
    session.commit()
    return {"ok": True}


@router.get("/selections", response_model=list[SelectionResultOut])
def list_selections(
    activity_id: int | None = None,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
) -> list[SelectionResultOut]:
    stmt = (
        select(ThesisSelection, Student, ThesisTopic)
        .join(Student, Student.id == ThesisSelection.student_id)
        .join(ThesisTopic, ThesisTopic.id == ThesisSelection.topic_id)
        .where(ThesisSelection.status == "confirmed")
        .order_by(ThesisSelection.id.desc())
    )
    if activity_id is not None:
        stmt = stmt.where(ThesisSelection.activity_id == activity_id)
    rows = session.execute(stmt).all()
    return [
        SelectionResultOut(
            id=selection.id,
            student_no=student.student_no,
            student_name=student.name,
            squad=student.squad,
            major_name=student.major_name,
            topic_no=topic.topic_no,
            topic_title=topic.title,
            custom_title="",
            teacher_name=topic.teacher_name,
            confirmed_at=selection.confirmed_at,
        )
        for selection, student, topic in rows
    ]
