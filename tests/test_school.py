import pytest
from src import analytics
from src.db import SchoolDB
from src.seed import seed


@pytest.fixture()
def db():
    d = SchoolDB(":memory:")
    yield d
    d.close()


def test_student_crud(db):
    sid = db.add_student("Sara Ali", "F", 6, "B")
    assert db.get_student(sid)["name"] == "Sara Ali"
    assert db.update_student(sid, section="C")
    assert db.get_student(sid)["section"] == "C"
    assert len(db.list_students(grade_level=6)) == 1
    assert db.delete_student(sid) and db.get_student(sid) is None


def test_teacher_crud_and_unique_email(db):
    tid = db.add_teacher("Omar Hassan", "Mathematics", email="omar@school.example")
    assert db.get_teacher(tid)["subject"] == "Mathematics"
    with pytest.raises(Exception):
        db.add_teacher("Other", "Science", email="omar@school.example")


def test_attendance_upsert_and_grades(db):
    sid = db.add_student("Ali Noor", "M", 3)
    db.mark_attendance(sid, "2026-09-01", "absent")
    db.mark_attendance(sid, "2026-09-01", "present")  # correction, not duplicate
    db.record_grade(sid, "Mathematics", "2026-T1", 88)
    db.record_grade(sid, "Mathematics", "2026-T1", 91)
    s = analytics.summary(db)
    assert s["attendance_rate_pct"] == 100.0 and s["avg_grade"] == 91.0


def test_fees_balance_and_payment(db):
    sid = db.add_student("Huda Aziz", "F", 9)
    db.set_fee(sid, "2026-T1", 7000, 2000)
    assert db.student_balance(sid, "2026-T1") == 5000
    assert db.pay_fee(sid, "2026-T1", 5000)
    assert db.student_balance(sid, "2026-T1") == 0


def test_invalid_values_rejected(db):
    with pytest.raises(Exception):
        db.add_student("Bad Grade", "M", 99)
    sid = db.add_student("Ok Student", "F", 5)
    with pytest.raises(Exception):
        db.record_grade(sid, "Arabic", "2026-T1", 150)


def test_seed_and_analytics(db):
    seed(db, n_students=60, seed_value=1)
    s = analytics.summary(db)
    assert s["students"] == 60 and s["teachers"] == 24
    assert 0 < s["attendance_rate_pct"] <= 100
    assert s["fees_collected_sar"] <= s["fees_due_sar"]
    assert len(analytics.top_students(db, 5)) == 5
    assert len(analytics.enrollment_by_grade(db)) >= 10
