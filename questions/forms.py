from django import forms

from uuid import uuid4

from .models import Patient, Question, AnswerOption


class ScanUploadForm(forms.Form): #базовые классы форм
   
    patient_name = forms.CharField(
        label="ФИО пациента",
        max_length=200,
    )

    patient_age = forms.IntegerField(
        label="Возраст пациента",
        min_value=0,
        max_value=120,
    )
    page1 = forms.ImageField(label="Страница 1")
    page2 = forms.ImageField(label="Страница 2")
    page3 = forms.ImageField(label="Страница 3")
    page4 = forms.ImageField(label="Страница 4")

    def clean(self):
        cleaned_data = super().clean()

        for page_number in range(1, 5):

            field_name = f"page{page_number}"
            image = cleaned_data.get(field_name)

            if image is not None:

                if image.size > 10 * 1024 * 1024:
                    self.add_error(
                        field_name,
                        "Размер файла не должен превышать 10 МБ.",
                    )

                if image.image.format not in ("JPEG", "PNG"):
                    self.add_error(
                        field_name,
                        "Загрузите изображение JPG или PNG.",
                    )

                width, height = image.image.size

                if width * height > 24000000:
                    self.add_error(
                        field_name,
                        "Слишком большое разрешение изображения.",
                    )

        return cleaned_data

class ScanReviewForm(forms.Form):
    
    patient_name = forms.CharField(
        label="ФИО пациента",
        max_length=200,
    )

    patient_age = forms.IntegerField(
        label="Возраст пациента",
        min_value=0,
        max_value=120,
    )

    submission_token = forms.UUIDField(
        widget=forms.HiddenInput(),
    )

    confirmed = forms.BooleanField(
        label="Я проверил все ответы по бумажной анкете",
    )

    def __init__(self, questionnaire,
                 results=None, data=None, initial=None):

        super().__init__(data=data, initial=initial)

        self.initial["submission_token"] = uuid4()

        questions = Question.objects.filter(
            scale__questionnaire=questionnaire,
        ).prefetch_related("options").order_by("number")

        #создаем поле для каждого вопроса
        for question in questions:

            field_name = f"question_{question.pk}"

            self.fields[field_name] = forms.ModelChoiceField(
                queryset=AnswerOption.objects.filter(
                    question=question,
                ).order_by("score"),
                label=f"{question.number}. {question.text}",
                empty_label="Выберите ответ",
            )

            #подставляем распознанные ответы
            if results is not None:

                result = results.get(question.number)

                if result and result["status"] == "recognized":

                    number = result["answer"]

                    if number == 6:
                        score = None
                    else:
                        score = number - 1

                    for option in question.options.all():

                        if option.score == score:

                            self.initial[field_name] = option.pk

                            break

                    self.fields[field_name].help_text = "Распознан"

                else:
                    self.fields[field_name].help_text = (
                        "Требуется ручная проверка"
                    )