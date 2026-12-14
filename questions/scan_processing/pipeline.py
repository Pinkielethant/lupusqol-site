from .preprocessing import preprocess_image
from .alignment import align_document
from .recognition import recognize_answers
from .layout import PAGE_LAYOUTS
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np


#полная обработка одной страницы
def process_page(image, page_number):

    if page_number not in PAGE_LAYOUTS:
        raise ValueError("Неизвестный номер страницы.")

    #предварительная обработка
    binary = preprocess_image(image)

    #выравнивание
    aligned = align_document(image, binary)

    #обработка выровненного изображения
    aligned_binary = preprocess_image(aligned)

    #получаем шаблон страницы
    layout = PAGE_LAYOUTS[page_number]

    #распознаем ответы
    results = recognize_answers(aligned_binary, layout)

    return results


#последовательная обработка всей анкеты
def process_questionnaire(images):

    if set(images.keys()) != {1, 2, 3, 4}:
        raise ValueError("Необходимо загрузить все четыре страницы.")

    all_results = {}

    for page_number in range(1, 5):

        image = images[page_number]

        results = process_page(image, page_number)

        all_results.update(results)

    return all_results


#параллельная обработка всей анкеты
def process_questionnaire_parallel(images):

    if set(images.keys()) != {1, 2, 3, 4}:
        raise ValueError("Необходимо загрузить все четыре страницы.")

    all_results = {}

    with ProcessPoolExecutor(max_workers=4) as executor:

        futures = []

        #распределяем страницы между процессами
        for page_number in range(1, 5):

            future = executor.submit(
                process_page,
                images[page_number],
                page_number,
            )

            futures.append(future)

        #получаем результаты обработки
        for future in futures:

            results = future.result()

            all_results.update(results)

    return all_results

#преобразуем загруженные файлы в изображения
def decode_uploaded_pages(cleaned_data):

    images = {}

    for page_number in range(1, 5):

        uploaded_file = cleaned_data[f"page{page_number}"]

        uploaded_file.seek(0)

        data = np.frombuffer(
            uploaded_file.read(),
            dtype=np.uint8,
        )

        image = cv2.imdecode(
            data,
            cv2.IMREAD_COLOR,
        )

        if image is None:
            raise ValueError(
                f"Не удалось прочитать страницу {page_number}."
            )

        images[page_number] = image

    return images