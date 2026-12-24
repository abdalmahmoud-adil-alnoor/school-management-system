"""Seed a realistic SYNTHETIC school (labelled as such; no real people).

300 students across grades 1-12, 24 teachers, 60 school days of attendance,
6 subjects x 2 terms of grades, term fees with partial payments.
Correlations are baked in (attendance <-> grades) so analytics are meaningful.
"""
import random
from datetime import date, timedelta

FIRST_M = ["Ahmed", "Mohammed", "Khalid", "Omar", "Youssef", "Ali", "Hassan", "Ibrahim", "Tariq", "Samir", "Karim", "Adil"]
FIRST_F = ["Fatima", "Mariam", "Aisha", "Nour", "Huda", "Layla", "Sara", "Rania", "Dina", "Mona", "Hala", "Reem"]
LAST = ["Alnoor", "Hassan", "Ibrahim", "Osman", "Ali", "Mahmoud", "Khalil", "Saeed", "Nasser", "Farouk", "Aziz", "Sharif"]
SUBJECTS = ["Mathematics", "Arabic", "English", "Science", "History", "Computer Science"]
TERM = "2026-T1"


def seed(db, n_students=300, seed_value=42):
    rng = random.Random(seed_value)
    for i, subject in enumerate(SUBJECTS * 4):
        name = f"{rng.choice(FIRST_M + FIRST_F)} {rng.choice(LAST)}"
        db.add_teacher(name, subject, email=f"teacher{i+1}@school.example",
                       phone=f"+9665{rng.randint(10000000, 99999999)}", hired_on="2022-09-01")
    start = date(2026, 9, 1)
    days = [start + timedelta(days=d) for d in range(84)
            if (start + timedelta(days=d)).weekday() < 5][:60]
    students, attendance, grades, fees = [], [], [], []
    for i in range(n_students):
        sid = i + 1
        gender = rng.choice("MF")
        name = f"{rng.choice(FIRST_M if gender == 'M' else FIRST_F)} {rng.choice(LAST)}"
        grade = rng.randint(1, 12)
        students.append((sid, name, gender, grade, rng.choice("ABC"),
                         f"+9665{rng.randint(10000000, 99999999)}", "2026-09-01"))
        diligence = rng.betavariate(5, 2)          # latent trait: drives attendance + grades
        for day in days:
            r = rng.random()
            status = "present" if r < 0.72 + 0.26 * diligence else ("late" if r < 0.93 else "absent")
            attendance.append((sid, day.isoformat(), status))
        ability = 45 + 50 * diligence
        for subject in SUBJECTS:
            for term in ("2026-T1", "2026-T2"):
                score = max(5, min(100, rng.gauss(ability + rng.uniform(-6, 6), 9)))
                grades.append((sid, subject, term, round(score, 1)))
        due = 4000 + 350 * grade
        paid_ratio = rng.choice([1.0, 1.0, 0.75, 0.5, 0.25, 0.0])
        fees.append((sid, TERM, due, round(due * paid_ratio, 2), "2026-10-15"))
    # bulk insert in one transaction (fast; per-row CRUD above is for the app)
    with db.conn:
        db.conn.executemany("INSERT INTO students VALUES(?,?,?,?,?,?,?)", students)
        db.conn.executemany("INSERT INTO attendance(student_id,date,status) VALUES(?,?,?)", attendance)
        db.conn.executemany("INSERT INTO grades(student_id,subject,term,score) VALUES(?,?,?,?)", grades)
        db.conn.executemany("INSERT INTO fees(student_id,term,amount_due,amount_paid,due_date) VALUES(?,?,?,?,?)", fees)
    return db
