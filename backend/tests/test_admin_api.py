from __future__ import annotations

from io import BytesIO
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db import get_session
from backend.app.main import app
from backend.app.models import Base, SelectionActivity, Student, ThesisSelection, ThesisTopic, TopicReservation, UserAccount
from backend.app.core.security import hash_password
from backend.app.services.topic_import import teacher_department_for, topic_type_for


def build_standard_topics_xlsx() -> bytes:
    rows = [
        ["2026\u5c4a\u672c\u79d1\u6bd5\u4e1a\u8bba\u6587\uff08\u8bbe\u8ba1\uff09\u9009\u9898", "", "", "", ""],
        ["\u5e8f\u53f7", "\u6307\u5bfc\u6559\u5e08", "\u8054\u7cfb\u7535\u8bdd", "\u8bba\u6587\uff08\u8bbe\u8ba1\uff09\u9009\u9898", "\u5efa\u8bae\u5b66\u751f\u4e13\u4e1a"],
        ["1", "\u5f20\u660e", "13800000000", "\u57fa\u4e8exxx\u7684xxx\u5e73\u53f0/\u7cfb\u7edf\u7684\u8bbe\u8ba1\u4e0e\u5b9e\u73b0", "\u4fe1\u5b89"],
        ["2", "", "", "\u57fa\u4e8exxx\u7684xxx\u5e73\u53f0/\u7cfb\u7edf\u7684\u8bbe\u8ba1\u4e0e\u5b9e\u73b0", "\u5927\u6570\u636e"],
        ["3", "", "", "AI\u751f\u6210\u5185\u5bb9\u5728\u7535\u4fe1\u8bc8\u9a97\u4e2d\u7684\u6ee5\u7528\u673a\u5236\u4e0e\u6cbb\u7406\u5bf9\u7b56\u5206\u6790\uff08\u2014\u2014\u4ee5**\u6848\u4e3a\u4f8b\uff09", "\u7f51\u5b89"],
    ]
    sheet_rows = []
    for row_index, row in enumerate(rows, start=1):
        cells = []
        for col_index, value in enumerate(row):
            reference = f"{chr(ord('A') + col_index)}{row_index}"
            cells.append(f'<c r="{reference}" t="inlineStr"><is><t>{escape(value)}</t></is></c>')
        sheet_rows.append(f'<row r="{row_index}">{"".join(cells)}</row>')
    sheet_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>{"".join(sheet_rows)}</sheetData></worksheet>'''.encode()
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>''')
        archive.writestr("_rels/.rels", '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>''')
        archive.writestr("xl/workbook.xml", '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>''')
        archive.writestr("xl/_rels/workbook.xml.rels", '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>''')
        archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return output.getvalue()


def test_topic_type_detects_placeholder_titles_as_self_proposed():
    assert topic_type_for("基于****的电子病历智能分析系统的设计") == "自拟题"
    assert topic_type_for("基于微信小程序的互联网XX管理信息系统设计与应用") == "自拟题"
    assert topic_type_for("XXX安全风险的智能视觉-物联网融合实时预警系统设计") == "自拟题"
    assert topic_type_for("AI生成内容在电信诈骗中的滥用机制与治理对策分析（——以**案为例）") == "固定题"
    assert topic_type_for("基于*****的在线评论情感分类模型研究") == "自拟题"
    assert topic_type_for("基于xx技术的xx平台网络水军识别") == "自拟题"
    assert topic_type_for("**数据/算法/技术在网络安全中的应用研究--以**为例（论文）") == "自拟题"
    assert topic_type_for("XX案侵犯公民个人信息犯罪治理研究--以“XXX”为例") == "自拟题"
    assert topic_type_for("XX案网站重构难点及对策--以“XXX”为例【难度大，建议有接触此类案件的同学选】") == "自拟题"
    assert topic_type_for("XX涉案服务器取证难点及对策--以“XX”案为例【难度大，建议有接触此类案件的同学选】") == "自拟题"
    assert topic_type_for("XX案涉诈APK的情报（提取、分析、应用...）【结合自身情况补充】") == "自拟题"
    assert topic_type_for("面向**数据的数据分析与可视化---以**为例（论文）") == "自拟题"


def test_teacher_department_uses_information_technology_for_all_teachers():
    assert teacher_department_for("李刚") == "信息技术学院"
    assert teacher_department_for("于小川") == "信息技术学院"

