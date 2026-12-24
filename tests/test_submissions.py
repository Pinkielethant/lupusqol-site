from collections import Counter
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.db import IntegrityError
from pytest_django.asserts import assertContains, assertRedirects

from questions.models import (
    AnswerOption,
    Question,
    Questionnaire,
    Scale,
    Submission,
    SubmissionAnswer,
)
from questions.services import save_submission
from questions.views.questionnaire import get_questionnaire_questions

pytestmark = pytest.mark.django_db


@pytest.fixture
def questionnaire_data():
    questionnaire = Questionnaire.objects.create(
        title="LupusQoL",
        version="prototype-1",
    )
    scale = Scale.objects.create(
        questionnaire=questionnaire,
        name="Физическое здоровье",
    )

    scores = [4, 3, 2, 4, 4, 3, 3, 1]
    form_data = {}
    selected_option_ids = []

    for number, score in enumerate(scores, start=1):
        question = Question.objects.create(
            scale=scale,
            number=number,
            text=f"Тестовый вопрос № {number}",
        )
        option = AnswerOption.objects.create(
            question=question,
            label=f"Вариант на {score} баллов",
            score=score,
        )

        form_data[f"question_{question.pk}"] = str(option.pk)
        selected_option_ids.append(option.pk)

    return questionnaire, form_data, selected_option_ids


def test_valid_submission_is_saved(client, questionnaire_data):
    questionnaire, form_data, selected_option_ids = questionnaire_data

    response = client.post("/anketa/", data=form_data)
    assertRedirects(response, "/anketa/sent/")

    assert Submission.objects.count() == 1

    submission = Submission.objects.get()
    assert submission.questionnaire_id == questionnaire.pk
    assert submission.score == 75
    scale_result = submission.scale_results.get()
    assert scale_result.scale.name == "Физическое здоровье"
    assert scale_result.score == 75
    assert submission.answers.count() == 8
    assert Counter(submission.answers.values_list("option_id", flat=True)) == Counter(
        selected_option_ids
    )


def test_submission_with_missing_answer_is_not_saved(client, questionnaire_data):
    questionnaire, form_data, _ = questionnaire_data

    question = Question.objects.get(
        scale__questionnaire=questionnaire,
        number=3,
    )
    del form_data[f"question_{question.pk}"]

    response = client.post("/anketa/", data=form_data)

    assertContains(response, "Выберите вариант ответа на вопрос № 3.")
    assert Submission.objects.count() == 0
    assert SubmissionAnswer.objects.count() == 0


def test_save_submission_rolls_back_after_answer_error(questionnaire_data):
    questionnaire, _, option_ids = questionnaire_data
    first_option = AnswerOption.objects.get(pk=option_ids[0])
    second_option = AnswerOption.objects.get(pk=option_ids[1])

    original_create = SubmissionAnswer.objects.create

    def create_answer(submission, option):
        if option.pk == second_option.pk:
            raise IntegrityError("Тестовый сбой записи второго ответа")

        return original_create(submission=submission, option=option)

    with (
        patch("questions.services.SubmissionAnswer.objects.create", side_effect=create_answer),
        pytest.raises(IntegrityError),
    ):
        save_submission(questionnaire, [first_option, second_option])

    assert Submission.objects.count() == 0
    assert SubmissionAnswer.objects.count() == 0


def test_save_submission_calculates_each_scale_separately(questionnaire_data):
    questionnaire, _, option_ids = questionnaire_data

    selected_options = list(AnswerOption.objects.filter(pk__in=option_ids))

    pain_scale = Scale.objects.create(
        questionnaire=questionnaire,
        name="Боль",
    )
    pain_question = Question.objects.create(
        scale=pain_scale,
        number=9,
        text="Тестовый вопрос шкалы «Боль»",
    )
    pain_option = AnswerOption.objects.create(
        question=pain_question,
        label="Достаточно часто",
        score=2,
    )
    selected_options.append(pain_option)

    submission = save_submission(questionnaire, selected_options)

    scores_by_scale = dict(submission.scale_results.values_list("scale__name", "score"))
    assert scores_by_scale == {"Физическое здоровье": 75, "Боль": 50}


def test_repeated_submission_token_saves_one_submission(client, questionnaire_data):
    _, form_data, _ = questionnaire_data
    form_data["submission_token"] = str(uuid4())

    first_response = client.post("/anketa/", data=form_data)
    second_response = client.post("/anketa/", data=form_data)

    assertRedirects(first_response, "/anketa/sent/")
    assertRedirects(second_response, "/anketa/sent/")
    assert Submission.objects.count() == 1
    assert SubmissionAnswer.objects.count() == 8


def test_different_submission_tokens_save_two_submissions(client, questionnaire_data):
    _, form_data, _ = questionnaire_data

    first_form = form_data.copy()
    first_form["submission_token"] = str(uuid4())

    second_form = form_data.copy()
    second_form["submission_token"] = str(uuid4())

    first_response = client.post("/anketa/", data=first_form)
    second_response = client.post("/anketa/", data=second_form)

    assertRedirects(first_response, "/anketa/sent/")
    assertRedirects(second_response, "/anketa/sent/")
    assert Submission.objects.count() == 2
    assert SubmissionAnswer.objects.count() == 16


def test_patient_data_is_saved(client, questionnaire_data):
    questionnaire, form_data, _ = questionnaire_data

    form_data["patient_name"] = "Иванова Анна Петровна"
    form_data["patient_age"] = "42"
    form_data["submission_token"] = str(uuid4())

    response = client.post("/anketa/", data=form_data)

    assertRedirects(response, "/anketa/sent/")

    submission = Submission.objects.get()

    assert submission.patient_name == "Иванова Анна Петровна"
    assert submission.patient_age == 42
    assert submission.score == 75


def test_invalid_patient_age_is_rejected(client, questionnaire_data):
    questionnaire, form_data, _ = questionnaire_data

    form_data["patient_name"] = "Иванова Анна Петровна"
    form_data["patient_age"] = "-5"
    form_data["submission_token"] = str(uuid4())

    response = client.post("/anketa/", data=form_data)

    assertContains(response, "Укажите корректный возраст.")
    assert Submission.objects.count() == 0


@pytest.mark.parametrize("count", [1, 8])
def test_questions_with_options_and_scales_use_two_queries(
    questionnaire_data, django_assert_num_queries, count
):
    questionnaire, _, expected_ids = questionnaire_data
    questions = get_questionnaire_questions(questionnaire)[:count]

    with django_assert_num_queries(2):
        rows = [
            (question.number, option.question.scale.name, option.pk)
            for question in questions
            for option in question.options.all()
        ]

    assert rows == [
        (number, "Физическое здоровье", pk)
        for number, pk in enumerate(expected_ids[:count], start=1)
    ]
