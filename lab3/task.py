"""Нечёткий регулятор нагрева Мамдани с методом первого максимума."""

import json
from ast import literal_eval
from math import ceil, floor, isfinite
from pathlib import Path


def _terms(source: str) -> dict:
    (terms,) = json.loads(source).values()
    curves = {}
    for term in terms:
        name = term["id"]
        points = sorted(term["points"], key=lambda point: point[0])
        if not points or name in curves:
            raise ValueError("Для каждого уникального терма нужен непустой список точек.")
        if any(not isfinite(x) or not 0 <= y <= 1 for x, y in points):
            raise ValueError("Координаты должны быть конечными, а степени принадлежности — в [0, 1].")
        curves[name] = points
    return curves


def _membership(points: list, value: float) -> float:
    # Повторный x задаёт вертикальную грань, например подъём от 0 до 1 в начале шкалы.
    heights = [y for x, y in points if x == value]
    if heights:
        return max(heights)

    for (left, low), (right, high) in zip(points, points[1:]):
        if left < value < right:
            return low + (high - low) * (value - left) / (right - left)
    return 0.0


def main(temperature_terms: str, heating_terms: str, rules: str, temperature: float) -> float:
    """Вернуть первую команду на сетке с шагом 0.1, близкую к глобальному максимуму."""
    input_curves = _terms(temperature_terms)
    output_curves = _terms(heating_terms)
    if not isfinite(temperature) or not output_curves:
        raise ValueError("Нужны конечная температура и хотя бы один выходной терм.")

    try:
        rule_pairs = json.loads(rules)
    except json.JSONDecodeError:
        # В исходном файле правил строки записаны в одинарных кавычках.
        rule_pairs = literal_eval(rules)

    activated = []
    for condition, conclusion in rule_pairs:
        if condition == "нормально" and condition not in input_curves and "комфортно" in input_curves:
            condition = "комфортно"
        activation = _membership(input_curves[condition], temperature)
        activated.append((activation, output_curves[conclusion]))

    # Границы шкалы задаются выходными функциями. В разборе это 0..20, в JSON — 0..26.
    start = ceil(10 * min(points[0][0] for points in output_curves.values()))
    stop = floor(10 * max(points[-1][0] for points in output_curves.values()))
    heights = [
        max((min(alpha, _membership(points, step / 10)) for alpha, points in activated), default=0.0)
        for step in range(start, stop + 1)
    ]
    peak = max(heights, default=0.0)
    tolerance = 0.001
    if peak <= tolerance:
        raise ValueError("Команда нагрева не определена для этой температуры.")
    first_maximum = next(step for step, height in enumerate(heights, start) if peak - height <= tolerance)
    return first_maximum / 10


if __name__ == "__main__":
    resources = Path(__file__).resolve().parent
    temperature_terms = (resources / "функции-принадлежности-температуры.json").read_text(encoding="utf-8")
    heating_terms = (resources / "функции-принадлежности-управление.json").read_text(encoding="utf-8")
    rules = (resources / "функция-отображения.json").read_text(encoding="utf-8")
    result = main(temperature_terms, heating_terms, rules, 19.0)
    assert result == 16.8, result
    print(result)
