from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime, date, time
from sqlalchemy import UniqueConstraint

db = SQLAlchemy()

class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default="active")

    examinations = db.relationship("Examination", backref = "course", cascade = "all, delete-orphan")


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    department = db.Column(db.String(100), nullable=True)
    contact = db.Column(db.String(20), nullable=True)
    is_approved = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)

    created_slots = db.relationship("Slot", backref = "examiner", foreign_keys = "Slot.examiner_id")

    assigned_examinations = db.relationship("Examination", backref = "assigned_examiner", foreign_keys = "Examination.examiner_id")

    student_bookings = db.relationship("Booking", backref = "student", foreign_keys = "Booking.student_id")


class Examination(db.Model):
    __tablename__ = "examinations"

    id = db.Column(db.Integer, primary_key = True)
    Course_id = db.Column(db.Integer, db.ForeignKey("courses.id"), nullable = False)
    examiner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable = True)
    name = db.Column(db.String(150), nullable = False)
    exam_type = db.Column(db.String(50), nullable = False)
    duration = db.Column(db.Integer, nullable = False)
    maximum_marks = db.Column(db.Integer, nullable = False)
    slot_creation_start = db.Column(db.DateTime, nullable = False)
    slot_creation_end = db.Column(db.DateTime, nullable = False)
    booking_start = db.Column(db.DateTime, nullable = False)
    booking_end = db.Column(db.DateTime, nullable = False)
    status = db.Column(db.String(20), default="active")

    rubrics = db.relationship("Rubrics", backref = "examination", cascade = "all, delete-orphan")
    slots = db.relationship("Slot", backref = "examination", cascade = "all, delete-orphan")


class Rubrics(db.Model):
    __tablename__ = "rubrics"

    id = db.Column(db.Integer, primary_key = True)
    examination_id = db.Column(db.Integer, db.ForeignKey("examinations.id"), nullable = False)
    creation_name = db.Column(db.String(100), nullable = False)
    maximum_marks = db.Column(db.Integer, nullable = False)
    weightage = db.Column(db.Float, nullable = False)
    description = db.Column(db.Text, nullable = True)

class Slot(db.Model):
    __tablename__ = "slots"

    id = db.Column(db.Integer, primary_key = True)
    examination_id = db.Column(db.Integer, db.ForeignKey("examinations.id"), nullable = False)
    examiner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable = False)
    slot_date = db.Column(db.Date, nullable = False)
    start_time = db.Column(db.Time, nullable = False)
    end_time = db.Column(db.Time, nullable = False)
    maximum_capacity = db.Column(db.Integer, nullable = False)
    available_seats = db.Column(db.Integer, nullable = False)
    status = db.Column(db.String(20), default = "Available")

    bookings = db.relationship("Booking", backref = "slot", cascade = "all, delete-orphan")


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key = True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable = False)
    slot_id = db.Column(db.Integer, db.ForeignKey("slots.id"), nullable = False)
    booking_date = db.Column(db.DateTime, default = datetime.utcnow)
    status = db.Column(db.String(20), default = "Booked")

    evaluation = db.relationship("Evaluation", backref = "booking", uselist = False, cascade = "all, delete-orphan")

class Evaluation(db.Model):
    __tablename__ = "evaluations"

    id = db.Column(db.Integer, primary_key = True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id"), nullable = False)
    examiner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable = False)
    total_marks = db.Column(db.Integer, nullable = False)
    remarks = db.Column(db.Text, nullable = True)
    is_published = db.Column(db.Boolean, default = False)
    evaluated_at = db.Column(db.DateTime, default = datetime.utcnow)

    examiner = db.relationship("User", foreign_keys = [examiner_id])
    details = db.relationship("EvaluationDetail", backref = "evaluation", cascade = "all, delete-orphan")


class EvaluationDetail(db.Model):
    __tablename__ = "evaluation_details"

    id = db.Column(db.Integer, primary_key = True)
    evaluation_id = db.Column(db.Integer, db.ForeignKey("evaluations.id"), nullable = False)
    rubrics_id = db.Column(db.Integer, db.ForeignKey("rubrics.id"), nullable = False)
    marks_obtained = db.Column(db.Integer, nullable = False)
    remarks = db.Column(db.Text, nullable = True)

    rubric = db.relationship("Rubrics", foreign_keys = [rubrics_id])

    __table_args__ = (
        UniqueConstraint("evaluation_id", "rubrics_id", name = "unique_evaluation_rubric"),
    )






