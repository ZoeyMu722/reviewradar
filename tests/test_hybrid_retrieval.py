
"""Unit tests for reciprocal rank fusion."""

import pytest

from hybrid_retrieval import reciprocal_rank_fusion


def test_single_ranking():

    result = reciprocal_rank_fusion([
        ["A", "B", "C"]
    ])

    assert [doc for doc, _ in result] == [
        "A", "B", "C"
    ]


def test_consensus_ranking():

    result = reciprocal_rank_fusion([
        ["A", "B", "D", "E", "C"],
        ["C", "B", "E", "D", "A"]
    ])

    assert result[0][0] == "B"


def test_exact_score():

    result = dict(
        reciprocal_rank_fusion([
            ["A", "B"],
            ["B", "A"]
        ])
    )

    expected = 1 / 61 + 1 / 62

    assert result["A"] == pytest.approx(expected)
    assert result["B"] == pytest.approx(expected)


def test_disjoint_rankings():

    result = reciprocal_rank_fusion([
        ["A", "B"],
        ["C", "D"]
    ])

    assert len(result) == 4

    assert set(
        doc for doc, _ in result
    ) == {"A", "B", "C", "D"}


def test_weighted_ranking():

    result = reciprocal_rank_fusion(
        [
            ["A", "B"],
            ["B", "A"]
        ],
        weights=[0.8, 0.2]
    )

    assert result[0][0] == "A"


def test_zero_weight():

    result = reciprocal_rank_fusion(
        [
            ["A", "B"],
            ["C", "D"]
        ],
        weights=[1, 0]
    )

    assert [doc for doc, _ in result] == [
        "A", "B"
    ]


def test_duplicate_documents():

    result = dict(
        reciprocal_rank_fusion([
            ["A", "A", "B"]
        ])
    )

    assert result["A"] == pytest.approx(1 / 61)


def test_empty_rankings():

    assert reciprocal_rank_fusion([]) == []
    assert reciprocal_rank_fusion([[], []]) == []


@pytest.mark.parametrize("k", [0, -1, float("nan")])
def test_invalid_k(k):

    with pytest.raises(ValueError):

        reciprocal_rank_fusion(
            [["A"]],
            k=k
        )


@pytest.mark.parametrize(
    "weights",
    [
        [1],
        [-1, 1],
        [0, 0],
        [float("inf"), 1]
    ]
)
def test_invalid_weights(weights):

    with pytest.raises(ValueError):

        reciprocal_rank_fusion(
            [["A"], ["B"]],
            weights=weights
        )
