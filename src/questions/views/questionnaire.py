from uuid import UUID, uuid4

from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from ..models import (
    DoctorLink,
    Question,
    Questionnaire,
)
from ..services import save_submission


def get_current_lupusqol():
    """Выбрать полную версию, при её отсутствии перейти к прототипу."""
    questionnaires = Questionnaire.objects.filter(title="LupusQoL")
    questionnaire = questionnaires.filter(version="full-1").first()
    if questionnaire is not None:
        return questionnaire
    return questionnaires.filter(version="prototype-1").first()


def questionnaire_page(request):
    """Открыть общедоступную анкету без назначения врача."""
    questionnaire = get_current_lupusqol()
    questions = (
        Question.objects.filter(
            scale__questionnaire=questionnaire,
        )
        .order_by("number", "pk")
        .prefetch_related("options")
    )
    return handle_questionnaire(request, questionnaire, questions)


def handle_questionnaire(request, questionnaire, questions, doctor=None):
    """Обработать общую форму для прямого входа и персональной ссылки."""
    score = None
    error = None
    patient_name = ""
    patient_age_text = ""
    patient_age = None
    submission_token = uuid4()

    if request.method == "POST":
        raw_token = request.POST.get("submission_token")
        submission_token = None
        if raw_token:
            try:
                submission_token = UUID(raw_token)
            except ValueError:
                return HttpResponseBadRequest("Некорректный идентификатор отправки.")

        patient_name = request.POST.get("patient_name", "").strip()
        patient_age_text = request.POST.get("patient_age", "").strip()
        requires_patient_data = questionnaire is not None and questionnaire.version == "full-1"
        if requires_patient_data or patient_name or patient_age_text:
            if not patient_name or len(patient_name) > 200:
                error = "Укажите ФИО пациента."
            else:
                try:
                    patient_age = int(patient_age_text)
                    if patient_age < 0 or patient_age > 120:
                        error = "Укажите корректный возраст."
                except ValueError:
                    error = "Укажите корректный возраст."

        selected_options = []
        for question in questions:
            if error is not None:
                break
            field_name = f"question_{question.pk}"
            selected_id = request.POST.get(field_name)
            selected_option = None
            for option in question.options.all():
                if str(option.pk) == selected_id:
                    selected_option = option
                    break
            # Вариант из другого вопроса также считается недопустимым.
            if selected_option is None:
                error = f"Выберите вариант ответа на вопрос № {question.number}."
                break
            selected_options.append(selected_option)

        if error is None and selected_options:
            save_submission(
                questionnaire,
                selected_options,
                doctor=doctor,
                submission_token=submission_token,
                patient_name=patient_name,
                patient_age=patient_age,
            )
            return redirect("questionnaire_sent")

    return render(
        request,
        "questions/questionnaire.html",
        {
            "questions": questions,
            "score": score,
            "error": error,
            "submission_token": submission_token or uuid4(),
            "patient_name": patient_name,
            "patient_age_text": patient_age_text,
        },
    )


def questionnaire_sent(request):
    """Показать подтверждение после перенаправления с формы."""

    return render(request, "questions/questionnaire_sent.html")


@require_http_methods(["GET", "POST"])
def doctor_questionnaire(request, token):
    """Определить врача и версию анкеты по токену ссылки."""
    link = get_object_or_404(DoctorLink, token=token)
    questions = (
        Question.objects.filter(
            scale__questionnaire=link.questionnaire,
        )
        .order_by("number", "pk")
        .prefetch_related("options")
    )
    return handle_questionnaire(
        request,
        link.questionnaire,
        questions,
        doctor=link.doctor,
    )
