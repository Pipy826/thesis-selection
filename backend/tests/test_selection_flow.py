from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.models import Base, SelectionActivity, Student, ThesisSelection, ThesisTopic, TopicReservation, UserAccount
from backend.app.services.selection import (
    cancel_selection,
    confirm_reservation,
    create_reservation,
    expire_reservations,
    list_student_topics,
    release_student_reservation,
)


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:", future=True, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    with TestingSession() as db:
        yield db


def seed_base(session, capacity: int = 1):
    now = datetime.now(timezone.utc)
    activity = SelectionActivity(
        code="ACT-TEST",
        name="娴嬭瘯閫夐娲诲姩",
        grade="2026",
        status="published",
        open_at=now - timedelta(days=1),
        close_at=now + timedelta(days=3),
        lock_minutes=5,
    )
    session.add(activity)
    session.flush()
    student = Student(
        student_no="S001",
        name="瀛︾敓涓€",
        major_code="080910",
        major_name="鏁版嵁绉戝涓庡ぇ鏁版嵁鎶€鏈?",
        grade="2026",
        activity_id=activity.id,
    )
    other_student = Student(
        student_no="S002",
        name="瀛︾敓浜?",
        major_code="080910",
        major_name="鏁版嵁绉戝涓庡ぇ鏁版嵁鎶€鏈?",
        grade="2026",
        activity_id=activity.id,
    )
    topic = ThesisTopic(
        activity_id=activity.id,
        topic_no="T001",
        title="杞婚噺閿侀娴嬭瘯棰樼洰",
        teacher_name="鐜嬭€佸笀",
        teacher_department="璁＄畻鏈哄闄?",
        topic_type="绯荤粺寮€鍙?",
        major_code="080910",
        major_name="鏁版嵁绉戝涓庡ぇ鏁版嵁鎶€鏈?",
        capacity=capacity,
        intro="娴嬭瘯绠€浠?",
        requirements="娴嬭瘯瑕佹眰",
    )
    session.add_all([student, other_student, topic])
    session.commit()
    return activity, student, other_student, topic


def test_student_can_list_major_matched_topics(session):
    _, student, _, topic = seed_base(session)
    topics = list_student_topics(session, student)
    assert [item.id for item in topics] == [topic.id]


def test_reserve_then_confirm_consumes_one_capacity(session):
    _, student, _, topic = seed_base(session)
    reservation = create_reservation(session, student, topic.id)
    session.commit()

    session.refresh(topic)
    assert reservation.status == "locked"
    assert topic.locked_count == 1
    assert topic.selected_count == 0

    selection = confirm_reservation(session, student, reservation.id)
    session.commit()

    session.refresh(topic)
    assert selection.status == "confirmed"
    assert topic.locked_count == 0
    assert topic.selected_count == 1


def test_custom_topic_can_confirm_without_custom_title(session):
    _, student, _, topic = seed_base(session)
    topic.topic_type = "custom"
    reservation = create_reservation(session, student, topic.id)
    session.commit()

    selection = confirm_reservation(session, student, reservation.id)
    session.commit()

    assert selection.status == "confirmed"
    assert selection.custom_title == ""

def test_capacity_blocks_second_student_while_locked(session):
    _, student, other_student, topic = seed_base(session, capacity=1)
    create_reservation(session, student, topic.id)
    session.commit()

    with pytest.raises(HTTPException) as exc:
        create_reservation(session, other_student, topic.id)
    assert exc.value.status_code == 400
    assert exc.value.detail == "棰樼洰鍚嶉宸叉弧"


def test_student_cannot_hold_two_active_locks(session):
    _, student, _, topic = seed_base(session, capacity=2)
    create_reservation(session, student, topic.id)
    session.commit()

    with pytest.raises(HTTPException) as exc:
        create_reservation(session, student, topic.id)
    assert exc.value.status_code == 400
    assert exc.value.detail == "浣犲凡缁忔湁涓€涓湁鏁堥攣瀹?"


def test_student_can_release_current_lock(session):
    _, student, _, topic = seed_base(session, capacity=1)
    reservation = create_reservation(session, student, topic.id)
    session.commit()

    released = release_student_reservation(session, student, reservation.id)
    session.commit()

    session.refresh(topic)
    assert released.status == "released"
    assert topic.locked_count == 0
    assert topic.capacity - topic.selected_count - topic.locked_count == 1

    next_reservation = create_reservation(session, student, topic.id)
    assert next_reservation.status == "locked"


def test_student_cannot_release_other_students_lock(session):
    _, student, other_student, topic = seed_base(session, capacity=1)
    reservation = create_reservation(session, student, topic.id)
    session.commit()

    with pytest.raises(HTTPException) as exc:
        release_student_reservation(session, other_student, reservation.id)
    assert exc.value.status_code == 404

    session.refresh(topic)
    session.refresh(reservation)
    assert reservation.status == "locked"
    assert topic.locked_count == 1


