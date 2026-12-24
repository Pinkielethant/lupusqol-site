from types import SimpleNamespace

from questions.history import build_history_chart


def test_missing_result_breaks_the_line_but_zero_is_visible():
    visits = [SimpleNamespace(score=value) for value in (0, None, 50, 100)]
    points, segments = build_history_chart(visits)
    assert [point["score"] for point in points] == [0, 50, 100]
    assert segments == [{"start": points[1], "end": points[2]}]
