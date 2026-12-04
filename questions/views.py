from django.shortcuts import render

from .models import Question
from .scoring import calculate_score


def questionnaire_page(request):
    questions = Question.objects.filter(
        scale__questionnaire__title="LupusQoL",
        scale__questionnaire__version="prototype-1",
        scale__name="Физическое здоровье",
    ).prefetch_related("options")

    score = None
    error = None

    if request.method == "POST":
        scores = []

        for question in questions:
            field_name = f"question_{question.pk}"
            selected_id = request.POST.get(field_name)

            selected_option = None
            for option in question.options.all():
                if str(option.pk) == selected_id:
                    selected_option = option
                    break

            if selected_option is None:
                error = f"Выберите вариант ответа на вопрос № {question.number}."
                break

            scores.append(selected_option.score)

        if error is None and scores:
            score = calculate_score(scores)

    return render(
        request,
        "questions/questionnaire.html",
        {
            "questions": questions,
            "score": score,
            "error": error,
        },
    )