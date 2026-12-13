def build_history_chart(results):
    points = []
    segments = []
    previous_point = None
    count = len(results)

    for index, result in enumerate(results):
        if count == 1:
            x = 310
        else:
            x = 50 + index * 520 / (count - 1)

        if result.score is None:
            previous_point = None
            continue

        y = 200 - result.score * 1.8

        point = {
            "x": x,
            "y": y,
            "score": result.score,
        }

        points.append(point)

        if previous_point is not None:
            segments.append({
                "start": previous_point,
                "end": point,
            })

        previous_point = point

    return points, segments