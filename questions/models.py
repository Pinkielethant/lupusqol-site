#описваем структуру анкеты в базе данных
#все таблицы

from django.core.validators import MaxValueValidator
from django.db import models

from uuid import uuid4

from django.conf import settings

#название и версия анкеты
class Questionnaire(models.Model): #класс наследуется от базовой модели джанго
    title = models.CharField(max_length=200)
    version = models.CharField(max_length=30)
    #нет id потому что джанго аватоматически добавляет первичный ключ

    def __str__(self):
        return f"{self.title} ({self.version})"


#группа вопросов по которой считается отдельный балл (например физическая система)
class Scale(models.Model): 
    #связь с конкретной анкетой
    questionnaire = models.ForeignKey(
        Questionnaire,
        on_delete=models.CASCADE, #связанные с опросом группы удалтся при удалении
        related_name="scales",
    )
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

#один вопрос шкалы
class Question(models.Model):

    #внешний ключ который определяет к какой шкале вопрос
    scale = models.ForeignKey(
        Scale,
        on_delete=models.CASCADE,
        related_name="questions",
    )
    number = models.PositiveSmallIntegerField()
    text = models.TextField()

    #для order by number
    class Meta:
        ordering = ["number"]

    def __str__(self):
        return f"{self.number}. {self.text}"


#один из варинтов доступных к вопросу
class AnswerOption(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="options",
    )
    label = models.CharField(max_length=100)
    score = models.PositiveSmallIntegerField(
        validators=[MaxValueValidator(4)],
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["score"]

    def __str__(self):
        return self.label

#добавляем сохранение оветов

class Submission(models.Model):
    questionnaire = models.ForeignKey( #связывает прохождение с анкетой
        Questionnaire,
        on_delete=models.PROTECT, #запрещает удалять опрос пока есть прохождения
    )
    submitted_at = models.DateTimeField(auto_now_add=True) #автоматически запишет дату и времч
    score = models.FloatField(null=True, blank=True)
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    #чтобы если две вкладки только одна анкета
    submission_token = models.UUIDField(
        unique=True,
        null=True,
        blank=True,
        editable=False,
    )

    patient_name = models.CharField(
        max_length=200,
        blank=True,
        default="",
    )

    patient_age = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MaxValueValidator(120)],
    )

    patient = models.ForeignKey(
        "Patient",
        on_delete=models.PROTECT,
        related_name="submissions",
        null=True,
        blank=True,
    )

        #вид заполнения анкеты
    class Source(models.TextChoices):
        ELECTRONIC = "electronic", "Электронная"
        PAPER = "paper", "Бумажная"

    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        default=Source.ELECTRONIC,
    )

#выбор варианта
class SubmissionAnswer(models.Model):
    submission = models.ForeignKey( #связывает ответ с прохождением
        Submission,
        on_delete=models.CASCADE,
        related_name="answers", #имя для обратной связи
    )
    option = models.ForeignKey(
        AnswerOption,
        on_delete=models.PROTECT,
    )


#связываем доктора с ссылкой и анкетой
#id->token->doctorid->qid
class DoctorLink(models.Model):
    token = models.UUIDField(default=uuid4, unique=True, editable=False) #токен для ссылки
    doctor = models.ForeignKey( #связь с учетной записью врача
        settings.AUTH_USER_MODEL, #встроенная модель джанго
        on_delete=models.CASCADE, #при удалении учетной записи все сслыки удалятся
    )
    questionnaire = models.ForeignKey( #связь с версией анкеты
        Questionnaire,
        on_delete=models.PROTECT,
    )
    #чтобы была только одна ссылка на одну анкету
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "questionnaire"],
                name="unique_doctor_questionnaire_link",
            ),
        ]
#результаты разбиты по шклам
class SubmissionScaleResult(models.Model):
    submission = models.ForeignKey(
        Submission,
        on_delete=models.CASCADE,
        related_name="scale_results",
    )
    scale = models.ForeignKey(
        Scale,
        on_delete=models.PROTECT,
    )
    score = models.FloatField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["submission", "scale"],
                name="unique_submission_scale_result",
            ),
        ]

class Patient(models.Model):
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="patients",
    )

    full_name = models.CharField(max_length=200)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name
