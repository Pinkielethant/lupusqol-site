from django.db import transaction
from django.shortcuts import redirect, render

from .models import Question, Submission, SubmissionAnswer
from .scoring import calculate_score

from django.contrib.auth.decorators import login_required #импортируем встроенный декоратор
from django.core.exceptions import PermissionDenied

#загружем вопросы и варианты
def questionnaire_page(request):
    questions = Question.objects.filter(
        scale__questionnaire__title="LupusQoL", #через __ проходит по связям
        scale__questionnaire__version="prototype-1",
        scale__name="Физическое здоровье",
    ).prefetch_related("options") #получает варианты к вопросам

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
                submission = Submission.objects.create( #создает запись о прохождении как create
                    questionnaire=questionnaire,
                    score=score,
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

    return render(request, "questions/doctor_dashboard.html")