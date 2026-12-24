import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from pytest_django.asserts import assertContains, assertRedirects

pytestmark = pytest.mark.django_db


def test_guest_is_redirected_to_login(client):
    response = client.get("/doctor/")

    assertRedirects(
        response,
        "/doctor/login/?next=/doctor/",
        fetch_redirect_response=False,
    )


def test_user_can_log_in_and_open_dashboard(client):

    user_model = get_user_model()
    doctor = user_model.objects.create_user(
        username="test_doctor",
        password="TestPassword123!",
    )

    doctors = Group.objects.create(name="Doctors")
    doctor.groups.add(doctors)

    response = client.post(
        "/doctor/login/",
        data={
            "username": "test_doctor",
            "password": "TestPassword123!",
            "next": "/doctor/",
        },
    )

    assertRedirects(response, "/doctor/")

    dashboard = client.get("/doctor/")
    assertContains(dashboard, "Кабинет врача")


def test_user_without_doctor_role_cannot_open_dashboard(client):
    user_model = get_user_model()
    user = user_model.objects.create_user(username="regular_user")

    client.force_login(user)
    response = client.get("/doctor/")

    assert response.status_code == 403
