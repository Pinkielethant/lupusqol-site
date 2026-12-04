from django.test import SimpleTestCase, TestCase

from .models import AnswerOption, Question, Questionnaire, Scale, Submission, SubmissionAnswer
from .scoring import calculate_score


class ScoringTests(SimpleTestCase):
    def test_control_example(self):
        scores = [4, 3, 2, 4, 4, 3, 3, 1]

        result = calculate_score(scores)

        self.assertEqual(result, 75)

    def test_zero_score(self):
        scores = [0] * 8

        result = calculate_score(scores)

        self.assertEqual(result, 0)

    def test_empty_scores(self):
        result = calculate_score([])

        self.assertIsNone(result)


class SubmissionTests(TestCase):
    def prepare_form_data(self):
        questionnaire = Questionnaire.objects.create(
            title="LupusQoL",
            version="prototype-1",
        )
        scale = Scale.objects.create(
            questionnaire=questionnaire,
            name="Физическое здоровье",
        )

        scores = [4, 3, 2, 4, 4, 3, 3, 1]
        form_data = {}
        selected_option_ids = []

        for number, score in enumerate(scores, start=1):
            question = Question.objects.create(
                scale=scale,
                number=number,
                text=f"Тестовый вопрос № {number}",
            )
            option = AnswerOption.objects.create(
                question=question,
                label=f"Вариант на {score} баллов",
                score=score,
            )

            form_data[f"question_{question.pk}"] = str(option.pk)
            selected_option_ids.append(option.pk)

        return questionnaire, form_data, selected_option_ids

    def test_valid_submission_is_saved(self):
        questionnaire, form_data, selected_option_ids = self.prepare_form_data()

        response = self.client.post("/anketa/", data=form_data)
        self.assertRedirects(response, "/anketa/sent/")

        self.assertEqual(Submission.objects.count(), 1)

        submission = Submission.objects.get()
        self.assertEqual(submission.questionnaire_id, questionnaire.pk)
        self.assertEqual(submission.score, 75)
        self.assertEqual(submission.answers.count(), 8)
        self.assertCountEqual(
            submission.answers.values_list("option_id", flat=True),
            selected_option_ids,
        )

    def test_submission_with_missing_answer_is_not_saved(self):
        questionnaire, form_data, _ = self.prepare_form_data()

        question = Question.objects.get(
            scale__questionnaire=questionnaire,
            number=3,
        )
        del form_data[f"question_{question.pk}"]

        response = self.client.post("/anketa/", data=form_data)

        self.assertContains(response, "Выберите вариант ответа на вопрос № 3.")
        self.assertEqual(Submission.objects.count(), 0)
        self.assertEqual(SubmissionAnswer.objects.count(), 0)