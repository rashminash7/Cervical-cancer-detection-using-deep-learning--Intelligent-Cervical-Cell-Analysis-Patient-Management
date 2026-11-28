from tensorflow.keras.preprocessing import image
from tensorflow.keras.applications.efficientnet import preprocess_input
import numpy as np


IMG_SIZE = (224, 224)


def preprocess_image(image_path):
    """
    Prepare a Pap smear image for CerviScan AI prediction.
    """

    img = image.load_img(
        image_path,
        target_size=IMG_SIZE
    )

    img_array = image.img_to_array(img)

    img_array = np.expand_dims(
        img_array,
        axis=0
    )

    img_array = preprocess_input(img_array)

    return img_array