import os

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app,
    session,
    send_from_directory
)

from werkzeug.utils import secure_filename

from database import (
    db,
    Patient,
    PatientAnalysis
)

from ai.predict import predict_image
from ai.gradcam import generate_gradcam
from ai.morphology import analyze_cell


# ==========================================================
# BLUEPRINT
# ==========================================================

prediction_bp = Blueprint(
    "prediction",
    __name__,
    url_prefix="/prediction"
)


# ==========================================================
# ALLOWED IMAGE EXTENSIONS
# ==========================================================

ALLOWED_EXTENSIONS = {
    "jpg",
    "jpeg",
    "png",
    "bmp"
}


def allowed_file(filename):

    return (
        "." in filename
        and
        filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


# ==========================================================
# NEW ANALYSIS / PATIENT INFORMATION
# ==========================================================

@prediction_bp.route(
    "/new-analysis",
    methods=["GET", "POST"]
)
def new_analysis():

    # ------------------------------------------------------
    # Authentication
    # ------------------------------------------------------

    if "user_id" not in session:

        flash(
            "Please sign in before starting a new analysis.",
            "error"
        )

        return redirect(
            url_for("login")
        )


    # ------------------------------------------------------
    # GET
    # ------------------------------------------------------

    if request.method == "GET":

        return render_template(
            "patient.html"
        )


    # ------------------------------------------------------
    # GET PATIENT INFORMATION
    # ------------------------------------------------------

    name = request.form.get(
        "name",
        ""
    ).strip()

    age = request.form.get(
        "age",
        ""
    ).strip()

    gender = request.form.get(
        "gender",
        ""
    ).strip()

    phone = request.form.get(
        "phone",
        ""
    ).strip()

    clinical_notes = request.form.get(
        "clinical_notes",
        ""
    ).strip()


    # ------------------------------------------------------
    # VALIDATE NAME
    # ------------------------------------------------------

    if not name:

        flash(
            "Please enter the patient name.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.new_analysis"
            )
        )


    # ------------------------------------------------------
    # VALIDATE AGE
    # ------------------------------------------------------

    patient_age = None

    if age:

        try:

            patient_age = int(age)

            if patient_age < 1 or patient_age > 120:

                raise ValueError

        except ValueError:

            flash(
                "Please enter a valid patient age.",
                "error"
            )

            return redirect(
                url_for(
                    "prediction.new_analysis"
                )
            )


    # ------------------------------------------------------
    # CURRENT DOCTOR
    # ------------------------------------------------------

    doctor_id = session.get(
        "user_id"
    )


    if not doctor_id:

        flash(
            "Doctor session expired. Please sign in again.",
            "error"
        )

        return redirect(
            url_for("login")
        )


    # ------------------------------------------------------
    # GENERATE PATIENT ID
    # ------------------------------------------------------

    last_patient = (
        Patient.query
        .order_by(
            Patient.id.desc()
        )
        .first()
    )


    if last_patient:

        next_number = (
            last_patient.id + 1
        )

    else:

        next_number = 1


    patient_code = (
        f"CS-{next_number:05d}"
    )


    # ------------------------------------------------------
    # CREATE PATIENT
    # ------------------------------------------------------

    try:

        patient = Patient(

            doctor_id=doctor_id,

            patient_id=patient_code,

            name=name,

            age=patient_age,

            gender=(
                gender
                if gender
                else None
            ),

            phone=(
                phone
                if phone
                else None
            ),

            clinical_notes=(
                clinical_notes
                if clinical_notes
                else None
            )
        )


        db.session.add(
            patient
        )

        db.session.commit()


    except Exception as error:

        db.session.rollback()

        print(
            "PATIENT DATABASE ERROR:",
            error
        )

        flash(
            "Unable to save patient information.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.new_analysis"
            )
        )


    # ------------------------------------------------------
    # STORE CURRENT PATIENT
    # ------------------------------------------------------

    session["current_patient_id"] = (
        patient.id
    )

    session["current_patient_code"] = (
        patient.patient_id
    )

    session["current_patient_name"] = (
        patient.name
    )


    # ------------------------------------------------------
    # REMOVE OLD ANALYSIS
    # ------------------------------------------------------

    session.pop(
        "analysis",
        None
    )


    # ------------------------------------------------------
    # CONTINUE TO IMAGE UPLOAD
    # ------------------------------------------------------

    return redirect(
        url_for(
            "prediction.upload_scan"
        )
    )


