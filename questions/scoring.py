def calculate_score(scores):
    if len(scores) == 0:
        return None

    total = sum(scores)
    maximum = len(scores) * 4

    return total / maximum * 100