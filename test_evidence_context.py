
"""Regression tests for context-aware evidence classification."""

import pytest

from reviewradar import Preference, judge


@pytest.mark.parametrize(
    "aspect,prop,direction,text,expected",
    [
        (
            "atmosphere", "quiet", 1,
            "We could barely hear each other.",
            "contradict"
        ),
        (
            "atmosphere", "quiet", 1,
            "I wish it were quieter.",
            "contradict"
        ),
        (
            "service", "attentive service", 1,
            "The staff were not friendly.",
            "contradict"
        ),
        (
            "atmosphere", "cozy", 1,
            '"Cozy" = shoulder to shoulder dining with strangers.',
            "contradict"
        ),
        (
            "food", "excellent food", 1,
            "Drinks well made and delicious.",
            "unknown"
        ),
        (
            "food", "excellent food", 1,
            "The cocktails were tasty.",
            "unknown"
        ),
        (
            "atmosphere", "quiet", 1,
            "The neighborhood was quiet.",
            "unknown"
        ),
        (
            "food", "excellent food", 1,
            "My colleague got the calamari and said it was tasty.",
            "support"
        ),
        (
            "food", "excellent food", 1,
            "The dressing was bland.",
            "contradict"
        ),
        (
            "atmosphere", "quiet", 1,
            "The restaurant was quiet.",
            "support"
        ),
        (
            "atmosphere", "quiet", -1,
            "We could barely hear each other.",
            "support"
        ),
        (
            "service", "attentive service", 1,
            "The staff were friendly.",
            "support"
        ),
        (
            "food", "excellent food", 1,
            "The food was delicious.",
            "support"
        ),
        (
            "atmosphere", "quiet", 1,
            "It wasn't quiet.",
            "contradict"
        ),
        (
            "atmosphere", "quiet", 1,
            "It wasn't noisy.",
            "support"
        ),
    ]
)
def test_context_evidence(
    aspect, prop, direction, text, expected
):
    preference = Preference(
        aspect=aspect,
        property=prop,
        direction=direction
    )

    assert judge(text, preference) == expected