# ==========================================================
# SERVE UPLOADED IMAGES + GRAD-CAM
# ==========================================================

@prediction_bp.route(
    "/image/<path:filename>"
)
def uploaded_image(filename):

    upload_folder = current_app.config[
        "UPLOAD_FOLDER"
    ]

    return send_from_directory(
        upload_folder,
        filename
    )


# ==========================================================
# UPLOAD SCAN
# ==========================================================

@prediction_bp.route(
    "/upload",
    methods=["GET", "POST"]
)
def upload_scan():

    # ------------------------------------------------------
    # Authentication
    # ------------------------------------------------------

    if "user_id" not in session:

        flash(
            "Please sign in before starting an analysis.",
            "error"
        )

        return redirect(
            url_for("login")
        )


    # ------------------------------------------------------
    # GET
    # ------------------------------------------------------

    if request.method == "GET":

        if "current_patient_id" not in session:

            flash(
                "Please enter patient information first.",
                "error"
            )

            return redirect(
                url_for(
                    "prediction.new_analysis"
                )
            )


        return render_template(
            "upload.html"
        )


    # ------------------------------------------------------
    # CURRENT PATIENT
    # ------------------------------------------------------

    patient_id = session.get(
        "current_patient_id"
    )

    doctor_id = session.get(
        "user_id"
    )


    if not patient_id:

        flash(
            "Please enter patient information first.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.new_analysis"
            )
        )


    # ------------------------------------------------------
    # ONLY ALLOW CURRENT DOCTOR'S PATIENT
    # ------------------------------------------------------

    patient = Patient.query.filter_by(
        id=patient_id,
        doctor_id=doctor_id
    ).first()


    if not patient:

        session.pop(
            "current_patient_id",
            None
        )

        session.pop(
            "current_patient_code",
            None
        )

        session.pop(
            "current_patient_name",
            None
        )

        flash(
            "Patient record could not be found.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.new_analysis"
            )
        )


    # ------------------------------------------------------
    # GET UPLOADED FILE
    # ------------------------------------------------------

    uploaded_file = request.files.get(
        "image"
    )


    if uploaded_file is None:

        flash(
            "Please select an image.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.upload_scan"
            )
        )


    if uploaded_file.filename == "":

        flash(
            "Please select an image.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.upload_scan"
            )
        )


    # ------------------------------------------------------
    # CHECK EXTENSION
    # ------------------------------------------------------

    if not allowed_file(
        uploaded_file.filename
    ):

        flash(
            "Please upload a JPG, JPEG, PNG, or BMP image.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.upload_scan"
            )
        )


    # ------------------------------------------------------
    # UPLOAD FOLDER
    # ------------------------------------------------------

    upload_folder = current_app.config[
        "UPLOAD_FOLDER"
    ]

    os.makedirs(
        upload_folder,
        exist_ok=True
    )


    # ------------------------------------------------------
    # SAVE IMAGE
    # ------------------------------------------------------

    filename = secure_filename(
        uploaded_file.filename
    )


    # Prevent accidental overwrite of same filename
    base_name, extension = os.path.splitext(
        filename
    )

    filename = (
        f"{base_name}_{patient.id}_{int(__import__('time').time())}"
        f"{extension}"
    )


    image_path = os.path.join(
        upload_folder,
        filename
    )


    uploaded_file.save(
        image_path
    )


    # ======================================================
    # AI ANALYSIS
    # ======================================================

    try:

        # --------------------------------------------------
        # AI classification
        # --------------------------------------------------

        result = predict_image(
            image_path
        )


        # --------------------------------------------------
        # Cell morphology
        # --------------------------------------------------

        morphology = analyze_cell(
            image_path
        )


        # --------------------------------------------------
        # Grad-CAM
        # --------------------------------------------------

        gradcam_filename = (
            "gradcam_" + filename
        )


        gradcam_path = os.path.join(
            upload_folder,
            gradcam_filename
        )


        generate_gradcam(
            image_path,
            gradcam_path
        )


    except Exception as error:

        print(
            "AI ANALYSIS ERROR:",
            error
        )

        flash(
            "AI analysis failed. Please check the model and image.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.upload_scan"
            )
        )


    # ======================================================
    # MORPHOLOGY VALUES
    # ======================================================

    cell_area = morphology.get(
        "cell_area"
    )

    perimeter = morphology.get(
        "perimeter"
    )

    diameter = morphology.get(
        "diameter"
    )

    circularity = morphology.get(
        "circularity"
    )

    bounding_width = morphology.get(
        "bounding_width"
    )

    bounding_height = morphology.get(
        "bounding_height"
    )


    # ======================================================
    # SAVE ANALYSIS TO DATABASE
    # ======================================================

    try:

        confidence = float(
            result.get(
                "confidence",
                0
            )
        )


        analysis_record = PatientAnalysis(

            patient_id=patient.id,

            image_filename=filename,

            gradcam_filename=gradcam_filename,

            predicted_class=result.get(
                "class"
            ),

            confidence=confidence,

            cell_area=cell_area,

            perimeter=perimeter,

            diameter=diameter,

            circularity=circularity,

            bounding_width=bounding_width,

            bounding_height=bounding_height
        )


        db.session.add(
            analysis_record
        )

        db.session.commit()


    except Exception as error:

        db.session.rollback()

        print(
            "DATABASE ANALYSIS ERROR:",
            error
        )

        flash(
            "Analysis completed but could not be saved to patient history.",
            "error"
        )


    # ======================================================
    # STORE CURRENT ANALYSIS
    # ======================================================

    session["analysis"] = {

        "result": result,

        "image_filename": filename,

        "gradcam_filename": gradcam_filename,

        "morphology": morphology,

        "patient_id": patient.id,

        "patient_code": patient.patient_id,

        "patient_name": patient.name,

        "patient_age": patient.age,

        "patient_gender": patient.gender
    }


    # ------------------------------------------------------
    # OPEN ANALYSIS CENTER
    # ------------------------------------------------------

    return redirect(
        url_for(
            "prediction.analysis"
        )
    )


