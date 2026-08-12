from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import Select, select, update
from sqlalchemy.orm import Session

from ..models import OperationLog, SelectionActivity, Student, ThesisSelection, ThesisTopic, TopicReservation, UserAccount

ACTIVE_RESERVATION = "locked"
ACTIVE_SELECTIONS = {"confirmed", "locked"}
SELECTING_STATUS = "published"
LOCAL_TIMEZONE = timezone(timedelta(hours=8))


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _activity_as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=LOCAL_TIMEZONE).astimezone(timezone.utc)
    return value.astimezone(timezone.utc)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _topic_for_update(topic_id: int) -> Select[tuple[ThesisTopic]]:
    return select(ThesisTopic).where(ThesisTopic.id == topic_id).with_for_update()


def _log(session: Session, operator: str, action: str, object_no: str, before: str, after: str, reason: str = "") -> None:
    session.add(
        OperationLog(
            operator=operator,
            module="thesis_selection",
            action=action,
            object_no=object_no,
            before_value=before,
            after_value=after,
            reason=reason,
        )
    )


def validate_activity_window(activity: SelectionActivity | None, now: datetime | None = None) -> None:
    now = now or _now()
    if not activity:
        raise HTTPException(status_code=400, detail="褰撳墠閫夐娲诲姩涓嶅瓨鍦?")
    if activity.status == "draft":
        raise HTTPException(status_code=400, detail="褰撳墠閫夐娲诲姩鏈彂甯?")
    if activity.status == "paused":
        raise HTTPException(status_code=400, detail="褰撳墠閫夐娲诲姩宸叉殏鍋?")
    if activity.status == "ended":
        raise HTTPException(status_code=400, detail="褰撳墠閫夐娲诲姩宸茬粨鏉?")
    if activity.status != SELECTING_STATUS:
        raise HTTPException(status_code=400, detail="褰撳墠閫夐娲诲姩涓嶅彲閫?")
    if _activity_as_utc(activity.open_at) > now:
        raise HTTPException(status_code=400, detail="褰撳墠閫夐娲诲姩灏氭湭寮€濮?")
    if _activity_as_utc(activity.close_at) <= now:
        raise HTTPException(status_code=400, detail="褰撳墠閫夐娲诲姩宸叉埅姝?")


def validate_activity_payload(activity: SelectionActivity) -> None:
    if _activity_as_utc(activity.open_at) >= _activity_as_utc(activity.close_at):
        raise HTTPException(status_code=400, detail="寮€鏀炬椂闂村繀椤绘棭浜庢埅姝㈡椂闂?")
    if activity.lock_minutes <= 0:
        raise HTTPException(status_code=400, detail="閿侀鏃堕暱蹇呴』澶т簬0")


def expire_reservations(session: Session, now: datetime | None = None, activity_id: int | None = None) -> int:
    now = now or _now()
    stmt = (
        select(TopicReservation, ThesisTopic)
        .join(ThesisTopic, ThesisTopic.id == TopicReservation.topic_id)
        .where(TopicReservation.status == ACTIVE_RESERVATION)
        .where(TopicReservation.expires_at <= now)
    )
    if activity_id is not None:
        stmt = stmt.where(TopicReservation.activity_id == activity_id)
    rows = session.execute(stmt).all()
    expired_count = 0
    for reservation, topic in rows:
        if topic and topic.locked_count > 0:
            topic.locked_count -= 1
        reservation.status = "expired"
        expired_count += 1
    if expired_count:
        session.flush()
    return expired_count


def list_student_topics(session: Session, student: Student) -> list[ThesisTopic]:
    expire_reservations(session, activity_id=student.activity_id)
    return (
        session.execute(
            select(ThesisTopic)
            .where(ThesisTopic.activity_id == student.activity_id)
            .where(ThesisTopic.status == "published")
            .order_by(ThesisTopic.id.asc())
        )
        .scalars()
        .all()
    )


