import os

# Configuration class to store all application settings
class Config:

    # Secret key used for session management and security
    SECRET_KEY = "cerviscan_ai_secret_key"

    # Get the absolute path of the project directory
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))

    # SQLite database location
    # Database file will be created inside the instance folder
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(
        BASE_DIR, "instance", "cerviscan.db"
    )

    # Disable unnecessary SQLAlchemy modification tracking
    # This improves performance and avoids warning messages
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Folder where uploaded Pap smear images will be stored
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")

    # Path to the trained AI model
    # Flask will load this model to predict cervical cell classes
    MODEL_PATH = os.path.join(BASE_DIR, "ai", "cerviscan_best_model.keras")