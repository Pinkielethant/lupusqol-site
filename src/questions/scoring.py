def calculate_score(scores):
    """Вернуть балл от 0 до 100 при наличии хотя бы половины числовых ответов."""
    numeric_scores = []
    for score in scores:
        # Ноль — полноценный ответ. Пропуски учитываются только при проверке полноты.
        if score is not None:
            numeric_scores.append(score)
    if not numeric_scores:
        return None
    if len(numeric_scores) * 2 < len(scores):
        return None
    total = sum(numeric_scores)
    maximum = len(numeric_scores) * 4
    return total / maximum * 100