def test_expired_lock_releases_capacity(session):
    _, student, _, topic = seed_base(session, capacity=1)
    reservation = TopicReservation(
        activity_id=student.activity_id,
        topic_id=topic.id,
        student_id=student.id,
        status="locked",
        created_at=datetime.now(timezone.utc) - timedelta(minutes=10),
        expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
    )
    topic.locked_count = 1
    session.add(reservation)
    session.commit()

    expired = expire_reservations(session)
    session.commit()

    session.refresh(topic)
    session.refresh(reservation)
    assert expired == 1
    assert reservation.status == "expired"
    assert topic.locked_count == 0


def test_expire_reservations_can_scope_to_activity(session):
    first_activity, first_student, _, first_topic = seed_base(session, capacity=1)
    now = datetime.now(timezone.utc)
    second_activity = SelectionActivity(
        code="ACT-OTHER",
        name="鍏朵粬閫夐娲诲姩",
        grade="2026",
        status="published",
        open_at=now - timedelta(days=1),
        close_at=now + timedelta(days=3),
        lock_minutes=5,
    )
    session.add(second_activity)
    session.flush()
    second_student = Student(
        student_no="S003",
        name="瀛︾敓涓?",
        major_code="080910",
        major_name="鏁版嵁绉戝涓庡ぇ鏁版嵁鎶€鏈?",
        grade="2026",
        activity_id=second_activity.id,
    )
    second_topic = ThesisTopic(
        activity_id=second_activity.id,
        topic_no="T002",
        title="鍏朵粬娲诲姩棰樼洰",
        teacher_name="鐜嬭€佸笀",
        teacher_department="璁＄畻鏈哄闄?",
        capacity=1,
    )
    session.add_all([second_student, second_topic])
    session.flush()
    first_reservation = TopicReservation(
        activity_id=first_activity.id,
        topic_id=first_topic.id,
        student_id=first_student.id,
        status="locked",
        created_at=now - timedelta(minutes=10),
        expires_at=now - timedelta(minutes=5),
    )
    second_reservation = TopicReservation(
        activity_id=second_activity.id,
        topic_id=second_topic.id,
        student_id=second_student.id,
        status="locked",
        created_at=now - timedelta(minutes=10),
        expires_at=now - timedelta(minutes=5),
    )
    first_topic.locked_count = 1
    second_topic.locked_count = 1
    session.add_all([first_reservation, second_reservation])
    session.commit()

    expired = expire_reservations(session, now, activity_id=first_activity.id)
    session.commit()

    session.refresh(first_topic)
    session.refresh(second_topic)
    session.refresh(first_reservation)
    session.refresh(second_reservation)
    assert expired == 1
    assert first_reservation.status == "expired"
    assert first_topic.locked_count == 0
    assert second_reservation.status == "locked"
    assert second_topic.locked_count == 1

def test_listing_topics_expires_stale_locks(session):
    _, student, other_student, topic = seed_base(session, capacity=1)
    reservation = TopicReservation(
        activity_id=student.activity_id,
        topic_id=topic.id,
        student_id=student.id,
        status="locked",
        created_at=datetime.now(timezone.utc) - timedelta(minutes=10),
        expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
    )
    topic.locked_count = 1
    session.add(reservation)
    session.commit()

    topics = list_student_topics(session, other_student)
    session.commit()

    session.refresh(topic)
    session.refresh(reservation)
    assert [item.id for item in topics] == [topic.id]
    assert reservation.status == "expired"
    assert topic.locked_count == 0
    assert topic.capacity - topic.selected_count - topic.locked_count == 1


def test_confirm_prevents_duplicate_selection(session):
    _, student, _, topic = seed_base(session, capacity=2)
    existing = ThesisSelection(
        activity_id=student.activity_id,
        topic_id=topic.id,
        student_id=student.id,
        status="confirmed",
        confirmed_at=datetime.now(timezone.utc),
    )
    session.add(existing)
    session.commit()

    with pytest.raises(HTTPException) as exc:
        create_reservation(session, student, topic.id)
    assert exc.value.status_code == 400
    assert exc.value.detail == "浣犲凡缁忓畬鎴愰€夐"


@pytest.mark.parametrize(
    ("status", "open_delta", "close_delta", "message"),
    [
        ("draft", -1, 3, "褰撳墠閫夐娲诲姩鏈彂甯?"),
        ("published", 1, 3, "褰撳墠閫夐娲诲姩灏氭湭寮€濮?"),
        ("published", -3, -1, "褰撳墠閫夐娲诲姩宸叉埅姝?"),
        ("paused", -1, 3, "褰撳墠閫夐娲诲姩宸叉殏鍋?"),
        ("ended", -1, 3, "褰撳墠閫夐娲诲姩宸茬粨鏉?"),
    ],
)
def test_activity_status_and_time_block_reservation(session, status, open_delta, close_delta, message):
    activity, student, _, topic = seed_base(session)
    now = datetime.now(timezone.utc)
    activity.status = status
    activity.open_at = now + timedelta(days=open_delta)
    activity.close_at = now + timedelta(days=close_delta)
    session.commit()

    with pytest.raises(HTTPException) as exc:
        create_reservation(session, student, topic.id)
    assert exc.value.status_code == 400
    assert exc.value.detail == message


