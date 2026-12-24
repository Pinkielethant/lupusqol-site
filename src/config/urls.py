"""Маршруты анкеты и кабинета врача."""

from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from questions.views import (
    attach_patient,
    doctor_dashboard,
    doctor_questionnaire,
    patient_detail,
    patient_list,
    questionnaire_page,
    questionnaire_sent,
    scan_confirm,
    scan_upload,
    submission_detail,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("anketa/", questionnaire_page, name="questionnaire"),
    path("anketa/sent/", questionnaire_sent, name="questionnaire_sent"),
    path("doctor/", doctor_dashboard, name="doctor_dashboard"),
    path(
        "doctor/login/",
        LoginView.as_view(
            template_name="questions/doctor_login.html",
            next_page="doctor_dashboard",
        ),
        name="doctor_login",
    ),
    path(
        "anketa/doctor/<uuid:token>/",
        doctor_questionnaire,
        name="doctor_questionnaire",
    ),
    path(
        "doctor/submissions/<int:submission_id>/",
        submission_detail,
        name="submission_detail",
    ),
    path(
        "doctor/logout/",
        LogoutView.as_view(next_page="doctor_login"),
        name="doctor_logout",
    ),
    path(
        "doctor/submissions/<int:submission_id>/patient/",
        attach_patient,
        name="attach_patient",
    ),
    path(
        "doctor/patients/",
        patient_list,
        name="patient_list",
    ),
    path(
        "doctor/patients/<int:patient_id>/",
        patient_detail,
        name="patient_detail",
    ),
    path(
        "doctor/scans/",
        scan_upload,
        name="scan_upload",
    ),
    path(
        "doctor/scans/confirm/",
        scan_confirm,
        name="scan_confirm",
    ),
]
