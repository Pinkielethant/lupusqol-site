import cv2
import numpy as np


def find_document_contour(image):
    """Найти внешнюю четырёхугольную рамку бланка на бинарном изображении."""
    contours, _ = cv2.findContours(
        image,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE,
    )
    contours = sorted(
        contours,
        key=cv2.contourArea,
        reverse=True,
    )
    image_area = image.shape[0] * image.shape[1]
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < image_area * 0.3:
            continue
        perimeter = cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(
            contour,
            0.02 * perimeter,
            True,
        )
        if len(approx) == 4 and cv2.isContourConvex(approx):
            return approx.reshape(4, 2)
    raise ValueError("Не удалось найти рамку анкеты.")


def order_points(points):
    """Упорядочить углы по часовой стрелке от верхнего левого."""
    ordered = np.zeros((4, 2), dtype=np.float32)
    sums = points.sum(axis=1)
    differences = points[:, 0] - points[:, 1]
    ordered[0] = points[np.argmin(sums)]
    ordered[1] = points[np.argmax(differences)]
    ordered[2] = points[np.argmax(sums)]
    ordered[3] = points[np.argmin(differences)]
    return ordered


def align_document(image, binary):
    """Преобразовать рамку к размеру шаблона 1500 × 1900 пикселей."""
    points = find_document_contour(binary)
    source = order_points(points)
    width = 1500
    height = 1900
    destination = np.float32(
        [
            [0, 0],
            [width - 1, 0],
            [width - 1, height - 1],
            [0, height - 1],
        ]
    )
    matrix = cv2.getPerspectiveTransform(
        source,
        destination,
    )
    aligned = cv2.warpPerspective(
        image,
        matrix,
        (width, height),
    )
    return aligned
