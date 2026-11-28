import os
import numpy as np
from tensorflow.keras.models import load_model

from .preprocess import preprocess_image


# ==========================================================
# MODEL PATH
# ==========================================================

MODEL_PATH = r"C:\Users\user\Desktop\CerviScan-AI-Pro\ai\cerviscan_best_model.keras"


# ==========================================================
# CHECK MODEL FILE
# ==========================================================

print("MODEL PATH:")
print(MODEL_PATH)

print("MODEL EXISTS:")
print(os.path.exists(MODEL_PATH))


if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(
        "CerviScan model file was not found."
    )


# ==========================================================
# CLASS NAMES
# ==========================================================

CLASS_NAMES = [
    "Dyskeratotic",
    "Koilocytotic",
    "Metaplastic",
    "Parabasal",
    "Superficial-Intermediate"
]


# ==========================================================
# LOAD TRAINED MODEL
# ==========================================================

model = load_model(MODEL_PATH)


# ==========================================================
# PREDICTION FUNCTION
# ==========================================================

def predict_image(image_path):

    processed_image = preprocess_image(
        image_path
    )

    predictions = model.predict(
        processed_image,
        verbose=0
    )[0]

    predicted_index = int(
        np.argmax(predictions)
    )

    predicted_class = CLASS_NAMES[
        predicted_index
    ]

    confidence = float(
        predictions[predicted_index] * 100
    )

    return {
        "class": predicted_class,

        "confidence": round(
            confidence,
            2
        ),

        "probabilities": {
            CLASS_NAMES[i]: round(
                float(predictions[i] * 100),
                2
            )
            for i in range(
                len(CLASS_NAMES)
            )
        }
    }