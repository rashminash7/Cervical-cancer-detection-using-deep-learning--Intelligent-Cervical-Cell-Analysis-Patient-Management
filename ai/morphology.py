import cv2
import numpy as np
from PIL import Image


def analyze_cell(image_path):
    """
    Extract image-derived morphology measurements.

    These measurements are computer-vision estimates from
    the uploaded image and are not clinical measurements.
    """

    image = cv2.imread(image_path)

    if image is None:
        raise ValueError("Unable to read the uploaded image.")

    # ------------------------------------------------------
    # Resize for consistent analysis
    # ------------------------------------------------------

    image = cv2.resize(
        image,
        (224, 224)
    )

    gray = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY
    )

    # ------------------------------------------------------
    # Smooth image
    # ------------------------------------------------------

    blurred = cv2.GaussianBlur(
        gray,
        (5, 5),
        0
    )

    # ------------------------------------------------------
    # Create foreground mask
    # ------------------------------------------------------

    _, mask = cv2.threshold(
        blurred,
        0,
        255,
        cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )

    # ------------------------------------------------------
    # Clean mask
    # ------------------------------------------------------

    kernel = np.ones(
        (3, 3),
        np.uint8
    )

    mask = cv2.morphologyEx(
        mask,
        cv2.MORPH_OPEN,
        kernel
    )

    mask = cv2.morphologyEx(
        mask,
        cv2.MORPH_CLOSE,
        kernel
    )

    # ------------------------------------------------------
    # Find contours
    # ------------------------------------------------------

    contours, _ = cv2.findContours(
        mask,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    # Ignore extremely small regions
    contours = [
        contour
        for contour in contours
        if cv2.contourArea(contour) >= 50
    ]

    if not contours:

        return {
            "status": "Insufficient image segmentation",
            "cell_area": None,
            "perimeter": None,
            "diameter": None,
            "circularity": None,
            "bounding_width": None,
            "bounding_height": None
        }

    # ------------------------------------------------------
    # Select largest meaningful region
    # ------------------------------------------------------

    largest_contour = max(
        contours,
        key=cv2.contourArea
    )

    area = cv2.contourArea(
        largest_contour
    )

    perimeter = cv2.arcLength(
        largest_contour,
        True
    )

    # ------------------------------------------------------
    # Equivalent diameter
    # ------------------------------------------------------

    diameter = np.sqrt(
        (4 * area) / np.pi
    )

    # ------------------------------------------------------
    # Circularity
    # ------------------------------------------------------

    if perimeter > 0:

        circularity = (
            4 * np.pi * area
        ) / (
            perimeter * perimeter
        )

    else:

        circularity = 0


    # ------------------------------------------------------
    # Bounding dimensions
    # ------------------------------------------------------

    x, y, width, height = cv2.boundingRect(
        largest_contour
    )


    # ------------------------------------------------------
    # Image coverage
    # ------------------------------------------------------

    image_area = 224 * 224

    coverage = (
        area / image_area
    ) * 100


    # ------------------------------------------------------
    # Return measurements
    # ------------------------------------------------------

    return {

        "status": "Image-derived estimate",

        "cell_area":
            round(float(area), 2),

        "perimeter":
            round(float(perimeter), 2),

        "diameter":
            round(float(diameter), 2),

        "circularity":
            round(float(circularity), 3),

        "bounding_width":
            int(width),

        "bounding_height":
            int(height),

        "image_coverage":
            round(float(coverage), 2)
    }