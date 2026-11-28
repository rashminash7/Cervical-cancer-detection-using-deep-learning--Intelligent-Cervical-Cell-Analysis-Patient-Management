"""
CerviScan AI Pro
Main Flask Application
"""

import os

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from config import Config

from database import (
    db,
    User,
    Patient,
    PatientAnalysis
)

from routes.prediction import prediction_bp


# ==========================================================
# CREATE APPLICATION
# ==========================================================

def create_app():

    app = Flask(__name__)

    # ------------------------------------------------------
    # Configuration
    # ------------------------------------------------------

    app.config.from_object(Config)

    app.secret_key = Config.SECRET_KEY


    # ------------------------------------------------------
    # Required folders
    # ------------------------------------------------------

    os.makedirs(
        os.path.join(
            app.root_path,
            "instance"
        ),
        exist_ok=True
    )

    os.makedirs(
        app.config["UPLOAD_FOLDER"],
        exist_ok=True
    )


    # ------------------------------------------------------
    # Initialize database
    # ------------------------------------------------------

    db.init_app(app)


    # ------------------------------------------------------
    # Register prediction blueprint
    # ------------------------------------------------------

    app.register_blueprint(
        prediction_bp
    )


    # ------------------------------------------------------
    # Create database tables
    # ------------------------------------------------------

    with app.app_context():

        db.create_all()


    # ======================================================
    # HOME / PORTAL SELECTION
    # ======================================================

    @app.route("/")
    def home():

        return render_template(
            "portal_login.html"
        )


    # ======================================================
    # DOCTOR LOGIN
    # ======================================================

    @app.route(
        "/login",
        methods=["GET", "POST"]
    )
    def login():

        if request.method == "POST":

            email = request.form.get(
                "email",
                ""
            ).strip().lower()

            password = request.form.get(
                "password",
                ""
            )


            if not email or not password:

                flash(
                    "Please enter your email and password.",
                    "error"
                )

                return redirect(
                    url_for("login")
                )


            user = User.query.filter_by(
                email=email
            ).first()


            if user and check_password_hash(
                user.password,
                password
            ):

                session.clear()

                session["user_id"] = user.id

                session["user_name"] = (
                    user.full_name
                )

                session["user_email"] = (
                    user.email
                )

                session["role"] = "doctor"

                session["portal_role"] = "doctor"


                return redirect(
                    url_for("dashboard")
                )


            flash(
                "Invalid email or password.",
                "error"
            )

            return redirect(
                url_for("login")
            )


        return render_template(
            "login.html"
        )


    # ======================================================
    # DOCTOR REGISTER
    # ======================================================

    @app.route(
        "/register",
        methods=["GET", "POST"]
    )
    def register():

        if request.method == "POST":

            full_name = request.form.get(
                "full_name",
                ""
            ).strip()

            email = request.form.get(
                "email",
                ""
            ).strip().lower()

            password = request.form.get(
                "password",
                ""
            )


            if (
                not full_name
                or not email
                or not password
            ):

                flash(
                    "Please fill in all required fields.",
                    "error"
                )

                return redirect(
                    url_for("register")
                )


            existing_user = User.query.filter_by(
                email=email
            ).first()


            if existing_user:

                flash(
                    "An account with this email already exists.",
                    "error"
                )

                return redirect(
                    url_for("register")
                )


            hashed_password = generate_password_hash(
                password
            )


            user = User(
                full_name=full_name,
                email=email,
                password=hashed_password
            )


            db.session.add(
                user
            )

            db.session.commit()


            flash(
                "Account created successfully. Please sign in.",
                "success"
            )


            return redirect(
                url_for("login")
            )


        return render_template(
            "register.html"
        )


    # ======================================================
    # DOCTOR DASHBOARD
    # ======================================================

    @app.route("/dashboard")
    def dashboard():

        if (
            "user_id" not in session
            or session.get("portal_role") != "doctor"
        ):

            flash(
                "Please sign in to access the doctor dashboard.",
                "error"
            )

            return redirect(
                url_for("login")
            )


        doctor_id = session.get(
            "user_id"
        )


        # --------------------------------------------------
        # Patient statistics
        # --------------------------------------------------

        patient_count = Patient.query.filter_by(
            doctor_id=doctor_id
        ).count()


        # --------------------------------------------------
        # Analysis statistics
        # --------------------------------------------------

        analysis_count = (
            PatientAnalysis.query
            .join(Patient)
            .filter(
                Patient.doctor_id == doctor_id
            )
            .count()
        )


        return render_template(
            "dashboard.html",
            patient_count=patient_count,
            analysis_count=analysis_count
        )


    # ======================================================
    # PATIENT LOGIN
    # ======================================================

    @app.route(
        "/patient-login",
        methods=["GET", "POST"]
    )
    def patient_login():

        if request.method == "POST":

            patient_id = request.form.get(
                "patient_id",
                ""
            ).strip().upper()

            phone = request.form.get(
                "phone",
                ""
            ).strip()


            # --------------------------------------------------
            # Validate
            # --------------------------------------------------

            if not patient_id or not phone:

                flash(
                    "Please enter your Patient ID and contact number.",
                    "error"
                )

                return redirect(
                    url_for("patient_login")
                )


            # --------------------------------------------------
            # Find patient
            # --------------------------------------------------

            patient = Patient.query.filter_by(
                patient_id=patient_id,
                phone=phone
            ).first()


            # --------------------------------------------------
            # Invalid login
            # --------------------------------------------------

            if not patient:

                flash(
                    "Invalid Patient ID or contact number.",
                    "error"
                )

                return redirect(
                    url_for("patient_login")
                )


            # --------------------------------------------------
            # Create patient session
            # --------------------------------------------------

            session.clear()

            session["patient_id"] = patient.id

            session["patient_code"] = (
                patient.patient_id
            )

            session["patient_name"] = (
                patient.name
            )

            session["portal_role"] = "patient"


            # --------------------------------------------------
            # Open patient dashboard
            # --------------------------------------------------

            return redirect(
                url_for("patient_dashboard")
            )


        return render_template(
            "patient_login.html"
        )


    # ======================================================
    # PATIENT DASHBOARD
    # ======================================================

    @app.route("/patient-dashboard")
    def patient_dashboard():

        # --------------------------------------------------
        # Check patient login
        # --------------------------------------------------

        if (
            "patient_id" not in session
            or session.get("portal_role") != "patient"
        ):

            flash(
                "Please sign in as a patient.",
                "error"
            )

            return redirect(
                url_for("patient_login")
            )


        # --------------------------------------------------
        # Find logged-in patient
        # --------------------------------------------------

        patient = Patient.query.filter_by(
            id=session["patient_id"]
        ).first()


        # --------------------------------------------------
        # Patient record not found
        # --------------------------------------------------

        if not patient:

            session.clear()

            flash(
                "Patient record not found.",
                "error"
            )

            return redirect(
                url_for("patient_login")
            )


        # --------------------------------------------------
        # Get patient's analyses
        # --------------------------------------------------

        analyses = (
            PatientAnalysis.query
            .filter_by(
                patient_id=patient.id
            )
            .order_by(
                PatientAnalysis.created_at.desc()
            )
            .all()
        )


        # --------------------------------------------------
        # Open patient dashboard
        # --------------------------------------------------

        return render_template(
            "patient_dashboard.html",
            patient=patient,
            analyses=analyses
        )


    # ======================================================
    # PATIENT LOGOUT
    # ======================================================

    @app.route("/patient-logout")
    def patient_logout():

        session.clear()

        return redirect(
            url_for("patient_login")
        )


    # ======================================================
    # DOCTOR LOGOUT
    # ======================================================

    @app.route("/logout")
    def logout():

        session.clear()

        return redirect(
            url_for("login")
        )


    # ======================================================
    # RETURN APPLICATION
    # ======================================================

    return app


# ==========================================================
# START APPLICATION
# ==========================================================

if __name__ == "__main__":

    app = create_app()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )