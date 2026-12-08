
"""Information retrieval evaluation metrics."""

import math

from sklearn.metrics import f1_score


def dcg_at_k(grades, k=5):
    """Discounted cumulative gain."""

    return sum(
        (2 ** grade - 1) / math.log2(i + 2)
        for i, grade in enumerate(grades[:k])
    )


def ndcg_at_k(ranked_ids, qrels, k=5):
    """Normalized discounted cumulative gain.

    ranked_ids: ordered restaurant IDs
    qrels: {restaurant_id: relevance_grade}
    """

    grades = [
        qrels.get(business_id, 0)
        for business_id in ranked_ids[:k]
    ]

    ideal_grades = sorted(
        qrels.values(),
        reverse=True
    )

    dcg = dcg_at_k(grades, k)
    idcg = dcg_at_k(ideal_grades, k)

    return dcg / idcg if idcg > 0 else 0.0


def precision_at_k(ranked_ids, qrels, k=5):
    """Treat relevance grades 1 and 2 as relevant."""

    relevant = sum(
        qrels.get(business_id, 0) > 0
        for business_id in ranked_ids[:k]
    )

    return relevant / k


def recall_at_k(ranked_ids, qrels, k=5):
    """Recall relative to the judged relevance pool."""

    relevant_ids = {
        business_id
        for business_id, grade in qrels.items()
        if grade > 0
    }

    if not relevant_ids:
        return 0.0

    retrieved = set(ranked_ids[:k])

    return len(
        retrieved & relevant_ids
    ) / len(relevant_ids)


def evidence_macro_f1(y_true, y_pred):
    """Macro-F1 for three evidence classes."""

    return f1_score(
        y_true,
        y_pred,
        labels=[
            "support",
            "contradict",
            "unknown"
        ],
        average="macro",
        zero_division=0
    )
