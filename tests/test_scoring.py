from questions.scoring import calculate_score


def test_control_example():
    scores = [4, 3, 2, 4, 4, 3, 3, 1]

    result = calculate_score(scores)

    assert result == 75


def test_zero_score():
    scores = [0] * 8

    result = calculate_score(scores)

    assert result == 0


def test_empty_scores():
    result = calculate_score([])

    assert result is None


def test_scale_with_exactly_half_numeric_answers():
    assert calculate_score([2, None]) == 50


def test_scale_with_fewer_than_half_numeric_answers():
    assert calculate_score([4, 2, None, None, None]) is None


def test_zero_counts_as_numeric_answer():
    assert calculate_score([0, None]) == 0
