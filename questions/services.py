from django.db import transaction

from .models import Submission, SubmissionAnswer
from .scoring import calculate_score


def save_submission(questionnaire, selected_options, doctor=None):
    scores = []

    #собираем баллы
    for option in selected_options:
        scores.append(option.score)

    score = calculate_score(scores)

    #записываем все одной транзакцией
    with transaction.atomic():
        #cохраняем анкету
        submission = Submission.objects.create(
            questionnaire=questionnaire,
            score=score,
            doctor=doctor,
        )
        #сохраняем ответы 
        for option in selected_options:
            SubmissionAnswer.objects.create(
                submission=submission,
                option=option,
            )

    return submission