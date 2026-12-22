"""Reciprocal Rank Fusion."""

from collections.abc import Sequence


def reciprocal_rank_fusion(
    rankings: Sequence[Sequence[int]], k: int = 60
) -> list[tuple[int, float]]:
    """Combine ranked lists of item indices: score(d) = sum of 1 / (k + rank(d)).

    Ranks start at 1. An item missing from a list gets nothing from that list. Ties keep the
    order in which items were first seen.
    """
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda pair: pair[1], reverse=True)
