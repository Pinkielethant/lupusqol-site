import cv2

from django.core.management.base import BaseCommand, CommandError

from questions.scan_processing.pipeline import process_questionnaire


class Command(BaseCommand):

    help = "Распознавание всех страниц анкеты LupusQoL"

    def add_arguments(self, parser):
        parser.add_argument("pages", nargs=4)

    def handle(self, *args, **options):

        images = {}

        #загружаем фотографии всех страниц
        for number, path in enumerate(options["pages"], start=1):

            image = cv2.imread(path)

            if image is None:
                raise CommandError(
                    f"Не удалось загрузить страницу {number}."
                )

            images[number] = image

        #обрабатываем всю анкету
        try:
            results = process_questionnaire(images)

        except ValueError as error:
            raise CommandError(str(error))

        #выводим результаты
        for number, result in results.items():

            self.stdout.write(
                f"Вопрос {number}: "
                f"ответ={result['answer']}, "
                f"статус={result['status']}"
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Обработано вопросов: {len(results)}"
            )
        )