def create_reservation(session: Session, student: Student, topic_id: int) -> TopicReservation:
    now = _now()
    expire_reservations(session, now, activity_id=student.activity_id)
    topic = session.execute(_topic_for_update(topic_id)).scalars().first()
    if not topic or topic.activity_id != student.activity_id or topic.status != "published":
        raise HTTPException(status_code=404, detail="棰樼洰涓嶅瓨鍦ㄦ垨涓嶅彲閫?")
    activity = session.get(SelectionActivity, student.activity_id)
    validate_activity_window(activity, now)
    active_reservation = (
        session.execute(
            select(TopicReservation)
            .where(TopicReservation.activity_id == student.activity_id)
            .where(TopicReservation.student_id == student.id)
            .where(TopicReservation.status == ACTIVE_RESERVATION)
        )
        .scalars()
        .first()
    )
    if active_reservation:
        raise HTTPException(status_code=400, detail="浣犲凡缁忔湁涓€涓湁鏁堥攣瀹?")
    active_selection = (
        session.execute(
            select(ThesisSelection)
            .where(ThesisSelection.activity_id == student.activity_id)
            .where(ThesisSelection.student_id == student.id)
            .where(ThesisSelection.status.in_(ACTIVE_SELECTIONS))
        )
        .scalars()
        .first()
    )
    if active_selection:
        raise HTTPException(status_code=400, detail="浣犲凡缁忓畬鎴愰€夐")
    locked = session.execute(
        update(ThesisTopic)
        .where(ThesisTopic.id == topic.id)
        .where(ThesisTopic.capacity > ThesisTopic.selected_count + ThesisTopic.locked_count)
        .values(locked_count=ThesisTopic.locked_count + 1)
    )
    if locked.rowcount != 1:
        raise HTTPException(status_code=400, detail="棰樼洰鍚嶉宸叉弧")
    reservation = TopicReservation(
        activity_id=student.activity_id,
        topic_id=topic.id,
        student_id=student.id,
        status=ACTIVE_RESERVATION,
        created_at=now,
        expires_at=now + timedelta(minutes=activity.lock_minutes),
    )
    session.add(reservation)
    session.flush()
    return reservation


def confirm_reservation(session: Session, student: Student, reservation_id: int, custom_title: str = "") -> ThesisSelection:
    now = _now()
    expire_reservations(session, now, activity_id=student.activity_id)
    reservation = session.get(TopicReservation, reservation_id)
    if not reservation or reservation.student_id != student.id:
        raise HTTPException(status_code=404, detail="閿佸畾璁板綍涓嶅瓨鍦?")
    if reservation.status != ACTIVE_RESERVATION:
        raise HTTPException(status_code=400, detail="閿佸畾宸插け鏁?")
    activity = session.get(SelectionActivity, reservation.activity_id)
    validate_activity_window(activity, now)
    if _as_utc(reservation.expires_at) <= now:
        expire_reservations(session, now, activity_id=reservation.activity_id)
        raise HTTPException(status_code=400, detail="閿佸畾宸茶繃鏈?")
    topic = session.execute(_topic_for_update(reservation.topic_id)).scalars().first()
    if not topic or topic.locked_count <= 0:
        raise HTTPException(status_code=400, detail="棰樼洰鍚嶉鐘舵€佸紓甯?")
    custom_title = custom_title.strip()
    active_selection = (
        session.execute(
            select(ThesisSelection)
            .where(ThesisSelection.activity_id == student.activity_id)
            .where(ThesisSelection.student_id == student.id)
            .where(ThesisSelection.status.in_(ACTIVE_SELECTIONS))
        )
        .scalars()
        .first()
    )
    if active_selection:
        raise HTTPException(status_code=400, detail="浣犲凡缁忓畬鎴愰€夐")
    confirmed = session.execute(
        update(TopicReservation)
        .where(TopicReservation.id == reservation.id)
        .where(TopicReservation.status == ACTIVE_RESERVATION)
        .values(status="confirmed", confirmed_at=now, custom_title=custom_title)
    )
    if confirmed.rowcount != 1:
        raise HTTPException(status_code=400, detail="閿佸畾宸插け鏁?")
    consumed = session.execute(
        update(ThesisTopic)
        .where(ThesisTopic.id == topic.id)
        .where(ThesisTopic.locked_count > 0)
        .values(locked_count=ThesisTopic.locked_count - 1, selected_count=ThesisTopic.selected_count + 1)
    )
    if consumed.rowcount != 1:
        raise HTTPException(status_code=400, detail="棰樼洰鍚嶉鐘舵€佸紓甯?")
    selection = ThesisSelection(
        activity_id=student.activity_id,
        topic_id=topic.id,
        student_id=student.id,
        status="confirmed",
        created_at=now,
        confirmed_at=now,
        source="student",
        custom_title=custom_title,
    )
    session.add(selection)
    session.flush()
    return selection


def publish_activity(session: Session, activity: SelectionActivity, admin: UserAccount, reason: str = "") -> SelectionActivity:
    expire_reservations(session, activity_id=activity.id)
    validate_activity_payload(activity)
    if _activity_as_utc(activity.close_at) <= _now():
        raise HTTPException(status_code=400, detail="鎴鏃堕棿宸茶繃锛屼笉鑳藉彂甯?")
    topic_count = (
        session.execute(
            select(ThesisTopic)
            .where(ThesisTopic.activity_id == activity.id)
            .where(ThesisTopic.status == "published")
        )
        .scalars()
        .all()
    )
    if not topic_count:
        raise HTTPException(status_code=400, detail="鍙戝竷鍓嶈嚦灏戦渶瑕佷竴涓凡鍙戝竷棰樼洰")
    before = activity.status
    activity.status = SELECTING_STATUS
    _log(session, admin.username, "publish_activity", activity.code, before, activity.status, reason)
    session.flush()
    return activity


