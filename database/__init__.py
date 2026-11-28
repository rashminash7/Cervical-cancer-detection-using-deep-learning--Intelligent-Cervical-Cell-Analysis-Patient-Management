from flask_sqlalchemy import SQLAlchemy
from datetime import datetime


# ==========================================================
# DATABASE
# ==========================================================

db = SQLAlchemy()


# ==========================================================
# USER MODEL
# ==========================================================

class User(db.Model):

    __tablename__ = "users"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    full_name = db.Column(
        db.String(120),
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    # ------------------------------------------------------
    # Doctor's patients
    # ------------------------------------------------------

    patients = db.relationship(
        "Patient",
        backref="doctor",
        lazy=True,
        cascade="all, delete-orphan"
    )


# ==========================================================
# PATIENT MODEL
# ==========================================================

class Patient(db.Model):

    __tablename__ = "patients"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Doctor who created this patient record
    doctor_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    patient_id = db.Column(
        db.String(50),
        unique=True,
        nullable=False
    )

    name = db.Column(
        db.String(120),
        nullable=False
    )

    age = db.Column(
        db.Integer,
        nullable=True
    )

    gender = db.Column(
        db.String(20),
        nullable=True
    )

    phone = db.Column(
        db.String(20),
        nullable=True
    )

    clinical_notes = db.Column(
        db.Text,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    # ------------------------------------------------------
    # Patient's analysis records
    # ------------------------------------------------------

    analyses = db.relationship(
        "PatientAnalysis",
        backref="patient",
        lazy=True,
        cascade="all, delete-orphan"
    )


# ==========================================================
# PATIENT ANALYSIS MODEL
# ==========================================================

class PatientAnalysis(db.Model):

    __tablename__ = "patient_analyses"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    patient_id = db.Column(
        db.Integer,
        db.ForeignKey("patients.id"),
        nullable=False
    )

    # ------------------------------------------------------
    # Image information
    # ------------------------------------------------------

    image_filename = db.Column(
        db.String(255),
        nullable=False
    )

    gradcam_filename = db.Column(
        db.String(255),
        nullable=True
    )

    # ------------------------------------------------------
    # AI classification
    # ------------------------------------------------------

    predicted_class = db.Column(
        db.String(100),
        nullable=True
    )

    confidence = db.Column(
        db.Float,
        nullable=True
    )

    # ------------------------------------------------------
    # Cell morphology
    # ------------------------------------------------------

    cell_area = db.Column(
        db.Float,
        nullable=True
    )

    perimeter = db.Column(
        db.Float,
        nullable=True
    )

    diameter = db.Column(
        db.Float,
        nullable=True
    )

    circularity = db.Column(
        db.Float,
        nullable=True
    )

    bounding_width = db.Column(
        db.Float,
        nullable=True
    )

    bounding_height = db.Column(
        db.Float,
        nullable=True
    )

    # ------------------------------------------------------
    # Timestamp
    # ------------------------------------------------------

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )