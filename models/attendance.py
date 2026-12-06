from datetime import datetime
from extensions import db


class Attendance(db.Model):
    __tablename__ = "attendance"
    __table_args__ = (
        db.UniqueConstraint("lecture_id", "student_id", name="uq_lecture_student"),
    )

    id = db.Column(db.Integer, primary_key=True)
    lecture_id = db.Column(db.Integer, db.ForeignKey("lecture_sessions.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    marked_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    lecture = db.relationship("LectureSession")
    student = db.relationship("Student")