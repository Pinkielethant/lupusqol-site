import cv2

from django.core.management.base import BaseCommand, CommandError

from questions.scan_processing.layout import PAGE_1
from questions.scan_processing.recognition import recognize_answers


class Command(BaseCommand):

    help = "Распознавание ответов первой страницы анкеты"

    def add_arguments(self, parser):
        parser.add_argument("image_path")

    def handle(self, *args, **options):

        image = cv2.imread(
            options["image_path"],
            cv2.IMREAD_GRAYSCALE,
        )

        if image is None:
            raise CommandError("Не удалось загрузить изображение.")

        try:
            results = recognize_answers(image, PAGE_1)
        except ValueError as error:
            raise CommandError(str(error))

        for number, result in results.items():

            self.stdout.write(
                f"Вопрос {number}: "
                f"ответ={result['answer']}, "
                f"статус={result['status']}"
            )

            ratios = result["ratios"]

            self.stdout.write(
                f"Заполненность клеток: {ratios}"
            )