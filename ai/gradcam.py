import os
import numpy as np
import tensorflow as tf

from tensorflow.keras.models import load_model
from PIL import Image
import cv2


# ==========================================================
# MODEL PATH
# ==========================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

MODEL_PATH = os.path.join(
    BASE_DIR,
    "ai",
    "cerviscan_best_model.keras"
)


# ==========================================================
# LOAD MODEL
# ==========================================================

model = load_model(MODEL_PATH)


# ==========================================================
# GENERATE GRAD-CAM
# ==========================================================

def generate_gradcam(image_path, output_path):

    # ------------------------------------------------------
    # Load original image
    # ------------------------------------------------------

    original = Image.open(
        image_path
    ).convert("RGB")

    original = original.resize(
        (224, 224),
        Image.Resampling.LANCZOS
    )


    # ------------------------------------------------------
    # Prepare image
    # ------------------------------------------------------

    img_array = np.array(
        original,
        dtype=np.float32
    )

    img_array = np.expand_dims(
        img_array,
        axis=0
    )

    img_array = tf.keras.applications.efficientnet.preprocess_input(
        img_array
    )


    # ------------------------------------------------------
    # Find target convolutional layer
    # ------------------------------------------------------

    target_layer = model.get_layer(
        "top_conv"
    )


    grad_model = tf.keras.models.Model(
        inputs=model.inputs,
        outputs=[
            target_layer.output,
            model.output
        ]
    )


    # ------------------------------------------------------
    # Calculate gradients
    # ------------------------------------------------------

    with tf.GradientTape() as tape:

        conv_outputs, predictions = grad_model(
            img_array
        )

        predicted_index = tf.argmax(
            predictions[0]
        )

        predicted_output = predictions[
            0,
            predicted_index
        ]


    gradients = tape.gradient(
        predicted_output,
        conv_outputs
    )


    # ------------------------------------------------------
    # Global average pooling
    # ------------------------------------------------------

    pooled_gradients = tf.reduce_mean(
        gradients,
        axis=(0, 1, 2)
    )


    conv_outputs = conv_outputs[0]


    # ------------------------------------------------------
    # Create heatmap
    # ------------------------------------------------------

    heatmap = tf.reduce_sum(
        conv_outputs * pooled_gradients,
        axis=-1
    )

    heatmap = tf.maximum(
        heatmap,
        0
    )


    # Normalize
    max_value = tf.reduce_max(
        heatmap
    )

    max_value = float(
        max_value.numpy()
    )

    if max_value > 0:

        heatmap = (
            heatmap /
            max_value
        )


    heatmap = heatmap.numpy()


    # ------------------------------------------------------
    # Convert heatmap to 0-255
    # ------------------------------------------------------

    heatmap = np.uint8(
        heatmap * 255
    )


    # ------------------------------------------------------
    # Resize heatmap
    # ------------------------------------------------------

    heatmap = cv2.resize(
        heatmap,
        (224, 224),
        interpolation=cv2.INTER_CUBIC
    )


    # ------------------------------------------------------
    # Smooth heatmap slightly
    # ------------------------------------------------------

    heatmap = cv2.GaussianBlur(
        heatmap,
        (0, 0),
        sigmaX=3
    )


    # ------------------------------------------------------
    # Normalize again after smoothing
    # ------------------------------------------------------

    heatmap = cv2.normalize(
        heatmap,
        None,
        0,
        255,
        cv2.NORM_MINMAX
    )

    heatmap = np.uint8(
        heatmap
    )


    # ------------------------------------------------------
    # Apply professional color map
    # ------------------------------------------------------

    colored_heatmap = cv2.applyColorMap(
        heatmap,
        cv2.COLORMAP_JET
    )


    colored_heatmap = cv2.cvtColor(
        colored_heatmap,
        cv2.COLOR_BGR2RGB
    )


    # ------------------------------------------------------
    # Original image as NumPy array
    # ------------------------------------------------------

    original_array = np.array(
        original
    )


    # ------------------------------------------------------
    # Create overlay
    # ------------------------------------------------------

    overlay = cv2.addWeighted(
        original_array,
        0.60,
        colored_heatmap,
        0.40,
        0
    )


    # ------------------------------------------------------
    # Highlight strongest attention regions
    # ------------------------------------------------------

    threshold = np.percentile(
        heatmap,
        85
    )

    attention_mask = (
        heatmap >= threshold
    ).astype(
        np.uint8
    ) * 255


    # ------------------------------------------------------
    # Create contour around strongest regions
    # ------------------------------------------------------

    contours, _ = cv2.findContours(
        attention_mask,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )


    # Ignore tiny regions
    filtered_contours = []

    for contour in contours:

        area = cv2.contourArea(
            contour
        )

        if area > 20:

            filtered_contours.append(
                contour
            )


    # Draw attention boundaries
    overlay_with_contours = overlay.copy()

    cv2.drawContours(
        overlay_with_contours,
        filtered_contours,
        -1,
        (255, 255, 255),
        1
    )


    # ------------------------------------------------------
    # Output paths
    # ------------------------------------------------------

    output_directory = os.path.dirname(
        output_path
    )

    os.makedirs(
        output_directory,
        exist_ok=True
    )


    filename = os.path.basename(
        output_path
    )

    name, _ = os.path.splitext(
        filename
    )


    heatmap_path = os.path.join(
        output_directory,
        name + "_heatmap.jpg"
    )

    overlay_path = os.path.join(
        output_directory,
        name + "_overlay.jpg"
    )


    # ------------------------------------------------------
    # Save sharp heatmap
    # ------------------------------------------------------

    Image.fromarray(
        colored_heatmap
    ).save(
        heatmap_path,
        quality=95
    )


    # ------------------------------------------------------
    # Save overlay
    # ------------------------------------------------------

    Image.fromarray(
        overlay_with_contours
    ).save(
        overlay_path,
        quality=95
    )


    # ------------------------------------------------------
    # Save main Grad-CAM output
    # ------------------------------------------------------

    Image.fromarray(
        overlay_with_contours
    ).save(
        output_path,
        quality=95
    )


    # ------------------------------------------------------
    # Return all generated files
    # ------------------------------------------------------

    return {
        "overlay": output_path,
        "heatmap": heatmap_path,
        "original": image_path
    }