def test_admin_activity_topic_and_progress_flow():
    engine = create_engine(
        "sqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    def override_session():
        with TestingSession() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        with TestClient(app) as client:
            with TestingSession() as session:
                session.add(
                    UserAccount(
                        username="admin",
                        password_hash=hash_password("admin123"),
                        role="admin",
                        display_name="测试管理员",
                    )
                )
                session.commit()

            login_response = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
            assert login_response.status_code == 200
            headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}

            now = datetime.now(timezone.utc)
            activity_payload = {
                "code": "ACT-API",
                "name": "接口测试活动",
                "grade": "2026",
                "status": "published",
                "open_at": (now - timedelta(days=1)).isoformat(),
                "close_at": (now + timedelta(days=3)).isoformat(),
                "lock_minutes": 5,
                "description": "管理端接口测试",
            }
            activity_response = client.post("/api/admin/activities", json=activity_payload, headers=headers)
            assert activity_response.status_code == 200
            activity = activity_response.json()
            assert activity["code"] == "ACT-API"
            assert activity["status"] == "draft"

            topic_payload = {
                "activity_id": activity["id"],
                "title": "管理端创建题目",
                "teacher_name": "王老师",
                "teacher_department": "计算机学院",
                "topic_type": "系统开发",
                "major_code": "080910",
                "major_name": "数据科学与大数据技术",
                "capacity": 2,
                "intro": "测试简介",
                "requirements": "测试要求",
                "status": "published",
            }
            topic_response = client.post("/api/admin/topics", json=topic_payload, headers=headers)
            assert topic_response.status_code == 200
            topic = topic_response.json()
            assert topic["topic_no"] == "T001"
            assert topic["remaining"] == 2

            publish_response = client.post(
                f"/api/admin/activities/{activity['id']}/publish",
                json={"reason": "接口测试发布"},
                headers=headers,
            )
            assert publish_response.status_code == 200
            assert publish_response.json()["status"] == "published"

            progress_response = client.get(f"/api/admin/activities/{activity['id']}/progress", headers=headers)
            assert progress_response.status_code == 200
            progress = progress_response.json()
            assert progress["topic_count"] == 1
            assert progress["capacity_total"] == 2
            assert progress["remaining_total"] == 2
    finally:
        app.dependency_overrides.clear()


