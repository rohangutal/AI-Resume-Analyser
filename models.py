from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    resumes = db.relationship(
        "ResumeAnalysis",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy=True,
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
        }


class ResumeAnalysis(db.Model):
    __tablename__ = "resumes"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    file_name = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    resume_score = db.Column(db.Integer, nullable=False, default=0)
    analysis_result = db.Column(db.JSON, nullable=False)
    ats_match_result = db.Column(db.JSON, nullable=True)
    ats_job_description = db.Column(db.Text, nullable=True)
    ats_match_date = db.Column(db.DateTime(timezone=True), nullable=True)

    user = db.relationship("User", back_populates="resumes")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "file_name": self.file_name,
            "upload_date": self.upload_date.isoformat() if self.upload_date else None,
            "resume_score": self.resume_score,
            "analysis_result": self.analysis_result,
            "ats_match_result": self.ats_match_result,
            "ats_job_description": self.ats_job_description,
            "ats_match_date": self.ats_match_date.isoformat() if self.ats_match_date else None,
        }
