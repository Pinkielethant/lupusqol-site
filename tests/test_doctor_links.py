from uuid import uuid4

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from pytest_django.asserts import assertContains, assertRedirects

from questions.models import AnswerOption, DoctorLink, Question, Questionnaire, Scale, Submission

pytestmark = pytest.mark.django_db


def test_guest_can_open_doctor_questionnaire(client):

    questionnaire = Questionnaire.objects.create(
        title="LupusQoL",
        version="prototype-1",
    )
    scale = Scale.objects.create(
        questionnaire=questionnaire,
        name="Физическое здоровье",
    )
    question = Question.objects.create(
        scale=scale,
        number=1,
        text="Тестовый вопрос для ссылки врача",
    )
    AnswerOption.objects.create(
        question=question,
        label="Никогда",
        score=4,
    )

    doctor = get_user_model().objects.create_user(username="link_doctor")
    doctors = Group.objects.create(name="Doctors")
    doctor.groups.add(doctors)

    link = DoctorLink.objects.create(
        doctor=doctor,
        questionnaire=questionnaire,
    )
    response = client.get(f"/anketa/doctor/{link.token}/")
    assertContains(response, question.text)


def test_unknown_doctor_link_returns_404(client):
    token = uuid4()
    response = client.get(f"/anketa/doctor/{token}/")

    assert response.status_code == 404


def test_guest_submission_is_assigned_to_link_doctor(client):

    questionnaire = Questionnaire.objects.create(
        title="LupusQoL",
        version="prototype-1",
    )
    scale = Scale.objects.create(
        questionnaire=questionnaire,
        name="Физическое здоровье",
    )
    question = Question.objects.create(
        scale=scale,
        number=1,
        text="Тестовый вопрос для отправки по ссылке",
    )
    option = AnswerOption.objects.create(
        question=question,
        label="Никогда",
        score=4,
    )

    doctor = get_user_model().objects.create_user(username="link_doctor")
    doctors = Group.objects.create(name="Doctors")
    doctor.groups.add(doctors)

    link = DoctorLink.objects.create(
        doctor=doctor,
        questionnaire=questionnaire,
    )

    response = client.post(
        f"/anketa/doctor/{link.token}/",
        data={f"question_{question.pk}": str(option.pk)},
    )

    assertRedirects(response, "/anketa/sent/")

    submission = Submission.objects.get()
    assert submission.doctor_id == doctor.pk
    assert submission.questionnaire_id == questionnaire.pk
    assert submission.answers.get().option_id == option.pk


def test_dashboard_lists_only_current_doctor_submissions(client):
    doctors = Group.objects.create(name="Doctors")
    user_model = get_user_model()

    first_doctor = user_model.objects.create_user(username="first_doctor")
    second_doctor = user_model.objects.create_user(username="second_doctor")
    first_doctor.groups.add(doctors)
    second_doctor.groups.add(doctors)

    questionnaire = Questionnaire.objects.create(
        title="LupusQoL",
        version="prototype-1",
    )
    own_submission = Submission.objects.create(
        questionnaire=questionnaire,
        doctor=first_doctor,
        score=75,
    )
    Submission.objects.create(
        questionnaire=questionnaire,
        doctor=second_doctor,
        score=25,
    )
    Submission.objects.create(
        questionnaire=questionnaire,
        score=50,
    )

    client.force_login(first_doctor)
    response = client.get("/doctor/")

    submissions = response.context["submissions"]

    assert response.status_code == 200
    assert submissions.count() == 1
    assert submissions[0] == own_submission
    assert submissions[0].doctor == first_doctor
    assert submissions[0].score == 75


def test_dashboard_shows_same_questionnaire_link_after_login_again(client):
    doctors = Group.objects.create(name="Doctors")
    doctor = get_user_model().objects.create_user(username="link_owner")
    doctor.groups.add(doctors)

    questionnaire = Questionnaire.objects.create(
        title="LupusQoL",
        version="prototype-1",
    )

    client.force_login(doctor)
    first_response = client.get("/doctor/")

    links = DoctorLink.objects.filter(
        doctor=doctor,
        questionnaire=questionnaire,
    )
    assert links.count() == 1
    link = links.get()
    patient_url = f"/anketa/doctor/{link.token}/"
    assertContains(first_response, patient_url)

    client.logout()
    client.force_login(doctor)
    second_response = client.get("/doctor/")

    assertContains(second_response, patient_url)
    assert links.count() == 1