def test_admin_student_progress_groups_selected_locked_and_unselected():
    engine = create_engine(
        "sqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    def override_session():
        with TestingSession() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        now = datetime.now(timezone.utc)
        with TestingSession() as session:
            activity = SelectionActivity(
                code="ACT-PROGRESS",
                name="进度测试活动",
                grade="2026",
                status="published",
                open_at=now - timedelta(days=1),
                close_at=now + timedelta(days=1),
                lock_minutes=5,
            )
            session.add(activity)
            session.flush()
            students = [
                Student(student_no=f"S00{i}", name=f"学生{i}", major_code="080910", major_name="数据科学与大数据技术", activity_id=activity.id)
                for i in range(1, 4)
            ]
            topic = ThesisTopic(
                activity_id=activity.id,
                topic_no="T-PROGRESS",
                title="进度测试题目",
                teacher_name="王老师",
                teacher_department="计算机学院",
                capacity=3,
            )
            admin = UserAccount(username="progress-admin", password_hash=hash_password("admin123"), role="admin", display_name="管理员")
            session.add_all([*students, topic, admin])
            session.flush()
            session.add(
                TopicReservation(
                    activity_id=activity.id,
                    topic_id=topic.id,
                    student_id=students[1].id,
                    status="locked",
                    created_at=now,
                    expires_at=now + timedelta(minutes=5),
                    custom_title="不应展示的锁定标题",
                )
            )
            session.add(
                ThesisSelection(
                    activity_id=activity.id,
                    topic_id=topic.id,
                    student_id=students[0].id,
                    status="confirmed",
                    created_at=now,
                    confirmed_at=now,
                    custom_title="不应展示的确认标题",
                )
            )
            topic.locked_count = 1
            topic.selected_count = 1
            session.commit()

        with TestClient(app) as client:
            login = client.post("/api/auth/login", json={"username": "progress-admin", "password": "admin123"})
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
            response = client.get(f"/api/admin/students/progress?activity_id={activity.id}", headers=headers)
            assert response.status_code == 200
            statuses = {row["student_no"]: row["status"] for row in response.json()}
            assert statuses == {"S001": "selected", "S002": "locked", "S003": "unselected"}

            reservations = client.get(f"/api/admin/reservations?activity_id={activity.id}", headers=headers)
            assert reservations.status_code == 200
            assert reservations.json()[0]["topic_title"] == "进度测试题目"

            selections = client.get(f"/api/admin/selections?activity_id={activity.id}", headers=headers)
            assert selections.status_code == 200
            assert selections.json()[0]["topic_title"] == "进度测试题目"
            assert selections.json()[0]["custom_title"] == ""
    finally:
        app.dependency_overrides.clear()


def test_admin_can_delete_topic_with_inactive_history():
    engine = create_engine(
        "sqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    def override_session():
        with TestingSession() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        now = datetime.now(timezone.utc)
        with TestingSession() as session:
            activity = SelectionActivity(
                code="ACT-DELETE",
                name="删除测试活动",
                grade="2026",
                status="published",
                open_at=now - timedelta(days=1),
                close_at=now + timedelta(days=1),
                lock_minutes=5,
            )
            session.add(activity)
            session.flush()
            student = Student(
                student_no="S-DELETE",
                name="删除测试学生",
                major_code="080904",
                major_name="信息安全",
                activity_id=activity.id,
            )
            topic = ThesisTopic(
                activity_id=activity.id,
                topic_no="T-DELETE",
                title="可删除历史题目",
                teacher_name="王老师",
                teacher_department="计算机学院",
                capacity=1,
            )
            admin = UserAccount(
                username="delete-admin",
                password_hash=hash_password("admin123"),
                role="admin",
                display_name="管理员",
            )
            session.add_all([student, topic, admin])
            session.flush()
            session.add(
                ThesisSelection(
                    activity_id=activity.id,
                    topic_id=topic.id,
                    student_id=student.id,
                    status="canceled",
                    created_at=now,
                    confirmed_at=now,
                    canceled_at=now,
                )
            )
            session.add(
                TopicReservation(
                    activity_id=activity.id,
                    topic_id=topic.id,
                    student_id=student.id,
                    status="released",
                    created_at=now,
                    expires_at=now + timedelta(minutes=5),
                )
            )
            session.commit()
            topic_id = topic.id

        with TestClient(app) as client:
            login = client.post("/api/auth/login", json={"username": "delete-admin", "password": "admin123"})
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
            response = client.delete(f"/api/admin/topics/{topic_id}", headers=headers)
            assert response.status_code == 200
            assert response.json() == {"ok": True}

        with TestingSession() as session:
            deleted_topic = session.get(ThesisTopic, topic_id)
            assert deleted_topic is not None
            assert deleted_topic.status == "deleted"
    finally:
        app.dependency_overrides.clear()


def test_admin_can_delete_all_unused_topics_and_blocks_occupied_topics():
    engine = create_engine(
        "sqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    def override_session():
        with TestingSession() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        now = datetime.now(timezone.utc)
        with TestingSession() as session:
            admin = UserAccount(
                username="delete-all-admin",
                password_hash=hash_password("admin123"),
                role="admin",
                display_name="管理员",
            )
            free_activity = SelectionActivity(
                code="ACT-DELETE-ALL",
                name="批量删除测试活动",
                grade="2026",
                status="draft",
                open_at=now - timedelta(days=1),
                close_at=now + timedelta(days=1),
                lock_minutes=5,
            )
            occupied_activity = SelectionActivity(
                code="ACT-DELETE-ALL-OCCUPIED",
                name="批量删除占用测试活动",
                grade="2026",
                status="published",
                open_at=now - timedelta(days=1),
                close_at=now + timedelta(days=1),
                lock_minutes=5,
            )
            session.add_all([admin, free_activity, occupied_activity])
            session.flush()
            free_topics = [
                ThesisTopic(
                    activity_id=free_activity.id,
                    topic_no=f"T-DELETE-ALL-{index}",
                    title=f"可批量删除题目{index}",
                    teacher_name="王老师",
                    teacher_department="计算机学院",
                    capacity=1,
                )
                for index in range(1, 3)
            ]
            occupied_topic = ThesisTopic(
                activity_id=occupied_activity.id,
                topic_no="T-DELETE-ALL-OCCUPIED",
                title="有占用题目",
                teacher_name="王老师",
                teacher_department="计算机学院",
                capacity=1,
                selected_count=1,
            )
            student = Student(
                student_no="S-DELETE-ALL",
                name="批量删除测试学生",
                major_code="080904",
                major_name="信息安全",
                activity_id=occupied_activity.id,
            )
            session.add_all([*free_topics, occupied_topic, student])
            session.flush()
            session.add(
                ThesisSelection(
                    activity_id=occupied_activity.id,
                    topic_id=occupied_topic.id,
                    student_id=student.id,
                    status="confirmed",
                    created_at=now,
                    confirmed_at=now,
                )
            )
            session.commit()
            free_activity_id = free_activity.id
            occupied_activity_id = occupied_activity.id

        with TestClient(app) as client:
            login = client.post("/api/auth/login", json={"username": "delete-all-admin", "password": "admin123"})
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
            response = client.delete(f"/api/admin/activities/{free_activity_id}/topics", headers=headers)
            assert response.status_code == 200
            assert response.json() == {"deleted_count": 2}

            blocked = client.delete(f"/api/admin/activities/{occupied_activity_id}/topics", headers=headers)
            assert blocked.status_code == 400
            assert blocked.json()["detail"] == "已有学生选择或临时锁定的题目不能一键删除"

        with TestingSession() as session:
            remaining_free_topics = session.execute(
                select(ThesisTopic).where(ThesisTopic.activity_id == free_activity_id)
            ).scalars().all()
            remaining_occupied_topics = session.execute(
                select(ThesisTopic).where(ThesisTopic.activity_id == occupied_activity_id)
            ).scalars().all()
            assert remaining_free_topics == []
            assert len(remaining_occupied_topics) == 1
    finally:
        app.dependency_overrides.clear()

def test_admin_imports_standard_topic_workbook():
    engine = create_engine(
        "sqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    def override_session():
        with TestingSession() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        now = datetime.now(timezone.utc)
        with TestingSession() as session:
            activity = SelectionActivity(
                code="ACT-IMPORT",
                name="import activity",
                grade="2026",
                status="draft",
                open_at=now - timedelta(days=1),
                close_at=now + timedelta(days=1),
                lock_minutes=5,
            )
            admin = UserAccount(
                username="import-admin",
                password_hash=hash_password("admin123"),
                role="admin",
                display_name="import admin",
            )
            session.add_all([activity, admin])
            session.commit()
            activity_id = activity.id

        with TestClient(app) as client:
            login = client.post("/api/auth/login", json={"username": "import-admin", "password": "admin123"})
            headers = {"Authorization": f"Bearer {login.json()['access_token']}", "Content-Type": "application/octet-stream"}
            response = client.post(
                f"/api/admin/activities/{activity_id}/topics/import",
                content=build_standard_topics_xlsx(),
                headers=headers,
            )
            assert response.status_code == 200
            assert response.json() == {"imported_count": 2, "skipped_count": 0}

        with TestingSession() as session:
            topics = session.execute(select(ThesisTopic).order_by(ThesisTopic.topic_no.asc())).scalars().all()
            assert [topic.topic_no for topic in topics] == ["T001", "T003"]
            assert topics[0].teacher_name == "\u5f20\u660e"
            assert topics[1].teacher_name == "\u5f20\u660e"
            assert topics[0].major_name == "\u4fe1\u606f\u5b89\u5168\u3001\u6570\u636e\u79d1\u5b66\u4e0e\u5927\u6570\u636e\u6280\u672f"
            assert topics[0].capacity == 2
            assert topics[0].topic_type == "\u81ea\u62df\u9898"
            assert topics[1].major_name == "\u7f51\u7edc\u5b89\u5168\u4e0e\u6267\u6cd5"
            assert topics[1].capacity == 1
            assert topics[1].topic_type == "\u56fa\u5b9a\u9898"
            assert topics[0].requirements == "\u8054\u7cfb\u7535\u8bdd\uff1a13800000000"
    finally:
        app.dependency_overrides.clear()
def test_topic_type_detects_case_placeholders_as_fixed():
    assert topic_type_for("基于****的电子病历智能分析系统的设计") == "自拟题"
    assert topic_type_for("AI生成内容在电信诈骗中的滥用机制与治理对策分析（——以**案为例）") == "固定题"
    assert topic_type_for("非法入侵案现场勘验难点及对策--以“XX”为例") == "固定题"
