import secrets
from datetime import datetime
from extensions import db


class LectureSession(db.Model):
    __tablename__ = "lecture_sessions"

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    token = db.Column(
        db.String(64), unique=True, nullable=False,
        default=lambda: secrets.token_urlsafe(16),
    )
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    expires_at = db.Column(db.DateTime, nullable=False)

    subject = db.relationship("Subject")

    def is_expired(self):
        return datetime.now() > self.expires_at