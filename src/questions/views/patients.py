from django.shortcuts import get_object_or_404, render

from ..decorators import doctor_required
from ..history import build_patient_charts
from ..models import (
    Patient,
    SubmissionScaleResult,
)


@doctor_required
def patient_list(request):
    """Показать карточки текущего врача."""
    patients = Patient.objects.filter(
        doctor=request.user,
    ).order_by("full_name")

    return render(
        request,
        "questions/patient_list.html",
        {"patients": patients},
    )


@doctor_required
def patient_detail(request, patient_id):
    """Подготовить историю пациента по шкалам и версиям анкеты."""
    patient = get_object_or_404(
        Patient,
        pk=patient_id,
        doctor=request.user,
    )

    submissions = (
        patient.submissions.filter(
            doctor=request.user,
        )
        .select_related("questionnaire")
        .order_by(
            "-submitted_at",
            "-pk",
        )
    )
    results = (
        SubmissionScaleResult.objects.filter(
            submission__patient=patient,
            submission__doctor=request.user,
        )
        .select_related(
            "submission",
            "scale__questionnaire",
        )
        .order_by(
            "scale__questionnaire__version",
            "scale_id",
            "submission__submitted_at",
            "submission_id",
        )
    )
    charts = build_patient_charts(results)

    return render(
        request,
        "questions/patient_detail.html",
        {
            "patient": patient,
            "submissions": submissions,
            "charts": charts,
        },
    )
