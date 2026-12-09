
import pytest

from evaluation.metrics import (
    dcg_at_k,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    evidence_macro_f1
)


QRELS = {
    "A": 2,
    "B": 2,
    "C": 1,
    "D": 0,
    "E": 0,
    "F": 2
}


def test_perfect_ndcg():
    ranked = ["A", "B", "F", "C", "D"]

    assert ndcg_at_k(
        ranked, QRELS
    ) == pytest.approx(1.0)


def test_imperfect_ndcg():
    ranked = ["D", "A", "C", "B", "E"]

    score = ndcg_at_k(ranked, QRELS)

    expected = (
        dcg_at_k([0, 2, 1, 2, 0])
        / dcg_at_k([2, 2, 2, 1, 0])
    )

    assert score == pytest.approx(expected)
    assert 0 < score < 1


def test_precision():
    ranked = ["D", "A", "C", "B", "E"]

    assert precision_at_k(
        ranked, QRELS
    ) == pytest.approx(0.6)


def test_recall():
    ranked = ["D", "A", "C", "B", "E"]

    assert recall_at_k(
        ranked, QRELS
    ) == pytest.approx(0.75)


def test_no_relevant_documents():
    qrels = {"A": 0, "B": 0}

    assert ndcg_at_k(["A", "B"], qrels) == 0
    assert precision_at_k(["A", "B"], qrels) == 0
    assert recall_at_k(["A", "B"], qrels) == 0


def test_empty_ranking():
    assert ndcg_at_k([], QRELS) == 0
    assert precision_at_k([], QRELS) == 0
    assert recall_at_k([], QRELS) == 0


def test_evidence_macro_f1():
    labels = [
        "support",
        "contradict",
        "unknown"
    ]

    assert evidence_macro_f1(
        labels, labels
    ) == pytest.approx(1.0)

