"""Настройки запуска. Для автономных тестов PostgreSQL не требуется."""

import os

from .base import *  # noqa: F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        **{key: os.environ[f"DB_{key}"] for key in ("NAME", "USER", "PASSWORD", "HOST", "PORT")},
    }
}
