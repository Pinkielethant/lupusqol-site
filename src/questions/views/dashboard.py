from django.shortcuts import render
from django.urls import reverse

from ..decorators import doctor_required
from ..models import (
    DoctorLink,
    Submission,
)
from ..qr import make_qr_image
from .questionnaire import get_current_lupusqol


@doctor_required
def doctor_dashboard(request):
    """Получить постоянную ссылку и список прохождений текущего врача."""
    questionnaire = get_current_lupusqol()
    doctor_link = None
    patient_url = None
    qr_image = None
    if questionnaire is not None:
        doctor_link, created = DoctorLink.objects.get_or_create(
            doctor=request.user,
            questionnaire=questionnaire,
        )
        patient_path = reverse(
            "doctor_questionnaire",
            kwargs={"token": doctor_link.token},
        )
        patient_url = request.build_absolute_uri(patient_path)
        qr_image = make_qr_image(patient_url)

    submissions = (
        Submission.objects.filter(
            doctor=request.user,
        )
        .select_related(
            "questionnaire",
            "patient",
        )
        .order_by("-submitted_at", "-pk")
    )

    return render(
        request,
        "questions/doctor_dashboard.html",
        {
            "submissions": submissions,
            "doctor_link": doctor_link,
            "patient_url": patient_url,
            "qr_image": qr_image,
        },
    )
