"""Публичные обработчики для маршрутов Django."""

from .dashboard import doctor_dashboard
from .patients import patient_detail, patient_list
from .questionnaire import doctor_questionnaire, questionnaire_page, questionnaire_sent
from .scans import scan_confirm, scan_upload
from .submissions import attach_patient, submission_detail

__all__ = [
    "attach_patient",
    "doctor_dashboard",
    "doctor_questionnaire",
    "patient_detail",
    "patient_list",
    "questionnaire_page",
    "questionnaire_sent",
    "scan_confirm",
    "scan_upload",
    "submission_detail",
]
