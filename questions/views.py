from django.shortcuts import render
from .models import Question


def questionnaire_page(request): #request это запрос браузера
    questions = Question.objects.filter( #выбирает вопросы нужной версии из бд
        scale__questionnaire__title="LupusQoL",
        scale__questionnaire__version="prototype-1",
    ).prefetch_related("options") #загружает варианты ответов для всех вопросов

    return render( #открывает шаблон страницы
        request, 
        "questions/questionnaire.html",
        {"questions": questions},
    )
