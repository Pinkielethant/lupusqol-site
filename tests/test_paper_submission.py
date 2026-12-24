"""Сохранение бумажной анкеты после ручной проверки."""

from uuid import uuid4

import pytest
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.urls import reverse
from pytest_django.asserts import assertContains

from questions.models import Question, Questionnaire, Scale, Submission


@pytest.mark.django_db
def test_scan_review_requires_confirmation_and_saves_once(client, django_user_model):
    doctor = django_user_model.objects.create_user(username="reviewer")
    doctor.groups.add(Group.objects.create(name="Doctors"))
    client.force_login(doctor)
    prototype = Questionnaire.objects.create(title="LupusQoL", version="prototype-1")
    scale = Scale.objects.create(questionnaire=prototype, name="Физическое здоровье")
    for number in range(1, 9):
        Question.objects.create(scale=scale, number=number, text=f"Вопрос {number}")
    call_command("load_full_lupusqol")

    questions = Question.objects.filter(scale__questionnaire__version="full-1")
    data = {"patient_name": "Тестовый пациент", "patient_age": 35, "submission_token": str(uuid4())}
    for question in questions:
        data[f"question_{question.pk}"] = question.options.get(score=3).pk

    url = reverse("scan_confirm")
    response = client.post(url, data)
    assert "confirmed" in response.context["review_form"].errors
    assert not Submission.objects.exists()

    data["confirmed"] = "on"
    for _ in range(2):
        response = client.post(url, data)
        assert response.status_code == 302

    submission = Submission.objects.get()
    assert submission.source == Submission.Source.PAPER
    assert submission.doctor == doctor
    assert submission.answers.count() == 34
    assert submission.scale_results.filter(score=75).count() == 8
    assertContains(client.get(response.url), 'width="75%"', count=8)
