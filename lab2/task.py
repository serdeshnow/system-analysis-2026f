"""Согласование двух кластерных ранжировок по учебной методичке."""

import json
from ast import literal_eval
from itertools import combinations
from pathlib import Path


def _ranks(source: str) -> dict:
    try:
        ranking = json.loads(source)
    except json.JSONDecodeError:
        # В исходной ранжировке B есть лишняя запятая внутри списка.
        ranking = literal_eval(source)

    if not isinstance(ranking, list):
        raise ValueError("Ранжировка должна быть списком.")
    ranks = {}
    for rank, block in enumerate(ranking):
        members = block if isinstance(block, list) else [block]
        if not members:
            raise ValueError("Группа равных объектов не может быть пустой.")
        for member in members:
            if type(member) not in (int, str) or member in ranks:
                raise ValueError("Идентификаторы должны быть уникальными целыми числами или строками.")
            ranks[member] = rank
    return ranks


def main(a: str, b: str) -> list:
    """Вернуть согласованную ранжировку с вложенными списками для групп."""
    rank_a, rank_b = _ranks(a), _ranks(b)
    if rank_a.keys() != rank_b.keys():
        raise ValueError("Обе ранжировки должны содержать одни и те же объекты.")

    equal = {item: [] for item in rank_a}
    for left, right in combinations(rank_a, 2):
        delta_a = rank_a[right] - rank_a[left]
        delta_b = rank_b[right] - rank_b[left]
        if delta_a * delta_b < 0 or delta_a == delta_b == 0:
            equal[left].append(right)
            equal[right].append(left)

    groups = []
    remaining = set(rank_a)
    for representative in rank_a:
        if representative not in remaining:
            continue
        remaining.remove(representative)
        group = [representative]
        pending = [representative]
        while pending:
            for neighbor in equal[pending.pop()]:
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    group.append(neighbor)
                    pending.append(neighbor)
        groups.append(group)

    # Между разными компонентами строгие направления согласованы,
    # поэтому лексикографический порядок рангов даёт тот же порядок, что и граф.
    groups.sort(key=lambda group: (rank_a[group[0]], rank_b[group[0]]))
    return [
        group[0] if len(group) == 1 else sorted(group, key=lambda item: (isinstance(item, str), item))
        for group in groups
    ]


if __name__ == "__main__":
    resources = Path(__file__).resolve().parent
    a = (resources / "Ранжировка  A.json").read_text(encoding="utf-8")
    b = (resources / "Ранжировка  B.json").read_text(encoding="utf-8")
    expected = json.loads(
        (resources / "Согласованная кластерная ранжировка AB.json").read_text(encoding="utf-8")
    )
    result = main(a, b)
    assert result == expected, result
    print(json.dumps(result, ensure_ascii=False))
