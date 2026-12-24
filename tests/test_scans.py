"""Проверки на искусственных отметках без данных пациентов."""

import numpy as np
import pytest

from questions.scan_processing.layout import PAGE_LAYOUTS
from questions.scan_processing.pipeline import process_questionnaire, process_questionnaire_parallel
from questions.scan_processing.recognition import create_cell_template, recognize_answers


def test_page_layouts_cover_each_question_once():
    questions = [key for layout in PAGE_LAYOUTS.values() for key in layout]
    assert sorted(questions) == list(range(1, 35))


@pytest.mark.parametrize("process", [process_questionnaire, process_questionnaire_parallel])
def test_incomplete_upload_is_rejected(process):
    with pytest.raises(ValueError, match="четыре страницы"):
        process({1: None, 2: None, 4: None})


@pytest.mark.parametrize(
    ("marks", "status", "answer"),
    [
        ((0, 0), "empty", None),
        ((0, 7), "recognized", 2),
        ((7, 7), "multiple", None),
        ((4, 0), "uncertain", None),
        ((7, 4), "uncertain", None),
    ],
)
def test_recognition_requires_one_unambiguous_mark(marks, status, answer):
    image = np.zeros((1900, 1500), dtype=np.uint8)
    centers = [100, 150]
    for y, side in zip(centers, marks, strict=True):
        image[y - 15 : y + 16, 85:116] = create_cell_template() * 255
        image[y : y + side, 100 : 100 + side] = 255
    result = recognize_answers(image, {1: (100, centers)})[1]
    assert result["status"] == status
    assert result["answer"] == answer
