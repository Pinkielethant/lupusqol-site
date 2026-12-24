from uuid import uuid4

from django.conf import settings
from django.core.validators import MaxValueValidator
from django.db import models


class Questionnaire(models.Model):
    """Версия анкеты, к которой привязаны шкалы и прохождения."""

    title = models.CharField(max_length=200)
    version = models.CharField(max_length=30)

    def __str__(self):
        return f"{self.title} ({self.version})"


class Scale(models.Model):
    """Группа вопросов с самостоятельным результатом от 0 до 100."""

    questionnaire = models.ForeignKey(
        Questionnaire,
        on_delete=models.CASCADE,
        related_name="scales",
    )
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class Question(models.Model):
    """Вопрос с номером, совпадающим с номером на бумажном бланке."""

    scale = models.ForeignKey(
        Scale,
        on_delete=models.CASCADE,
        related_name="questions",
    )
    number = models.PositiveSmallIntegerField()
    text = models.TextField()

    class Meta:
        ordering = ["number"]

    def __str__(self):
        return f"{self.number}. {self.text}"


class AnswerOption(models.Model):
    """Вариант ответа. Значение None исключает ответ из числового расчёта."""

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


class Submission(models.Model):
    """Прохождение с данными на дату заполнения и необязательной привязкой к карточке."""

    questionnaire = models.ForeignKey(
        Questionnaire,
        on_delete=models.PROTECT,
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    score = models.FloatField(null=True, blank=True)
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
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

    class Source(models.TextChoices):
        ELECTRONIC = "electronic", "Электронная"
        PAPER = "paper", "Бумажная"

    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        default=Source.ELECTRONIC,
    )

    def __str__(self):
        return f"Прохождение №{self.pk}"


class SubmissionAnswer(models.Model):
    """Выбранный вариант ответа в конкретном прохождении."""

    submission = models.ForeignKey(
        Submission,
        on_delete=models.CASCADE,
        related_name="answers",
    )
    option = models.ForeignKey(
        AnswerOption,
        on_delete=models.PROTECT,
    )

    def __str__(self):
        return f"Прохождение №{self.submission_id}, вариант №{self.option_id}"


class DoctorLink(models.Model):
    """Постоянная ссылка для пары врача и версии анкеты."""

    token = models.UUIDField(default=uuid4, unique=True, editable=False)
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
    )
    questionnaire = models.ForeignKey(
        Questionnaire,
        on_delete=models.PROTECT,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "questionnaire"],
                name="unique_doctor_questionnaire_link",
            ),
        ]

    def __str__(self):
        return f"Врач №{self.doctor_id}, анкета №{self.questionnaire_id}"


class SubmissionScaleResult(models.Model):
    """Результат одной шкалы. При нехватке ответов балл остаётся пустым."""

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

    def __str__(self):
        return f"Прохождение №{self.submission_id}, шкала №{self.scale_id}"


class Patient(models.Model):
    """Карточка пациента в пределах кабинета одного врача."""

    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="patients",
    )
    full_name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name
