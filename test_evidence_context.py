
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

        # ==========================================
        # V2: Long-distance negation
        # ==========================================
        (
                "atmosphere", "quiet", 1,
                "Not great for a peaceful meal.",
                "contradict"
        ),
        (
                "atmosphere", "quiet", 1,
                "Not ideal if you want a quiet dinner.",
                "contradict"
        ),
        (
                "atmosphere", "quiet", 1,
                "not so great if you are seated near it "
                "with the intention of having a peaceful meal.",
                "contradict"
        ),

        # ==========================================
        # V2: Implicit noise
        # ==========================================
        (
                "atmosphere", "quiet", 1,
                "We had to shout to hear each other.",
                "contradict"
        ),
        (
                "atmosphere", "quiet", 1,
                "This place is extremely loud!",
                "contradict"
        ),

        # ==========================================
        # V2: Aspect attribution
        # ==========================================
        (
                "atmosphere", "quiet", 1,
                "The neighborhood around the restaurant was quiet.",
                "unknown"
        ),
        (
                "atmosphere", "quiet", 1,
                "The street outside the restaurant was quiet.",
                "unknown"
        ),
        (
                "atmosphere", "quiet", 1,
                "The street was noisy, but the dining room was quiet.",
                "support"
        ),
        (
                "atmosphere", "quiet", 1,
                "The neighborhood was quiet, but the restaurant was loud.",
                "contradict"
        ),

        # ==========================================
        # V2: Positive evidence and negation scope
        # ==========================================
        (
                "atmosphere", "quiet", 1,
                "This makes the environment much more relaxed and quiet.",
                "support"
        ),
        (
                "atmosphere", "quiet", 1,
                "The restaurant was not only quiet but also comfortable.",
                "support"
        ),
        (
                "atmosphere", "quiet", 1,
                "The food was not bad, and the restaurant was quiet.",
                "support"
        ),

        # ==========================================
        # V2: Reverse preference direction
        # ==========================================
        (
                "atmosphere", "quiet", -1,
                "The restaurant was quiet.",
                "contradict"
        ),
        (
                "atmosphere", "quiet", -1,
                "Not ideal for a peaceful dinner.",
                "support"
        ),
        (
                "atmosphere", "quiet", -1,
                "The neighborhood around the restaurant was quiet.",
                "unknown"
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