# ==========================================================
# PATIENT HISTORY
# ==========================================================

@prediction_bp.route(
    "/history"
)
def history():

    # ------------------------------------------------------
    # Authentication
    # ------------------------------------------------------

    if "user_id" not in session:

        flash(
            "Please sign in to view patient history.",
            "error"
        )

        return redirect(
            url_for("login")
        )


    doctor_id = session.get(
        "user_id"
    )


    # ------------------------------------------------------
    # Get only this doctor's patients
    # ------------------------------------------------------

    patients = (
        Patient.query
        .filter_by(
            doctor_id=doctor_id
        )
        .order_by(
            Patient.created_at.desc()
        )
        .all()
    )


    # ------------------------------------------------------
    # Render history
    # ------------------------------------------------------

    return render_template(
        "history.html",
        patients=patients
    )


# ==========================================================
# PATIENT HISTORY / CASE DETAILS
# ==========================================================

@prediction_bp.route(
    "/history/<int:patient_id>"
)
def patient_history(patient_id):

    # ------------------------------------------------------
    # Authentication
    # ------------------------------------------------------

    if "user_id" not in session:

        flash(
            "Please sign in to view patient history.",
            "error"
        )

        return redirect(
            url_for("login")
        )


    doctor_id = session.get(
        "user_id"
    )


    # ------------------------------------------------------
    # Get patient belonging to current doctor
    # ------------------------------------------------------

    patient = Patient.query.filter_by(
        id=patient_id,
        doctor_id=doctor_id
    ).first()


    if not patient:

        flash(
            "Patient record not found.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.history"
            )
        )


    # ------------------------------------------------------
    # Patient analyses
    # ------------------------------------------------------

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


    return render_template(
        "patient_history.html",
        patient=patient,
        analyses=analyses
    )
# ==========================================================
# ANALYSIS CENTER
# ==========================================================

