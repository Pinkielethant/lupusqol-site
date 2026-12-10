from django.test import SimpleTestCase, TestCase

from .models import AnswerOption, Question, Questionnaire, Scale, Submission, SubmissionAnswer, DoctorLink
from .scoring import calculate_score

from django.contrib.auth import get_user_model #возвращает активную модель пользователя проекта
from django.contrib.auth.models import Group

from uuid import uuid4 #создает случайный идентификатор

from unittest.mock import patch

from django.db import IntegrityError

from .services import save_submission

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
    
    def test_scale_with_exactly_half_numeric_answers(self):
        self.assertEqual(calculate_score([2, None]), 50)

    def test_scale_with_fewer_than_half_numeric_answers(self):
        self.assertIsNone(calculate_score([4, 2, None, None, None]))

    def test_zero_counts_as_numeric_answer(self):
        self.assertEqual(calculate_score([0, None]), 0)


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
        scale_result = submission.scale_results.get()
        self.assertEqual(scale_result.scale.name, "Физическое здоровье")
        self.assertEqual(scale_result.score, 75)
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

    def test_save_submission_rolls_back_after_answer_error(self):
        questionnaire, _, option_ids = self.prepare_form_data()
        first_option = AnswerOption.objects.get(pk=option_ids[0])
        second_option = AnswerOption.objects.get(pk=option_ids[1])

        original_create = SubmissionAnswer.objects.create

        def create_answer(submission, option):
            if option.pk == second_option.pk:
                raise IntegrityError("Тестовый сбой записи второго ответа")

            return original_create(submission=submission, option=option)

        with patch("questions.services.SubmissionAnswer.objects.create",
                   side_effect=create_answer):
            with self.assertRaises(IntegrityError):
                save_submission(questionnaire, [first_option, second_option])

        self.assertEqual(Submission.objects.count(), 0)
        self.assertEqual(SubmissionAnswer.objects.count(), 0)

    def test_save_submission_calculates_each_scale_separately(self):
        questionnaire, _, option_ids = self.prepare_form_data()

        selected_options = list(
            AnswerOption.objects.filter(pk__in=option_ids)
        )

        pain_scale = Scale.objects.create(
            questionnaire=questionnaire,
            name="Боль",
        )
        pain_question = Question.objects.create(
            scale=pain_scale,
            number=9,
            text="Тестовый вопрос шкалы «Боль»",
        )
        pain_option = AnswerOption.objects.create(
            question=pain_question,
            label="Достаточно часто",
            score=2,
        )
        selected_options.append(pain_option)

        submission = save_submission(questionnaire, selected_options)

        scores_by_scale = dict(
            submission.scale_results.values_list("scale__name", "score")
        )
        self.assertEqual(
            scores_by_scale,
            {"Физическое здоровье": 75, "Боль": 50},
        )
    def test_repeated_submission_token_saves_one_submission(self):
        _, form_data, _ = self.prepare_form_data()
        form_data["submission_token"] = str(uuid4())

        first_response = self.client.post("/anketa/", data=form_data)
        second_response = self.client.post("/anketa/", data=form_data)

        self.assertRedirects(first_response, "/anketa/sent/")
        self.assertRedirects(second_response, "/anketa/sent/")
        self.assertEqual(Submission.objects.count(), 1)
        self.assertEqual(SubmissionAnswer.objects.count(), 8)

    def test_different_submission_tokens_save_two_submissions(self):
        _, form_data, _ = self.prepare_form_data()

        first_form = form_data.copy()
        first_form["submission_token"] = str(uuid4())

        second_form = form_data.copy()
        second_form["submission_token"] = str(uuid4())

        first_response = self.client.post("/anketa/", data=first_form)
        second_response = self.client.post("/anketa/", data=second_form)

        self.assertRedirects(first_response, "/anketa/sent/")
        self.assertRedirects(second_response, "/anketa/sent/")
        self.assertEqual(Submission.objects.count(), 2)
        self.assertEqual(SubmissionAnswer.objects.count(), 16)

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

#тесты для сслыки

