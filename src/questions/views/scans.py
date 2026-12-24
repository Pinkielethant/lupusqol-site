import cv2
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from ..decorators import doctor_required
from ..forms import ScanReviewForm, ScanUploadForm
from ..models import (
    Question,
    Questionnaire,
    Submission,
)
from ..scan_processing.pipeline import (
    decode_uploaded_pages,
    process_questionnaire,
)
from ..services import save_submission


@doctor_required
def scan_upload(request):
    """Распознать страницы для проверки без записи результатов в базу."""
    results = None
    error = None

    if request.method == "POST":
        form = ScanUploadForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                images = decode_uploaded_pages(form.cleaned_data)
                results = process_questionnaire(images)
            except (ValueError, cv2.error):
                error = (
                    "Не удалось обработать анкету. Проверьте качество фотографий и порядок страниц."
                )
    else:
        form = ScanUploadForm()

    if results is not None:
        questionnaire = get_object_or_404(
            Questionnaire,
            title="LupusQoL",
            version="full-1",
        )
        review_form = ScanReviewForm(
            questionnaire=questionnaire,
            results=results,
            initial={
                "patient_name": form.cleaned_data["patient_name"],
                "patient_age": form.cleaned_data["patient_age"],
            },
        )
        return render(
            request,
            "questions/scan_review.html",
            {"review_form": review_form},
        )

    return render(
        request,
        "questions/scan_upload.html",
        {
            "form": form,
            "results": results,
            "error": error,
        },
    )


@doctor_required
@require_http_methods(["POST"])
def scan_confirm(request):
    """Сохранить проверенные ответы как бумажное прохождение."""
    questionnaire = get_object_or_404(
        Questionnaire,
        title="LupusQoL",
        version="full-1",
    )
    review_form = ScanReviewForm(
        questionnaire=questionnaire,
        data=request.POST,
    )

    if review_form.is_valid():
        patient_name = review_form.cleaned_data["patient_name"]
        patient_age = review_form.cleaned_data["patient_age"]
        submission_token = review_form.cleaned_data["submission_token"]
        questions = Question.objects.filter(
            scale__questionnaire=questionnaire,
        ).order_by("number")

        selected_options = []
        for question in questions:
            field_name = f"question_{question.pk}"
            option = review_form.cleaned_data[field_name]
            selected_options.append(option)
        if len(selected_options) != 34:
            review_form.add_error(
                None,
                "Анкета должна содержать 34 ответа.",
            )
        else:
            with transaction.atomic():
                save_submission(
                    questionnaire,
                    selected_options,
                    doctor=request.user,
                    submission_token=submission_token,
                    patient_name=patient_name,
                    patient_age=patient_age,
                    source=Submission.Source.PAPER,
                )
                submission = get_object_or_404(
                    Submission,
                    submission_token=submission_token,
                    doctor=request.user,
                    questionnaire=questionnaire,
                )
            return redirect(
                "submission_detail",
                submission_id=submission.pk,
            )

    return render(
        request,
        "questions/scan_review.html",
        {"review_form": review_form},
    )
