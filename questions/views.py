
from django.shortcuts import redirect, render, get_object_or_404

from .models import Question, Submission, DoctorLink, Questionnaire

from django.views.decorators.http import require_http_methods

from django.urls import reverse
from .qr import make_qr_image

from .services import save_submission

from .decorators import doctor_required

from uuid import UUID, uuid4

from django.http import HttpResponseBadRequest

from .models import Patient
from django.db import transaction
from django.http import HttpResponseBadRequest

from .history import build_history_chart
from .models import SubmissionScaleResult

from .history import build_history_chart

from django.http import HttpResponse

import cv2
import numpy as np

from .forms import ScanUploadForm, ScanReviewForm
from .scan_processing.pipeline import process_questionnaire




#загружем вопросы и варианты в правильной версии
def get_current_lupusqol():
    questionnaires = Questionnaire.objects.filter(title="LupusQoL")

    questionnaire = questionnaires.filter(version="full-1").first()
    if questionnaire is not None:
        return questionnaire

    return questionnaires.filter(version="prototype-1").first()

#загружем вопросы и варианты
def questionnaire_page(request):
    questionnaire = get_current_lupusqol()
    questions = Question.objects.filter(
        scale__questionnaire=questionnaire,
    ).order_by("number", "pk").prefetch_related("options")

    return handle_questionnaire(request, questionnaire, questions)


def handle_questionnaire(request, questionnaire, questions, doctor=None):
    score = None
    error = None
    patient_name = ""
    patient_age_text = ""
    patient_age = None

    submission_token = uuid4()

    if request.method == "POST": #при нажатии отправить браузер отправляет ПОСТ
        raw_token = request.POST.get("submission_token")
        submission_token = None

        if raw_token:
            try:
                submission_token = UUID(raw_token)
            except ValueError:
                return HttpResponseBadRequest("Некорректный идентификатор отправки.")
        
        patient_name = request.POST.get("patient_name", "").strip()
        patient_age_text = request.POST.get("patient_age", "").strip()

        requires_patient_data = (
            questionnaire is not None
            and questionnaire.version == "full-1"
        )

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
        selected_options = [] #выбранные объекты

        for question in questions:
            if error is not None:
                break
            #проверяем каждый ответ
            field_name = f"question_{question.pk}"
            selected_id = request.POST.get(field_name)

            selected_option = None
            for option in question.options.all(): #проверяет отвеченные вопросы
                if str(option.pk) == selected_id:
                    selected_option = option
                    break

            if selected_option is None: #проверяем на какие вопросы не ответили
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

    return render( #возвращаем страницу браузеру
        request,
        "questions/questionnaire.html",
        {
            "questions": questions,
            "score": score,
            "error": error,
            "submission_token": submission_token or uuid4(),
            "patient_name": patient_name,
            "patient_age_text": patient_age_text
        },
    )

def questionnaire_sent(request):
    return render(request, "questions/questionnaire_sent.html")


#для авторизации, проверяет вошел ли пользователь в систему и есть ли у него права на доктора
#три сценария гость → 302, вошедший без группы → 403, врач → 200.
@doctor_required #декоратор который оборачивает функцию и выполняет проверку до запуска тела
def doctor_dashboard(request):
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

    submissions = Submission.objects.filter(
        doctor=request.user,
    ).select_related("questionnaire").order_by("-submitted_at", "-pk")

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

#открывает анкету по персональной ссылке
@require_http_methods(["GET", "POST"])
def doctor_questionnaire(request, token):
    link = get_object_or_404(DoctorLink, token=token)
    questions = Question.objects.filter(
        scale__questionnaire=link.questionnaire,
    ).order_by("number", "pk").prefetch_related("options")

    return handle_questionnaire(
        request,
        link.questionnaire,
        questions,
        doctor=link.doctor,
    )

@doctor_required
def submission_detail(request, submission_id):
    submission = get_object_or_404(
        Submission.objects.select_related("questionnaire"),
        pk=submission_id,
        doctor=request.user,
    )
    #запросы
    answers = submission.answers.select_related("option__question").order_by(
        "option__question__number"
    )

    scale_results = submission.scale_results.select_related("scale").order_by(
        "scale_id"
    )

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
    action = request.POST.get("action")

    with transaction.atomic():
        submission = get_object_or_404(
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

@doctor_required
def patient_list(request):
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
    patient = get_object_or_404(
        Patient,
        pk=patient_id,
        doctor=request.user,
    )

    submissions = patient.submissions.filter(
        doctor=request.user,
    ).select_related("questionnaire").order_by("-submitted_at", "-pk")
    results = SubmissionScaleResult.objects.filter(
        submission__patient=patient,
        submission__doctor=request.user,
    )

    available_scales = results.values(
        "scale_id",
        "scale__name",
        "scale__questionnaire__version",
    ).order_by(
        "scale__questionnaire__version",
        "scale_id",
    ).distinct()

    charts = []

    for scale in available_scales:
        chart_results = list(
            results.filter(
                scale_id=scale["scale_id"],
            ).select_related("submission").order_by(
                "submission__submitted_at",
                "submission_id",
            )
        )

        points, segments = build_history_chart(chart_results)

        charts.append({
            "name": scale["scale__name"],
            "version": scale["scale__questionnaire__version"],
            "points": points,
            "segments": segments,
            "results": chart_results,
        })

    return render(
        request,
        "questions/patient_detail.html",
        {
            "patient": patient,
            "submissions": submissions,
            "charts": charts,
        },
    )

#загрузка и распознавание бумажной анкеты
@doctor_required
def scan_upload(request):

    results = None
    error = None

    if request.method == "POST":

        form = ScanUploadForm(request.POST, request.FILES)

        if form.is_valid():

            images = {}

            try:

                #преобразуем загруженные файлы в изображения
                for page_number in range(1, 5):

                    uploaded_file = form.cleaned_data[
                        f"page{page_number}"
                    ]

                    uploaded_file.seek(0)

                    data = np.frombuffer(
                        uploaded_file.read(),
                        dtype=np.uint8,
                    )

                    image = cv2.imdecode(
                        data,
                        cv2.IMREAD_COLOR,
                    )

                    if image is None:
                        raise ValueError(
                            f"Не удалось прочитать страницу {page_number}."
                        )

                    images[page_number] = image

                #распознаем всю анкету
                results = process_questionnaire(images)

            except (ValueError, cv2.error):
                error = (
                    "Не удалось обработать анкету. "
                    "Проверьте качество фотографий и порядок страниц."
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

#проверка и сохранение исправленных ответов
@doctor_required
@require_http_methods(["POST"])
def scan_confirm(request):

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

        #получаем проверенные врачом варианты ответов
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

            #сохраняем анкету через существующий сервис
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