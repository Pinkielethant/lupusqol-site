"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.contrib.auth.views import LoginView
from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView
from questions.views import scan_upload
from questions.views import scan_confirm

from questions.views import (
    doctor_dashboard,
    doctor_questionnaire,
    questionnaire_page,
    questionnaire_sent,
    submission_detail,
    attach_patient,
    patient_list,
    patient_detail
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path("anketa/", questionnaire_page, name="questionnaire"),
    path("anketa/sent/", questionnaire_sent, name="questionnaire_sent"),
    path("doctor/", doctor_dashboard, name="doctor_dashboard"),
    #путь для авторизованных
    path(
        "doctor/login/",
        LoginView.as_view( #готовый обработчик входа из джанго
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