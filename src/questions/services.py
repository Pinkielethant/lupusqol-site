from django.db import transaction

from .models import Submission, SubmissionAnswer, SubmissionScaleResult
from .scoring import calculate_score


def save_submission(
    questionnaire,
    selected_options,
    doctor=None,
    submission_token=None,
    patient_name="",
    patient_age=None,
    source=Submission.Source.ELECTRONIC,
):
    """Сохранить ответы и баллы одной транзакцией. Повторный токен возвращает исходную запись."""
    scores_by_scale = {}
    for option in selected_options:
        scores_by_scale.setdefault(option.question.scale, []).append(option.score)
    results_by_scale = {scale: calculate_score(scores) for scale, scores in scores_by_scale.items()}

    # Старые представления используют один балл. Приоритет у физического здоровья.
    legacy_score = None
    for scale, score in results_by_scale.items():
        if score is None:
            continue
        if legacy_score is None:
            legacy_score = score
        if scale.name == "Физическое здоровье":
            legacy_score = score
            break

    fields = {
        "questionnaire": questionnaire,
        "score": legacy_score,
        "doctor": doctor,
        "patient_name": patient_name,
        "patient_age": patient_age,
        "source": source,
    }
    with transaction.atomic():
        if submission_token is None:
            submission = Submission.objects.create(**fields)
        else:
            submission, created = Submission.objects.get_or_create(
                submission_token=submission_token, defaults=fields
            )
            if not created:
                return submission

        for option in selected_options:
            SubmissionAnswer.objects.create(
                submission=submission,
                option=option,
            )
        for scale, score in results_by_scale.items():
            SubmissionScaleResult.objects.create(
                submission=submission,
                scale=scale,
                score=score,
            )
    return submission
