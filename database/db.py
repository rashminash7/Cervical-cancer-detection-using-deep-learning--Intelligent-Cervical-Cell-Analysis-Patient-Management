from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# ==========================================================
# DATABASE
# ==========================================================

db = SQLAlchemy()


# ==========================================================
# PATIENT MODEL
# ==========================================================

class Patient(db.Model):

    __tablename__ = "patients"

    id = db.Column(
        db.Integer,
        primary_key=True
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
    # Relationship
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
    # Uploaded / generated files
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
    # AI result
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
    # Morphology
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