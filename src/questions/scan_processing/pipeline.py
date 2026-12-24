from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

from .alignment import align_document
from .layout import PAGE_LAYOUTS
from .preprocessing import preprocess_image
from .recognition import recognize_answers


def process_page(image, page_number):
    """Выровнять одну страницу и распознать клетки по её шаблону."""
    if page_number not in PAGE_LAYOUTS:
        raise ValueError("Неизвестный номер страницы.")
    binary = preprocess_image(image)
    aligned = align_document(image, binary)

    # После интерполяции при выравнивании границы требуют повторной бинаризации.
    aligned_binary = preprocess_image(aligned)
    layout = PAGE_LAYOUTS[page_number]
    results = recognize_answers(aligned_binary, layout)
    return results


def process_questionnaire(images):
    """Объединить результаты четырёх страниц по номерам вопросов."""
    if set(images.keys()) != {1, 2, 3, 4}:
        raise ValueError("Необходимо загрузить все четыре страницы.")
    all_results = {}
    for page_number in range(1, 5):
        image = images[page_number]
        results = process_page(image, page_number)
        all_results.update(results)
    return all_results


def process_questionnaire_parallel(images):
    """Обработать страницы в отдельных процессах и объединить ответы в родительском."""
    if set(images.keys()) != {1, 2, 3, 4}:
        raise ValueError("Необходимо загрузить все четыре страницы.")
    all_results = {}
    with ProcessPoolExecutor(max_workers=4) as executor:
        futures = []
        for page_number in range(1, 5):
            future = executor.submit(
                process_page,
                images[page_number],
                page_number,
            )
            futures.append(future)
        for future in futures:
            results = future.result()
            all_results.update(results)
    return all_results


def decode_uploaded_pages(cleaned_data):
    """Декодировать проверенные файлы формы в массивы BGR по номерам страниц."""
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
            raise ValueError(f"Не удалось прочитать страницу {page_number}.")
        images[page_number] = image
    return images
