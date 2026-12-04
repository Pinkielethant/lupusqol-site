#описваем структуру анкеты в базе данных

from django.core.validators import MaxValueValidator
from django.db import models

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
        validators=[MaxValueValidator(4)], #проверяет верхнюю границу валидности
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
    score = models.FloatField() #хранит рассчитанный балл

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