@prediction_bp.route(
    "/analysis"
)
def analysis():

    analysis_data = session.get(
        "analysis"
    )


    if not analysis_data:

        flash(
            "Please start a new patient analysis first.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.new_analysis"
            )
        )


    return render_template(

        "analysis.html",

        result=analysis_data[
            "result"
        ],

        image_filename=analysis_data[
            "image_filename"
        ],

        gradcam_filename=analysis_data[
            "gradcam_filename"
        ],

        morphology=analysis_data[
            "morphology"
        ],

        patient_name=analysis_data[
            "patient_name"
        ],

        patient_code=analysis_data[
            "patient_code"
        ],

        patient_age=analysis_data.get(
            "patient_age"
        ),

        patient_gender=analysis_data.get(
            "patient_gender"
        )
    )


# ==========================================================
# CELL MORPHOLOGY
# ==========================================================

@prediction_bp.route(
    "/cell-analysis"
)
def cell_analysis():

    analysis_data = session.get(
        "analysis"
    )


    if not analysis_data:

        flash(
            "Please start a new patient analysis first.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.new_analysis"
            )
        )


    return render_template(

        "cell_analysis.html",

        result=analysis_data[
            "result"
        ],

        image_filename=analysis_data[
            "image_filename"
        ],

        gradcam_filename=analysis_data[
            "gradcam_filename"
        ],

        morphology=analysis_data[
            "morphology"
        ],

        patient_name=analysis_data[
            "patient_name"
        ],

        patient_code=analysis_data[
            "patient_code"
        ],

        patient_age=analysis_data.get(
            "patient_age"
        ),

        patient_gender=analysis_data.get(
            "patient_gender"
        )
    )


# ==========================================================
# AI EXPLAINABILITY
# ==========================================================

@prediction_bp.route(
    "/explainability"
)
def explainability():

    analysis_data = session.get(
        "analysis"
    )


    if not analysis_data:

        flash(
            "Please start a new patient analysis first.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.new_analysis"
            )
        )


    return render_template(

        "explainability.html",

        result=analysis_data[
            "result"
        ],

        image_filename=analysis_data[
            "image_filename"
        ],

        gradcam_filename=analysis_data[
            "gradcam_filename"
        ],

        patient_name=analysis_data[
            "patient_name"
        ],

        patient_code=analysis_data[
            "patient_code"
        ],

        patient_age=analysis_data.get(
            "patient_age"
        ),

        patient_gender=analysis_data.get(
            "patient_gender"
        )
    )


# ==========================================================
# CLASSIFICATION
# ==========================================================

@prediction_bp.route(
    "/classification"
)
def classification():

    analysis_data = session.get(
        "analysis"
    )


    if not analysis_data:

        flash(
            "Please start a new patient analysis first.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.new_analysis"
            )
        )


    return render_template(

        "classification.html",

        result=analysis_data[
            "result"
        ],

        image_filename=analysis_data[
            "image_filename"
        ],

        gradcam_filename=analysis_data[
            "gradcam_filename"
        ],

        patient_name=analysis_data[
            "patient_name"
        ],

        patient_code=analysis_data[
            "patient_code"
        ],

        patient_age=analysis_data.get(
            "patient_age"
        ),

        patient_gender=analysis_data.get(
            "patient_gender"
        )
    )


# ==========================================================
# CLINICAL REPORT
# ==========================================================

@prediction_bp.route(
    "/report"
)
def report():

    analysis_data = session.get(
        "analysis"
    )


    if not analysis_data:

        flash(
            "Please start a new patient analysis first.",
            "error"
        )

        return redirect(
            url_for(
                "prediction.new_analysis"
            )
        )


    return render_template(

        "report.html",

        result=analysis_data[
            "result"
        ],

        image_filename=analysis_data[
            "image_filename"
        ],

        gradcam_filename=analysis_data[
            "gradcam_filename"
        ],

        morphology=analysis_data[
            "morphology"
        ],

        patient_name=analysis_data[
            "patient_name"
        ],

        patient_code=analysis_data[
            "patient_code"
        ],

        patient_age=analysis_data.get(
            "patient_age"
        ),

        patient_gender=analysis_data.get(
            "patient_gender"
        )
    )