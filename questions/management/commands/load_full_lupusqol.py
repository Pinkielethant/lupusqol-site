from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from questions.models import AnswerOption, Question, Questionnaire, Scale


SCALES = [
    ("Физическое здоровье", 1, 8),
    ("Боль", 9, 11),
    ("Планирование", 12, 14),
    ("Интимные отношения", 15, 16),
    ("Ощущение себя обузой для близких", 17, 19),
    ("Эмоциональное здоровье", 20, 25),
    ("Образ тела", 26, 30),
    ("Усталость", 31, 34),
]

STANDARD_OPTIONS = [
    ("Постоянно", 0),
    ("Почти всегда", 1),
    ("Достаточно часто", 2),
    ("Изредка", 3),
    ("Никогда", 4),
]

NOT_APPLICABLE_QUESTIONS = {15, 16, 27, 28, 29, 30}


class Command(BaseCommand):
    help = "Загружает полную версию LupusQoL из 34 вопросов."

    def handle(self, *args, **options):
        prototype_questions = list(
            Question.objects.filter(
                scale__questionnaire__title="LupusQoL",
                scale__questionnaire__version="prototype-1",
                scale__name="Физическое здоровье",
            ).order_by("number")
        )

        if [question.number for question in prototype_questions] != list(range(1, 9)):
            raise CommandError("В prototype-1 должны быть вопросы с 1 по 8.")

        question_texts = {}
        for question in prototype_questions:
            question_texts[question.number] = question.text

        data_path = Path(__file__).resolve().parents[2] / "data" / "lupusqol_9_34.txt"
        lines = data_path.read_text(encoding="utf-8-sig").splitlines()

        for line in lines:
            number_text, question_text = line.split("|", maxsplit=1)
            number = int(number_text)

            if number in question_texts or not question_text.strip():
                raise CommandError(f"Проверь строку с вопросом № {number}.")

            question_texts[number] = question_text

        if set(question_texts) != set(range(1, 35)):
            raise CommandError("Должны быть все вопросы с 1 по 34.")

        with transaction.atomic():
            questionnaire, created = Questionnaire.objects.get_or_create(
                title="LupusQoL",
                version="full-1",
            )

            if not created:
                self.stdout.write("Версия full-1 уже загружена.")
                return

            for scale_name, first_number, last_number in SCALES:
                scale = Scale.objects.create(
                    questionnaire=questionnaire,
                    name=scale_name,
                )

                for number in range(first_number, last_number + 1):
                    question = Question.objects.create(
                        scale=scale,
                        number=number,
                        text=question_texts[number],
                    )

                    for label, score in STANDARD_OPTIONS:
                        AnswerOption.objects.create(
                            question=question,
                            label=label,
                            score=score,
                        )

                    if number in NOT_APPLICABLE_QUESTIONS:
                        AnswerOption.objects.create(
                            question=question,
                            label="Не применимо",
                            score=None,
                        )

        self.stdout.write(self.style.SUCCESS("Загружены 8 шкал и 34 вопроса."))