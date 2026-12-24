"""SQL analytics over the school database + matplotlib dashboard charts."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def summary(db):
    q = lambda sql, p=(): db.conn.execute(sql, p).fetchone()[0]
    return {
        "students": q("SELECT COUNT(*) FROM students"),
        "teachers": q("SELECT COUNT(*) FROM teachers"),
        "attendance_rate_pct": round(q(
            "SELECT 100.0*SUM(status='present')/COUNT(*) FROM attendance"), 1),
        "avg_grade": round(q("SELECT AVG(score) FROM grades"), 1),
        "fees_due_sar": q("SELECT COALESCE(SUM(amount_due),0) FROM fees"),
        "fees_collected_sar": q("SELECT COALESCE(SUM(amount_paid),0) FROM fees"),
    }


def enrollment_by_grade(db):
    return db.conn.execute(
        "SELECT grade_level, COUNT(*) n FROM students GROUP BY grade_level ORDER BY grade_level").fetchall()


def attendance_by_grade(db):
    return db.conn.execute(
        "SELECT s.grade_level, ROUND(100.0*SUM(a.status='present')/COUNT(*),1) rate "
        "FROM attendance a JOIN students s ON s.id=a.student_id "
        "GROUP BY s.grade_level ORDER BY s.grade_level").fetchall()


def avg_grade_by_subject(db):
    return db.conn.execute(
        "SELECT subject, ROUND(AVG(score),1) avg_score FROM grades GROUP BY subject "
        "ORDER BY avg_score DESC").fetchall()


def fee_collection_by_grade(db):
    return db.conn.execute(
        "SELECT s.grade_level, SUM(f.amount_due) due, SUM(f.amount_paid) paid "
        "FROM fees f JOIN students s ON s.id=f.student_id "
        "GROUP BY s.grade_level ORDER BY s.grade_level").fetchall()


def top_students(db, n=10):
    return db.conn.execute(
        "SELECT s.name, s.grade_level, ROUND(AVG(g.score),1) avg_score FROM grades g "
        "JOIN students s ON s.id=g.student_id GROUP BY s.id ORDER BY avg_score DESC LIMIT ?",
        (n,)).fetchall()


def at_risk_students(db, min_absent_rate=0.15, limit=20):
    """Students with high absence — early-warning list for the school office."""
    return db.conn.execute(
        "SELECT s.name, s.grade_level, ROUND(100.0*SUM(a.status='absent')/COUNT(*),1) absent_pct "
        "FROM attendance a JOIN students s ON s.id=a.student_id GROUP BY s.id "
        "HAVING absent_pct >= ? ORDER BY absent_pct DESC LIMIT ?",
        (min_absent_rate * 100, limit)).fetchall()


def make_charts(db, out_dir="assets"):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    paths = []
    rows = enrollment_by_grade(db)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar([r[0] for r in rows], [r[1] for r in rows], color="#2563eb")
    ax.set_xlabel("Grade level"); ax.set_ylabel("Students"); ax.set_title("Enrollment by grade level")
    ax.grid(axis="y", alpha=.3); fig.tight_layout()
    p = out / "enrollment_by_grade.png"; fig.savefig(p, dpi=150); plt.close(fig); paths.append(p)

    rows = attendance_by_grade(db)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot([r[0] for r in rows], [r[1] for r in rows], marker="o", color="#059669", lw=2)
    ax.set_xlabel("Grade level"); ax.set_ylabel("Present %"); ax.set_ylim(70, 100)
    ax.set_title("Attendance rate by grade level"); ax.grid(alpha=.3); fig.tight_layout()
    p = out / "attendance_by_grade.png"; fig.savefig(p, dpi=150); plt.close(fig); paths.append(p)

    rows = avg_grade_by_subject(db)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.barh([r[0] for r in rows][::-1], [r[1] for r in rows][::-1], color="#7c3aed")
    ax.set_xlabel("Average score / 100"); ax.set_title("Average grade by subject"); ax.grid(axis="x", alpha=.3)
    fig.tight_layout(); p = out / "avg_grade_by_subject.png"; fig.savefig(p, dpi=150); plt.close(fig); paths.append(p)

    rows = fee_collection_by_grade(db)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    x = [r[0] for r in rows]
    ax.bar(x, [r[1] for r in rows], label="Due (SAR)", color="#cbd5e1")
    ax.bar(x, [r[2] for r in rows], label="Collected (SAR)", color="#d97706")
    ax.set_xlabel("Grade level"); ax.set_ylabel("SAR"); ax.set_title("Fee collection vs due by grade")
    ax.legend(); ax.grid(axis="y", alpha=.3); fig.tight_layout()
    p = out / "fee_collection.png"; fig.savefig(p, dpi=150); plt.close(fig); paths.append(p)
    return paths