def change_activity_status(
    session: Session,
    activity: SelectionActivity,
    status: str,
    admin: UserAccount,
    reason: str = "",
) -> SelectionActivity:
    if status not in {"draft", "paused", "ended", SELECTING_STATUS}:
        raise HTTPException(status_code=400, detail="娲诲姩鐘舵€佷笉鏀寔")
    if status == SELECTING_STATUS:
        return publish_activity(session, activity, admin, reason)
    before = activity.status
    activity.status = status
    if status in {"paused", "ended"}:
        release_active_reservations(session, activity.id, admin, f"娲诲姩{status}")
    _log(session, admin.username, f"{status}_activity", activity.code, before, activity.status, reason)
    session.flush()
    return activity


def release_active_reservations(session: Session, activity_id: int, admin: UserAccount, reason: str = "") -> int:
    rows = (
        session.execute(
            select(TopicReservation)
            .where(TopicReservation.activity_id == activity_id)
            .where(TopicReservation.status == ACTIVE_RESERVATION)
        )
        .scalars()
        .all()
    )
    for reservation in rows:
        topic = session.get(ThesisTopic, reservation.topic_id)
        if topic and topic.locked_count > 0:
            topic.locked_count -= 1
        reservation.status = "released"
        reservation.reason = reason
        _log(session, admin.username, "release_reservation", str(reservation.id), "locked", "released", reason)
    session.flush()
    return len(rows)


def release_reservation(session: Session, reservation_id: int, admin: UserAccount, reason: str = "") -> TopicReservation:
    reservation = session.get(TopicReservation, reservation_id)
    if not reservation:
        raise HTTPException(status_code=404, detail="閿佸畾璁板綍涓嶅瓨鍦?")
    if reservation.status != ACTIVE_RESERVATION:
        raise HTTPException(status_code=400, detail="閿佸畾璁板綍宸插け鏁?")
    topic = session.get(ThesisTopic, reservation.topic_id)
    if topic and topic.locked_count > 0:
        topic.locked_count -= 1
    reservation.status = "released"
    reservation.reason = reason
    _log(session, admin.username, "release_reservation", str(reservation.id), "locked", "released", reason)
    session.flush()
    return reservation


def release_student_reservation(session: Session, student: Student, reservation_id: int, reason: str = "学生自行释放锁定") -> TopicReservation:
    reservation = session.get(TopicReservation, reservation_id)
    if not reservation or reservation.student_id != student.id or reservation.activity_id != student.activity_id:
        raise HTTPException(status_code=404, detail="锁定记录不存在")
    if reservation.status != ACTIVE_RESERVATION:
        raise HTTPException(status_code=400, detail="锁定记录已失效")
    topic = session.get(ThesisTopic, reservation.topic_id)
    if topic and topic.locked_count > 0:
        topic.locked_count -= 1
    reservation.status = "released"
    reservation.reason = reason
    _log(session, student.student_no, "release_reservation", str(reservation.id), "locked", "released", reason)
    session.flush()
    return reservation


def cancel_selection(session: Session, selection_id: int, admin: UserAccount, reason: str) -> ThesisSelection:
    if not reason.strip():
        raise HTTPException(status_code=400, detail="鍙栨秷閫夐蹇呴』濉啓鍘熷洜")
    selection = session.get(ThesisSelection, selection_id)
    if not selection:
        raise HTTPException(status_code=404, detail="閫夐缁撴灉涓嶅瓨鍦?")
    if selection.status != "confirmed":
        raise HTTPException(status_code=400, detail="閫夐缁撴灉宸插彇娑堟垨澶辨晥")
    topic = session.get(ThesisTopic, selection.topic_id)
    if topic and topic.selected_count > 0:
        topic.selected_count -= 1
    selection.status = "canceled"
    selection.canceled_at = _now()
    selection.reason = reason
    _log(session, admin.username, "cancel_selection", str(selection.id), "confirmed", "canceled", reason)
    session.flush()
    return selection


def cancel_student_selection(session: Session, student: Student, selection_id: int, reason: str = "瀛︾敓鑷鍙栨秷") -> ThesisSelection:
    selection = session.get(ThesisSelection, selection_id)
    if not selection or selection.student_id != student.id:
        raise HTTPException(status_code=404, detail="閫夐缁撴灉涓嶅瓨鍦?")
    operator = UserAccount(username=student.student_no, password_hash="", role="student", display_name=student.name)
    return cancel_selection(session, selection_id, operator, reason or "瀛︾敓鑷鍙栨秷")
