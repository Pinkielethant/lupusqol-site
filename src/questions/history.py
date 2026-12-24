def build_history_chart(results):
    """Разместить визиты в порядке поступления и разорвать линию в местах пропусков."""
    points = []
    segments = []
    previous_point = None
    count = len(results)
    for index, result in enumerate(results):
        x = 310 if count == 1 else 50 + index * 520 / (count - 1)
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
            segments.append(
                {
                    "start": previous_point,
                    "end": point,
                }
            )
        previous_point = point
    return points, segments


def build_patient_charts(results):
    """Сгруппировать результаты по ID шкалы с сохранением порядка визитов."""
    grouped_results = {}
    for result in results:
        scale_id = result.scale_id
        if scale_id not in grouped_results:
            grouped_results[scale_id] = []
        grouped_results[scale_id].append(result)
    charts = []
    for scale_results in grouped_results.values():
        scale = scale_results[0].scale
        points, segments = build_history_chart(scale_results)
        charts.append(
            {
                "name": scale.name,
                "version": scale.questionnaire.version,
                "points": points,
                "segments": segments,
                "results": scale_results,
            }
        )
    return charts