class DoctorLinkTests(TestCase):
    def test_guest_can_open_doctor_questionnaire(self): #пациент октрывает анкету по ссылке, у пациента не акка
        #данные для страницы -->
        questionnaire = Questionnaire.objects.create(
            title="LupusQoL",
            version="prototype-1",
        )
        scale = Scale.objects.create(
            questionnaire=questionnaire,
            name="Физическое здоровье",
        )
        question = Question.objects.create(
            scale=scale,
            number=1,
            text="Тестовый вопрос для ссылки врача",
        )
        AnswerOption.objects.create(
            question=question,
            label="Никогда",
            score=4,
        )
        #<-- данные для страницы для проверки правильной анкеты достаточно одного вопроса
        
        #собираем адрес и его открываем
        doctor = get_user_model().objects.create_user(username="link_doctor") #создаем учетную запись прикрепленную к доктору
        doctors = Group.objects.create(name="Doctors")
        doctor.groups.add(doctors)

        link = DoctorLink.objects.create( #связывает доктора и анкету
            doctor=doctor,
            questionnaire=questionnaire,
        )
        response = self.client.get(f"/anketa/doctor/{link.token}/")
        self.assertContains(response, question.text) #проверяем ответ джанго нужен 200
    #проверка если ссылка не сохранилась в базе
    def test_unknown_doctor_link_returns_404(self):
        token = uuid4()
        response = self.client.get(f"/anketa/doctor/{token}/")

        self.assertEqual(response.status_code, 404) #доожен вернуться 404 тк страницы не должно быть

    #тесты на сохранение варчу
    def test_guest_submission_is_assigned_to_link_doctor(self):
        #создание
        questionnaire = Questionnaire.objects.create(
            title="LupusQoL",
            version="prototype-1",
        )
        scale = Scale.objects.create(
            questionnaire=questionnaire,
            name="Физическое здоровье",
        )
        question = Question.objects.create(
            scale=scale,
            number=1,
            text="Тестовый вопрос для отправки по ссылке",
        )
        option = AnswerOption.objects.create(
            question=question,
            label="Никогда",
            score=4,
        )

        #создаем врача и сохраняем ссылку
        doctor = get_user_model().objects.create_user(username="link_doctor")
        doctors = Group.objects.create(name="Doctors")
        doctor.groups.add(doctors)

        link = DoctorLink.objects.create(
            doctor=doctor,
            questionnaire=questionnaire,
        )

        #имитируем отправление
        response = self.client.post(
            f"/anketa/doctor/{link.token}/",
            data={f"question_{question.pk}": str(option.pk)},
        )

        #проверяем ответ сайта
        self.assertRedirects(response, "/anketa/sent/")

        submission = Submission.objects.get()
        self.assertEqual(submission.doctor_id, doctor.pk)
        self.assertEqual(submission.questionnaire_id, questionnaire.pk)
        self.assertEqual(submission.answers.get().option_id, option.pk)

    def test_dashboard_lists_only_current_doctor_submissions(self):
        doctors = Group.objects.create(name="Doctors")
        user_model = get_user_model()

        first_doctor = user_model.objects.create_user(username="first_doctor")
        second_doctor = user_model.objects.create_user(username="second_doctor")
        first_doctor.groups.add(doctors)
        second_doctor.groups.add(doctors)

        questionnaire = Questionnaire.objects.create(
            title="LupusQoL",
            version="prototype-1",
        )
        own_submission = Submission.objects.create(
            questionnaire=questionnaire,
            doctor=first_doctor,
            score=75,
        )
        Submission.objects.create(
            questionnaire=questionnaire,
            doctor=second_doctor,
            score=25,
        )
        Submission.objects.create(
            questionnaire=questionnaire,
            score=50,
        )

        self.client.force_login(first_doctor)
        response = self.client.get("/doctor/")

        self.assertEqual(response.status_code, 200)
        self.assertQuerySetEqual(response.context["submissions"], [own_submission])
        self.assertContains(response, "75")

    def test_dashboard_shows_same_questionnaire_link_after_login_again(self):
        doctors = Group.objects.create(name="Doctors")
        doctor = get_user_model().objects.create_user(username="link_owner")
        doctor.groups.add(doctors)

        questionnaire = Questionnaire.objects.create(
            title="LupusQoL",
            version="prototype-1",
        )

        self.client.force_login(doctor)
        first_response = self.client.get("/doctor/")

        links = DoctorLink.objects.filter(
            doctor=doctor,
            questionnaire=questionnaire,
        )
        self.assertEqual(links.count(), 1)

        link = links.get()
        patient_url = f"/anketa/doctor/{link.token}/"
        self.assertContains(first_response, patient_url)

        self.client.logout()
        self.client.force_login(doctor)
        second_response = self.client.get("/doctor/")

        self.assertContains(second_response, patient_url)
        self.assertEqual(links.count(), 1)