import cv2
import numpy as np


#создаем шаблон границы клетки
def create_cell_template():

    template = np.zeros((31, 31), dtype=np.float32)

    template[1:4, 3:-3] = 1
    template[-4:-1, 3:-3] = 1
    template[3:-3, 1:4] = 1
    template[3:-3, -4:-1] = 1

    return template


#уточняем координаты центра клетки
def find_cell_center(image, x, y):

    template = create_cell_template()

    #определяем область поиска вокруг клетки
    left = max(0, x - 40)
    right = min(image.shape[1], x + 41)

    top = max(0, y - 29)
    bottom = min(image.shape[0], y + 30)

    region = image[top:bottom, left:right]

    if region.shape[0] < 31 or region.shape[1] < 31:
        return None

    region = region.astype(np.float32) / 255

    #сравниваем шаблон с участками изображения
    matches = cv2.matchTemplate(
        region,
        template,
        cv2.TM_CCORR,
    )

    matches = matches / template.sum()

    #учитываем расстояние от ожидаемых координат
    rows, columns = np.indices(matches.shape)

    distances = (
        np.abs(columns + left + 15 - x)
        + np.abs(rows + top + 15 - y)
    )

    corrected_matches = matches - 0.007 * distances

    #находим наиболее подходящий участок
    _, _, _, location = cv2.minMaxLoc(corrected_matches)

    match_x = location[0]
    match_y = location[1]

    if matches[match_y, match_x] < 0.55:
        return None

    center_x = left + match_x + 15
    center_y = top + match_y + 15

    return center_x, center_y


#рассчитываем заполненность клетки
def calculate_fill_ratio(image, x, y):

    size = 9

    cell = image[
        y - size:y + size,
        x - size:x + size,
    ]

    if cell.shape != (18, 18):
        raise ValueError("Клетка выходит за границы изображения.")

    white_pixels = cv2.countNonZero(cell)
    total_pixels = cell.size

    return white_pixels / total_pixels


#распознаем ответы на вопросы
def recognize_answers(image, layout):

    if image.shape != (1900, 1500):
        raise ValueError("Неверный размер изображения анкеты.")

    results = {}

    for question_number, coordinates in layout.items():

        x = coordinates[0]
        y_coordinates = coordinates[1]

        selected = []
        uncertain = []
        ratios = []

        for number, y in enumerate(y_coordinates, start=1):

            center = find_cell_center(image, x, y)

            #если клетку не удалось найти
            if center is None:
                uncertain.append(number)
                ratios.append(None)
                continue

            center_x, center_y = center

            ratio = calculate_fill_ratio(
                image,
                center_x,
                center_y,
            )

            ratios.append(ratio)

            if ratio >= 0.08:
                selected.append(number)

            elif ratio >= 0.03:
                uncertain.append(number)

        answer = None

        if len(selected) > 1:
            status = "multiple"

        elif uncertain:
            status = "uncertain"

        elif len(selected) == 1:
            answer = selected[0]
            status = "recognized"

        else:
            status = "empty"

        results[question_number] = {
            "answer": answer,
            "status": status,
            "ratios": ratios,
        }

    return results