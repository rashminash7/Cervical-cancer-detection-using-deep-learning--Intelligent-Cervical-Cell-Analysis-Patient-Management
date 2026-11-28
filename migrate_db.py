"""
CerviScan AI Pro
Database Migration
Adds doctor_id to existing patients table
without deleting existing data.
"""

from sqlalchemy import text

from app import create_app
from database import db


# ==========================================================
# CREATE APPLICATION
# ==========================================================

app = create_app()


# ==========================================================
# MIGRATE DATABASE
# ==========================================================

with app.app_context():

    print("\nStarting database migration...\n")

    # ------------------------------------------------------
    # Check existing columns
    # ------------------------------------------------------

    result = db.session.execute(
        text("PRAGMA table_info(patients)")
    )

    columns = [
        row[1]
        for row in result
    ]

    # ------------------------------------------------------
    # Add doctor_id if it does not exist
    # ------------------------------------------------------

    if "doctor_id" not in columns:

        print("Adding doctor_id column...")

        db.session.execute(
            text(
                """
                ALTER TABLE patients
                ADD COLUMN doctor_id INTEGER
                """
            )
        )

        db.session.commit()

        print("doctor_id column added successfully.")

    else:

        print("doctor_id column already exists.")


    # ------------------------------------------------------
    # Find an existing doctor/user
    # ------------------------------------------------------

    result = db.session.execute(
        text(
            """
            SELECT id
            FROM users
            ORDER BY id
            LIMIT 1
            """
        )
    )

    first_user = result.fetchone()


    # ------------------------------------------------------
    # Assign existing patients to the existing user
    # ------------------------------------------------------

    if first_user:

        doctor_id = first_user[0]

        print(
            f"Assigning existing patients to user ID {doctor_id}..."
        )

        db.session.execute(
            text(
                """
                UPDATE patients
                SET doctor_id = :doctor_id
                WHERE doctor_id IS NULL
                """
            ),
            {
                "doctor_id": doctor_id
            }
        )

        db.session.commit()

        print(
            "Existing patient records preserved successfully."
        )

    else:

        print(
            "No users found. Existing patients will remain "
            "without a doctor until a user is created."
        )


    # ------------------------------------------------------
    # Verify migration
    # ------------------------------------------------------

    result = db.session.execute(
        text("PRAGMA table_info(patients)")
    )

    final_columns = [
        row[1]
        for row in result
    ]

    print("\nCurrent patients table columns:")

    for column in final_columns:

        print(
            f"  ✓ {column}"
        )


    print("\n========================================")
    print("DATABASE MIGRATION COMPLETED")
    print("========================================\n")