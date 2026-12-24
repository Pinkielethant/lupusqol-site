from pathlib import Path

import cv2
from django.core.management.base import BaseCommand, CommandError

from questions.scan_processing.alignment import align_document
from questions.scan_processing.preprocessing import (
    binarize_image,
    grayscale_image,
    remove_noise,
)


class Command(BaseCommand):
    help = "Предварительная обработка изображения анкеты"

    def add_arguments(self, parser):
        parser.add_argument("image_path")

    def handle(self, *args, **options):
        image = cv2.imread(options["image_path"])
        if image is None:
            raise CommandError("Не удалось загрузить изображение.")
        image_path = Path(options["image_path"])
        output_dir = image_path.parent / image_path.stem
        output_dir.mkdir(parents=True, exist_ok=True)
        gray = grayscale_image(image)
        blurred = remove_noise(gray)
        binary = binarize_image(blurred)
        try:
            aligned = align_document(image, binary)
        except ValueError as error:
            raise CommandError(str(error)) from error
        aligned_gray = grayscale_image(aligned)
        aligned_blurred = remove_noise(aligned_gray)
        aligned_binary = binarize_image(aligned_blurred)
        cv2.imwrite(str(output_dir / "gray.png"), gray)
        cv2.imwrite(str(output_dir / "blurred.png"), blurred)
        cv2.imwrite(str(output_dir / "binary.png"), binary)
        cv2.imwrite(str(output_dir / "aligned.png"), aligned)
        cv2.imwrite(
            str(output_dir / "aligned_binary.png"),
            aligned_binary,
        )
        self.stdout.write(self.style.SUCCESS("Обработка изображения завершена."))
