from django.db import transaction
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from ..decorators import doctor_required
from ..models import (
    Patient,
    Submission,
)


@doctor_required
def submission_detail(request, submission_id):
    """Показать ответы и результаты прохождения, доступного текущему врачу."""
    submission = get_object_or_404(
        Submission.objects.select_related("questionnaire"),
        pk=submission_id,
        doctor=request.user,
    )
    answers = submission.answers.select_related("option__question").order_by(
        "option__question__number"
    )
    scale_results = submission.scale_results.select_related("scale").order_by("scale_id")
    patients = Patient.objects.filter(
        doctor=request.user,
    ).order_by("full_name")

    return render(
        request,
        "questions/submission_detail.html",
        {
            "submission": submission,
            "answers": answers,
            "scale_results": scale_results,
            "patients": patients,
        },
    )


@doctor_required
@require_http_methods(["POST"])
def attach_patient(request, submission_id):
    """Привязать прохождение к существующей или новой карточке один раз."""
    action = request.POST.get("action")

    with transaction.atomic():
        submission = get_object_or_404(
            # Блокировка исключает одновременную привязку к двум карточкам.
            Submission.objects.select_for_update(),
            pk=submission_id,
            doctor=request.user,
        )
        if submission.patient is not None:
            return redirect("submission_detail", submission_id=submission.pk)
        if action == "create":
            if not submission.patient_name:
                return HttpResponseBadRequest("ФИО пациента не указано.")
            patient = Patient.objects.create(
                doctor=request.user,
                full_name=submission.patient_name,
            )
        elif action == "attach":
            patient_id = request.POST.get("patient_id", "")
            if not patient_id.isdigit():
                return HttpResponseBadRequest("Выберите пациента.")
            patient = get_object_or_404(
                Patient,
                pk=patient_id,
                doctor=request.user,
            )
        else:
            return HttpResponseBadRequest("Неизвестное действие.")
        submission.patient = patient
        submission.save(update_fields=["patient"])
    return redirect("submission_detail", submission_id=submission.pk)
