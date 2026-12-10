from django.db import transaction
from django.shortcuts import redirect, render, get_object_or_404

from .models import Question, Submission, SubmissionAnswer, DoctorLink, Questionnaire
from .scoring import calculate_score

from django.contrib.auth.decorators import login_required #импортируем встроенный декоратор
from django.core.exceptions import PermissionDenied

from django.views.decorators.http import require_http_methods

from base64 import b64encode
from io import BytesIO

import qrcode
from django.urls import reverse

#загружем вопросы и варианты
def questionnaire_page(request):
    questions = Question.objects.filter(
        scale__questionnaire__title="LupusQoL", #через __ проходит по связям
        scale__questionnaire__version="prototype-1",
        scale__name="Физическое здоровье",
    ).prefetch_related("options") #получает варианты к вопросам

    return handle_questionnaire(request, questions)


def handle_questionnaire(request, questions, doctor=None):

    score = None
    error = None

    if request.method == "POST": #при нажатии отправить браузер отправляет ПОСТ
        scores = [] #числа
        selected_options = [] #выбранные объекты

        for question in questions: #проверяем каждый ответ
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

            scores.append(selected_option.score)
            selected_options.append(selected_option)

        if error is None and scores: #считаем балл и сохраняем прохождение
            score = calculate_score(scores)
            questionnaire = questions[0].scale.questionnaire

            with transaction.atomic(): #объединяет записи в одну транзакцию чтобы неполные не добавились
                submission = Submission.objects.create(
                    questionnaire=questionnaire,
                    score=score,
                    doctor=doctor,
                )

                for option in selected_options:
                    SubmissionAnswer.objects.create(
                        submission=submission,
                        option=option,
                    )
            return redirect("questionnaire_sent")

    return render( #возвращаем страницу браузеру
        request,
        "questions/questionnaire.html",
        {
            "questions": questions,
            "score": score,
            "error": error,
        },
    )

def questionnaire_sent(request):
    return render(request, "questions/questionnaire_sent.html")


#для авторизации, проверяет вошел ли пользователь в систему и есть ли у него права на доктора
#три сценария гость → 302, вошедший без группы → 403, врач → 200.
@login_required(login_url="doctor_login") #декоратор который оборачивает функцию и выполняет проверку до запуска тела
def doctor_dashboard(request):
    if not request.user.groups.filter(name="Doctors").exists(): #проверяет группу
        raise PermissionDenied

    questionnaire = Questionnaire.objects.filter(
        title="LupusQoL",
        version="prototype-1",
    ).first()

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

        image = qrcode.make(patient_url)
        with BytesIO() as buffer:
            image.save(buffer, format="PNG")
            encoded_image = b64encode(buffer.getvalue()).decode("ascii")

        qr_image = f"data:image/png;base64,{encoded_image}"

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
        scale__name="Физическое здоровье",
    ).prefetch_related("options")

    return handle_questionnaire(request, questions, doctor=link.doctor)

#при нажатии видно информацию
@login_required(login_url="doctor_login")
def submission_detail(request, submission_id):
    if not request.user.groups.filter(name="Doctors").exists():
        raise PermissionDenied

    submission = get_object_or_404(
        Submission.objects.select_related("questionnaire"),
        pk=submission_id,
        doctor=request.user,
    )
    answers = submission.answers.select_related("option__question").order_by(
        "option__question__number"
    )

    return render(
        request,
        "questions/submission_detail.html",
        {"submission": submission, "answers": answers},
    )