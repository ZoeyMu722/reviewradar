
"""Rank fusion for hybrid information retrieval."""

import math

from collections import defaultdict


def reciprocal_rank_fusion(
    rankings,
    k=60,
    weights=None
):
    """Fuse multiple ranked document lists.

    Parameters
    ----------
    rankings:
        List of ranked document ID lists.

    k:
        Positive smoothing constant.

    weights:
        Optional non-negative weight for each ranking.

    Returns
    -------
    list[tuple]:
        Document IDs and fused scores,
        sorted in descending score order.
    """

    if not math.isfinite(k) or k <= 0:
        raise ValueError("k must be positive and finite")

    if not rankings:
        return []

    if weights is None:
        weights = [1.0] * len(rankings)

    if len(weights) != len(rankings):
        raise ValueError(
            "One weight is required for each ranking"
        )

    if any(
        not math.isfinite(w) or w < 0
        for w in weights
    ):
        raise ValueError(
            "Weights must be finite and non-negative"
        )

    if sum(weights) <= 0:
        raise ValueError(
            "At least one weight must be positive"
        )

    scores = defaultdict(float)

    for ranking, weight in zip(rankings, weights):

        if weight == 0:
            continue

        seen = set()

        for rank, doc_id in enumerate(
            ranking,
            start=1
        ):

            if doc_id in seen:
                continue

            seen.add(doc_id)

            scores[doc_id] += (
                weight / (k + rank)
            )

    return sorted(
        scores.items(),
        key=lambda item: (
            -item[1],
            str(item[0])
        )
    )
