import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
TEST_DB = Path(tempfile.gettempdir()) / "thesis_selection_test.db"
if TEST_DB.exists():
    TEST_DB.unlink()

sys.path.insert(0, str(ROOT))
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"

from app import (  # noqa: E402
    Batch,
    Direction,
    SessionLocal,
    Student,
    Topic,
    User,
    app,
    dump_json,
    hash_password,
    init_database,
    NOW,
)


def insert_test_data() -> None:
    init_database()
    with SessionLocal() as session:
        if session.query(User).filter(User.username == "real_student").first():
            return

        batch = Batch(
            code="REAL-B2027001",
            name="真实数据测试批次",
            status="进行中",
            grade="2027届",
            open_at=NOW() - timedelta(days=1),
            close_at=NOW() + timedelta(days=5),
            release_deadline_minutes=5,
            review_mode="review",
            description="测试环境显式写入的数据，不由应用启动自动生成。",
        )
        session.add(batch)
        session.flush()

        direction = Direction(
            batch_id=batch.id,
            code="REAL-D01",
            name="网络安全",
            description="真实数据测试方向",
            recommended=True,
            visible_major_codes=dump_json([{"code": "080904K", "name": "信息安全"}]),
            topic_count=1,
        )
        session.add(direction)
        session.flush()

        student = Student(
            student_no="REAL20270001",
            name="测试学生",
            major_code="080904K",
            major_name="信息安全",
            grade="2024",
            batch_id=batch.id,
            role="student",
        )
        session.add(student)
        session.flush()

        topic = Topic(
            batch_id=batch.id,
            direction_id=direction.id,
            code="REAL-T2027001",
            title="真实数据测试题目",
            kind="固定题",
            status="已发布",
            teacher_name="测试教师",
            teacher_dept="网络空间安全学院",
            teacher_id="REAL-T001",
            capacity=2,
            occupied_count=0,
            reserved_count=0,
            summary="用于接口测试的真实数据库记录。",
            requirements="具备基础研究能力。",
            major_codes=dump_json([{"code": "080904K", "name": "信息安全"}]),
            review_required=False,
            published_at=NOW(),
        )
        session.add(topic)

        session.add_all(
            [
                User(
                    username="real_student",
                    display_name="测试学生",
                    role="student",
                    password_hash=hash_password("TestStudent@123"),
                    student_id=student.id,
                ),
                User(
                    username="real_admin",
                    display_name="测试管理员",
                    role="admin",
                    password_hash=hash_password("TestAdmin@123"),
                ),
            ]
        )
        session.commit()


def setup_module() -> None:
    insert_test_data()


def test_health_is_public() -> None:
    with TestClient(app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


def test_app_data_requires_login() -> None:
    with TestClient(app) as client:
        assert client.get("/api/app-data").status_code == 401


def test_auth_me_allows_guest_probe() -> None:
    with TestClient(app) as client:
        response = client.get("/api/auth/me")
        assert response.status_code == 200
        assert response.json() == {"user": None}


def test_student_login_and_data_access() -> None:
    with TestClient(app) as client:
        login = client.post("/api/auth/login", json={"username": "real_student", "password": "TestStudent@123"})
        assert login.status_code == 200
        assert login.json()["user"]["role"] == "student"
        data = client.get("/api/app-data")
        assert data.status_code == 200
        assert data.json()["batch"]["code"] == "REAL-B2027001"


def test_roles_are_enforced() -> None:
    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "real_student", "password": "TestStudent@123"})
        assert client.post("/api/admin/results/lock").status_code == 403

        client.post("/api/auth/logout")
        client.post("/api/auth/login", json={"username": "real_admin", "password": "TestAdmin@123"})
        assert client.post("/api/student/reserve", json={"topic_id": 1}).status_code == 403


def test_admin_updates_are_visible_to_student() -> None:
    with TestClient(app) as client:
        admin_login = client.post("/api/auth/login", json={"username": "real_admin", "password": "TestAdmin@123"})
        assert admin_login.status_code == 200
        admin_data = client.get("/api/app-data").json()
        admin_topic = admin_data["admin"]["topics"][0]
        assert admin_topic["summary"] == "用于接口测试的真实数据库记录。"
        assert admin_topic["requirements"] == "具备基础研究能力。"
        assert admin_topic["direction_id"] == 1
        assert admin_data["admin"]["batches"][0]["grade"] == "2027届"
        assert admin_data["admin"]["batches"][0]["release_deadline_minutes"] == 5

        original_title = admin_topic["title"]
        update = {
            "batch_id": admin_topic["batch_id"],
            "direction_id": admin_topic["direction_id"],
            "code": admin_topic["code"],
            "title": f"{original_title}（已同步）",
            "kind": admin_topic["kind"],
            "status": admin_topic["status"],
            "teacher_name": admin_topic["teacher_name"],
            "teacher_dept": admin_topic["teacher_dept"],
            "teacher_id": admin_topic["teacher_id"],
            "capacity": admin_topic["capacity"],
            "summary": admin_topic["summary"],
            "requirements": admin_topic["requirements"],
            "major_codes": [item["code"] for item in admin_topic["major_codes"]],
            "review_required": admin_topic["review_required"],
        }
        assert client.put(f"/api/admin/topics/{admin_topic['id']}", json=update).status_code == 200

        client.post("/api/auth/logout")
        student_login = client.post("/api/auth/login", json={"username": "real_student", "password": "TestStudent@123"})
        assert student_login.status_code == 200
        student_data = client.get("/api/app-data").json()
        student_topic = next(item for item in student_data["student"]["topics"] if item["id"] == admin_topic["id"])
        assert student_topic["title"] == update["title"]
        assert student_topic["summary"] == update["summary"]
        assert student_topic["requirements"] == update["requirements"]
