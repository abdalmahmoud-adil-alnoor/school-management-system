"""SQLite data layer: students, teachers, attendance, grades, fees (full CRUD)."""
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS teachers(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, subject TEXT NOT NULL,
  email TEXT UNIQUE, phone TEXT, hired_on TEXT);
CREATE TABLE IF NOT EXISTS students(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, gender TEXT CHECK(gender IN ('M','F')),
  grade_level INTEGER NOT NULL CHECK(grade_level BETWEEN 1 AND 12),
  section TEXT NOT NULL DEFAULT 'A', guardian_phone TEXT, enrolled_on TEXT);
CREATE TABLE IF NOT EXISTS attendance(
  id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  date TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('present','absent','late')),
  UNIQUE(student_id, date));
CREATE TABLE IF NOT EXISTS grades(
  id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  subject TEXT NOT NULL, term TEXT NOT NULL, score REAL NOT NULL CHECK(score BETWEEN 0 AND 100),
  UNIQUE(student_id, subject, term));
CREATE TABLE IF NOT EXISTS fees(
  id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  term TEXT NOT NULL, amount_due REAL NOT NULL CHECK(amount_due >= 0),
  amount_paid REAL NOT NULL DEFAULT 0 CHECK(amount_paid >= 0), due_date TEXT,
  UNIQUE(student_id, term));
"""


class SchoolDB:
    def __init__(self, path="data/school.db"):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript(SCHEMA)

    def close(self):
        self.conn.close()

    # ---------- generic helpers ----------
    def _insert(self, table, **fields):
        cols = ",".join(fields); marks = ",".join("?" * len(fields))
        cur = self.conn.execute(f"INSERT INTO {table}({cols}) VALUES({marks})", tuple(fields.values()))
        self.conn.commit(); return cur.lastrowid

    def _update(self, table, row_id, **fields):
        if not fields:
            return False
        sets = ",".join(f"{k}=?" for k in fields)
        cur = self.conn.execute(f"UPDATE {table} SET {sets} WHERE id=?", (*fields.values(), row_id))
        self.conn.commit(); return cur.rowcount > 0

    def _delete(self, table, row_id):
        cur = self.conn.execute(f"DELETE FROM {table} WHERE id=?", (row_id,))
        self.conn.commit(); return cur.rowcount > 0

    def _get(self, table, row_id):
        r = self.conn.execute(f"SELECT * FROM {table} WHERE id=?", (row_id,)).fetchone()
        return dict(r) if r else None

    def _all(self, table, where="", params=()):
        return [dict(r) for r in self.conn.execute(f"SELECT * FROM {table} {where} ORDER BY id", params)]

    # ---------- students ----------
    def add_student(self, name, gender, grade_level, section="A", guardian_phone=None, enrolled_on=None):
        return self._insert("students", name=name, gender=gender, grade_level=grade_level,
                            section=section, guardian_phone=guardian_phone, enrolled_on=enrolled_on)
    def get_student(self, sid): return self._get("students", sid)
    def list_students(self, grade_level=None):
        return self._all("students", "WHERE grade_level=?" if grade_level else "",
                         (grade_level,) if grade_level else ())
    def update_student(self, sid, **f): return self._update("students", sid, **f)
    def delete_student(self, sid): return self._delete("students", sid)

    # ---------- teachers ----------
    def add_teacher(self, name, subject, email=None, phone=None, hired_on=None):
        return self._insert("teachers", name=name, subject=subject, email=email, phone=phone, hired_on=hired_on)
    def get_teacher(self, tid): return self._get("teachers", tid)
    def list_teachers(self): return self._all("teachers")
    def update_teacher(self, tid, **f): return self._update("teachers", tid, **f)
    def delete_teacher(self, tid): return self._delete("teachers", tid)

    # ---------- attendance / grades / fees ----------
    def mark_attendance(self, student_id, date, status):
        self.conn.execute(
            "INSERT INTO attendance(student_id,date,status) VALUES(?,?,?) "
            "ON CONFLICT(student_id,date) DO UPDATE SET status=excluded.status",
            (student_id, date, status)); self.conn.commit()

    def record_grade(self, student_id, subject, term, score):
        self.conn.execute(
            "INSERT INTO grades(student_id,subject,term,score) VALUES(?,?,?,?) "
            "ON CONFLICT(student_id,subject,term) DO UPDATE SET score=excluded.score",
            (student_id, subject, term, score)); self.conn.commit()

    def set_fee(self, student_id, term, amount_due, amount_paid=0, due_date=None):
        self.conn.execute(
            "INSERT INTO fees(student_id,term,amount_due,amount_paid,due_date) VALUES(?,?,?,?,?) "
            "ON CONFLICT(student_id,term) DO UPDATE SET amount_due=excluded.amount_due,"
            "amount_paid=excluded.amount_paid,due_date=excluded.due_date",
            (student_id, term, amount_due, amount_paid, due_date)); self.conn.commit()

    def pay_fee(self, student_id, term, amount):
        cur = self.conn.execute(
            "UPDATE fees SET amount_paid=amount_paid+? WHERE student_id=? AND term=?",
            (amount, student_id, term)); self.conn.commit(); return cur.rowcount > 0

    def student_balance(self, student_id, term):
        r = self.conn.execute("SELECT amount_due-amount_paid AS bal FROM fees WHERE student_id=? AND term=?",
                              (student_id, term)).fetchone()
        return float(r["bal"]) if r else None
