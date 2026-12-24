"""Изолированная база в памяти для pytest без локального PostgreSQL."""

from .base import *  # noqa: F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
