from django.db import migrations


def copy_legacy_scale_scores(apps, schema_editor):
    Submission = apps.get_model("questions", "Submission")
    Scale = apps.get_model("questions", "Scale")
    SubmissionScaleResult = apps.get_model("questions", "SubmissionScaleResult")

    db_alias = schema_editor.connection.alias

    submissions = Submission.objects.using(db_alias).filter(
        questionnaire__title="LupusQoL",
        questionnaire__version="prototype-1",
    )

    for submission in submissions.iterator():
        scale = Scale.objects.using(db_alias).get(
            questionnaire_id=submission.questionnaire_id,
            name="Физическое здоровье",
        )

        SubmissionScaleResult.objects.using(db_alias).get_or_create(
            submission_id=submission.pk,
            scale_id=scale.pk,
            defaults={"score": submission.score},
        )


class Migration(migrations.Migration):
    dependencies = [
        ("questions", "0006_submissionscaleresult"),
    ]

    operations = [
        migrations.RunPython(copy_legacy_scale_scores, migrations.RunPython.noop),
    ]