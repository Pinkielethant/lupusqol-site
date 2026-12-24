"""Общий запуск Django из терминала и через python -m lupusqol."""

import os
import sys

from django.core.management import execute_from_command_line


def main():
    """Передать аргументы командной строки диспетчеру Django."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    execute_from_command_line(sys.argv)
