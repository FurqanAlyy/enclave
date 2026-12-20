from io import BytesIO

import pytesseract
from PIL import Image, ImageFilter, ImageOps


def extract_image(data):
    with Image.open(BytesIO(data)) as image:
        image = ImageOps.exif_transpose(image).convert('RGB')
        try:
            import cv2
        except ImportError:
            # Tesseract can binarize a grayscale image when OpenCV is unavailable.
            prepared = ImageOps.grayscale(image).filter(ImageFilter.MedianFilter(3))
        else:
            import numpy as np
            gray = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
            gray = cv2.medianBlur(gray, 3)
            prepared = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
        return pytesseract.image_to_string(prepared, config='--psm 3', timeout=120).strip()
