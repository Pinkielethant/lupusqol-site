import cv2


def grayscale_image(image):
    """Перевести изображение OpenCV из BGR в оттенки серого."""
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def remove_noise(image):
    """Сгладить мелкие помехи перед локальной бинаризацией."""
    return cv2.GaussianBlur(image, (5, 5), 0)


def binarize_image(image):
    """Выделить тёмные линии при неравномерном освещении страницы."""
    return cv2.adaptiveThreshold(
        image,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        31,
        10,
    )


def preprocess_image(image):
    """Подготовить бинарную маску, где печать и отметки обозначены белым."""
    if image is None:
        raise ValueError("Не удалось загрузить изображение.")
    gray = grayscale_image(image)
    blurred = remove_noise(gray)
    binary = binarize_image(blurred)
    return binary