def test_confirm_is_blocked_after_activity_close(session):
    activity, student, _, topic = seed_base(session, capacity=1)
    reservation = create_reservation(session, student, topic.id)
    session.commit()
    activity.close_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    session.commit()

    with pytest.raises(HTTPException) as exc:
        confirm_reservation(session, student, reservation.id)
    assert exc.value.status_code == 400
    assert exc.value.detail == "褰撳墠閫夐娲诲姩宸叉埅姝?"


def test_admin_cancel_selection_releases_capacity(session):
    _, student, _, topic = seed_base(session, capacity=1)
    reservation = create_reservation(session, student, topic.id)
    selection = confirm_reservation(session, student, reservation.id)
    admin = UserAccount(username="admin", password_hash="x", role="admin", display_name="绠＄悊鍛?")
    session.add(admin)
    session.commit()

    cancel_selection(session, selection.id, admin, "瀛︾敓璇€?")
    session.commit()

    session.refresh(topic)
    session.refresh(selection)
    assert selection.status == "canceled"
    assert topic.selected_count == 0


def test_reconfirm_same_reservation_does_not_consume_capacity_twice(session):
    _, student, _, topic = seed_base(session, capacity=1)
    reservation = create_reservation(session, student, topic.id)
    confirm_reservation(session, student, reservation.id)
    session.commit()

    with pytest.raises(HTTPException) as exc:
        confirm_reservation(session, student, reservation.id)
    assert exc.value.status_code == 400

    session.refresh(topic)
    selection_count = session.query(ThesisSelection).filter_by(student_id=student.id, topic_id=topic.id).count()
    assert topic.locked_count == 0
    assert topic.selected_count == 1
    assert selection_count == 1


def test_not_started_activity_still_allows_topic_browsing(session):
    activity, student, _, topic = seed_base(session)
    activity.open_at = datetime.now(timezone.utc) + timedelta(days=1)
    session.commit()

    topics = list_student_topics(session, student)
    assert [item.id for item in topics] == [topic.id]


def test_naive_local_activity_time_allows_reservation(session):
    activity, student, _, topic = seed_base(session)
    local_now = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=8))).replace(tzinfo=None)
    activity.open_at = local_now - timedelta(minutes=1)
    activity.close_at = local_now + timedelta(days=1)
    session.commit()

    reservation = create_reservation(session, student, topic.id)

    assert reservation.status == "locked"


def test_concurrent_reservations_do_not_oversell(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'concurrent.db'}",
        future=True,
        connect_args={"check_same_thread": False, "timeout": 30},
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    now = datetime.now(timezone.utc)
    with TestingSession() as db:
        activity = SelectionActivity(
            code="ACT-CONCURRENT",
            name="concurrent reservation test",
            grade="2026",
            status="published",
            open_at=now - timedelta(days=1),
            close_at=now + timedelta(days=1),
            lock_minutes=5,
        )
        db.add(activity)
        db.flush()
        topic = ThesisTopic(
            activity_id=activity.id,
            topic_no="T-CONCURRENT",
            title="concurrent topic",
            teacher_name="teacher",
            teacher_department="department",
            topic_type="normal",
            major_code="080910",
            major_name="major",
            capacity=1,
        )
        students = [
            Student(
                student_no=f"SC{i:03d}",
                name=f"student {i}",
                major_code="080910",
                major_name="major",
                grade="2026",
                activity_id=activity.id,
            )
            for i in range(12)
        ]
        db.add_all([topic, *students])
        db.commit()
        topic_id = topic.id
        student_ids = [student.id for student in students]

    barrier = Barrier(len(student_ids))

    def reserve_for_student(student_id: int) -> str:
        with TestingSession() as db:
            student = db.get(Student, student_id)
            barrier.wait()
            try:
                create_reservation(db, student, topic_id)
                db.commit()
                return "ok"
            except HTTPException:
                db.rollback()
                return "blocked"

    with ThreadPoolExecutor(max_workers=len(student_ids)) as executor:
        results = list(executor.map(reserve_for_student, student_ids))

    with TestingSession() as db:
        topic = db.get(ThesisTopic, topic_id)
        locked_count = db.query(TopicReservation).filter_by(topic_id=topic_id, status="locked").count()
        assert results.count("ok") == 1
        assert locked_count == 1
        assert topic.locked_count == 1
        assert topic.selected_count == 0
