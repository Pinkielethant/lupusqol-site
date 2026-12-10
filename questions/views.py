
from django.shortcuts import redirect, render, get_object_or_404

from .models import Question, Submission, DoctorLink, Questionnaire

from django.views.decorators.http import require_http_methods

from django.urls import reverse
from .qr import make_qr_image

from .services import save_submission

from .decorators import doctor_required

from uuid import UUID, uuid4

from django.http import HttpResponseBadRequest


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

    submission_token = uuid4()

    if request.method == "POST": #при нажатии отправить браузер отправляет ПОСТ
        raw_token = request.POST.get("submission_token")
        submission_token = None

        if raw_token:
            try:
                submission_token = UUID(raw_token)
            except ValueError:
                return HttpResponseBadRequest("Некорректный идентификатор отправки.")
        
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


            selected_options.append(selected_option)

        if error is None and selected_options:
            save_submission(
                questionnaire,
                selected_options,
                doctor=doctor,
                submission_token=submission_token,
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

    return render(
        request,
        "questions/submission_detail.html",
        {
            "submission": submission,
            "answers": answers,
            "scale_results": scale_results,
        },
    )