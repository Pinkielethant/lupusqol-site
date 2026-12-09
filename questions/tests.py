from django.test import SimpleTestCase, TestCase

from .models import AnswerOption, Question, Questionnaire, Scale, Submission, SubmissionAnswer
from .scoring import calculate_score

from django.contrib.auth import get_user_model #возвращает активную модель пользователя проекта
from django.contrib.auth.models import Group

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

#тесты на логин

class DoctorLoginTests(TestCase):
    #TestCase базовый класс Django. Благодаря наследованию внутри тестов доступны self.client, self.assertRedirects() и self.assertContains()
    def test_guest_is_redirected_to_login(self):
        response = self.client.get("/doctor/") #иммитирует открытые кабинета через гостя

        self.assertRedirects( #проверяет что ответ имеет ответ 302
            response,
            "/doctor/login/?next=/doctor/",
            fetch_redirect_response=False, #чтобы не делал второй запрос к странце
        )
    #тест для авторизованного
    def test_user_can_log_in_and_open_dashboard(self): 
        #создаем учетную запись
        user_model = get_user_model() #возвращает класс модели пользователя
        doctor = user_model.objects.create_user( #создаем конкретную учетную запись в тестовой базе, сохраняет хэш пороля чтобы джанго проверил
            username="test_doctor",
            password="TestPassword123!",
        )

        doctors = Group.objects.create(name="Doctors") #авторизованного пользвателя в группу врачей
        doctor.groups.add(doctors)


        #отправляем форму входа
        response = self.client.post( # post имитирует нажатие войти
            "/doctor/login/",
            data={
                "username": "test_doctor",
                "password": "TestPassword123!",
                "next": "/doctor/",
            },
        )

        self.assertRedirects(response, "/doctor/")

        #проверяем содержимое кабинета 
        dashboard = self.client.get("/doctor/") #открывает страницу сохраняя данные между сессиями
        self.assertContains(dashboard, "Кабинет врача") #проверяет что вошел со статусом 200

    #тест на право доступа    
    def test_user_without_doctor_role_cannot_open_dashboard(self):
        user_model = get_user_model()
        user = user_model.objects.create_user(username="regular_user")

        self.client.force_login(user) #создает сеанс входа для тестового клиента, чтобы проверить именно права после входа, у пользователя нет гурппы докторс
        response = self.client.get("/doctor/")

        self.assertEqual(response.status_code, 403)