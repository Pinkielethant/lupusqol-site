import cv2

from time import perf_counter
from statistics import median

from django.core.management.base import BaseCommand, CommandError

from questions.scan_processing.pipeline import (
    process_questionnaire,
    process_questionnaire_parallel,
)


class Command(BaseCommand):

    help = "Сравнение скорости обработки анкет"

    def add_arguments(self, parser):
        parser.add_argument("pages", nargs=4)

    def handle(self, *args, **options):

        images = {}

        for number, path in enumerate(options["pages"], start=1):

            image = cv2.imread(path)

            if image is None:
                raise CommandError(
                    f"Не удалось загрузить страницу {number}."
                )

            images[number] = image

        sequential_times = []
        parallel_times = []

        #проводим три измерения
        for attempt in range(3):

            #последовательная обработка
            start = perf_counter()

            sequential_results = process_questionnaire(images)

            sequential_time = perf_counter() - start

            sequential_times.append(sequential_time)

            #параллельная обработка
            start = perf_counter()

            parallel_results = process_questionnaire_parallel(images)

            parallel_time = perf_counter() - start

            parallel_times.append(parallel_time)

            #проверяем совпадение результатов
            if sequential_results != parallel_results:
                raise CommandError(
                    "Результаты двух алгоритмов не совпадают."
                )

            self.stdout.write(
                f"Попытка {attempt + 1}: "
                f"{sequential_time:.3f} с / "
                f"{parallel_time:.3f} с"
            )

        #вычисляем медианное время выполнения
        sequential = median(sequential_times)
        parallel = median(parallel_times)

        speedup = sequential / parallel
        efficiency = speedup / 4 * 100

        self.stdout.write(
            f"Последовательная обработка: {sequential:.3f} с"
        )

        self.stdout.write(
            f"Параллельная обработка: {parallel:.3f} с"
        )

        self.stdout.write(
            f"Ускорение: {speedup:.2f}"
        )

        self.stdout.write(
            f"Эффективность: {efficiency:.2f}%"
        )

        self.stdout.write(
            self.style.SUCCESS("Результаты алгоритмов совпадают.")
        )