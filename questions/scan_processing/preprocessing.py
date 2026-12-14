import cv2


#переводим изображение в оттенки серого
def grayscale_image(image):
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


#убираем мелкие шумы изображения
def remove_noise(image):
    return cv2.GaussianBlur(image, (5, 5), 0)


#преобразуем изображение в черно-белое
def binarize_image(image):
    return cv2.adaptiveThreshold(
        image,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        31,
        10,
    )


#последовательная обработка изображения
def preprocess_image(image):
    if image is None:
        raise ValueError("Не удалось загрузить изображение.")

    gray = grayscale_image(image)
    blurred = remove_noise(gray)
    binary = binarize_image(blurred)

    return binary