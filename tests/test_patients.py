import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from pytest_django.asserts import assertContains, assertNotContains, assertRedirects

from questions.models import Patient, Questionnaire, Submission

pytestmark = pytest.mark.django_db


@pytest.fixture
def doctor_submission(client):
    doctor = get_user_model().objects.create_user(username="patient_doctor")

    doctors, created = Group.objects.get_or_create(name="Doctors")
    doctor.groups.add(doctors)

    questionnaire = Questionnaire.objects.create(
        title="LupusQoL",
        version="prototype-1",
    )

    submission = Submission.objects.create(
        questionnaire=questionnaire,
        doctor=doctor,
        patient_name="Иванова Анна Петровна",
        patient_age=42,
        score=75,
    )

    client.force_login(doctor)

    return doctor, submission


def test_create_patient_from_submission(client, doctor_submission):
    doctor, submission = doctor_submission

    response = client.post(
        f"/doctor/submissions/{submission.pk}/patient/",
        data={"action": "create"},
    )

    assertRedirects(
        response,
        f"/doctor/submissions/{submission.pk}/",
    )

    submission.refresh_from_db()

    assert Patient.objects.count() == 1
    assert submission.patient.full_name == "Иванова Анна Петровна"
    assert submission.patient.doctor == doctor


def test_doctor_sees_only_own_patients(client, doctor_submission):
    doctor, submission = doctor_submission

    Patient.objects.create(
        doctor=doctor,
        full_name="Свой пациент",
    )

    other_doctor = get_user_model().objects.create_user(username="other_patient_doctor")

    Patient.objects.create(
        doctor=other_doctor,
        full_name="Чужой пациент",
    )

    response = client.get("/doctor/patients/")

    assertContains(response, "Свой пациент")
    assertNotContains(response, "Чужой пациент")


def test_doctor_cannot_attach_submission_to_foreign_patient(client, doctor_submission):
    doctor, submission = doctor_submission

    other_doctor = get_user_model().objects.create_user(username="other_patient_doctor")

    patient = Patient.objects.create(
        doctor=other_doctor,
        full_name="Чужой пациент",
    )

    response = client.post(
        f"/doctor/submissions/{submission.pk}/patient/",
        data={
            "action": "attach",
            "patient_id": patient.pk,
        },
    )

    assert response.status_code == 404

    submission.refresh_from_db()
    assert submission.patient is None


def test_attach_submission_to_existing_patient(client, doctor_submission):
    doctor, submission = doctor_submission

    patient = Patient.objects.create(
        doctor=doctor,
        full_name="Иванова Анна Петровна",
    )

    response = client.post(
        f"/doctor/submissions/{submission.pk}/patient/",
        data={
            "action": "attach",
            "patient_id": patient.pk,
        },
    )

    assertRedirects(
        response,
        f"/doctor/submissions/{submission.pk}/",
    )

    submission.refresh_from_db()

    assert submission.patient == patient
    assert Patient.objects.count() == 1


def test_patient_detail_is_available_only_to_owner(client, doctor_submission):
    doctor, submission = doctor_submission

    patient = Patient.objects.create(
        doctor=doctor,
        full_name="Иванова Анна Петровна",
    )

    submission.patient = patient
    submission.save()

    url = f"/doctor/patients/{patient.pk}/"

    response = client.get(url)
    assertContains(response, patient.full_name)

    assertContains(
        response,
        f"/doctor/submissions/{submission.pk}/",
    )

    other_doctor = get_user_model().objects.create_user(username="foreign_doctor")
    other_doctor.groups.add(Group.objects.get(name="Doctors"))

    client.force_login(other_doctor)

    response = client.get(url)
    assert response.status_code == 404
