
"""Context-aware rules for restaurant review evidence."""

import re


FOOD_CONTEXT = re.compile(
    r"\b(?:food|dish(?:es)?|meal|pasta|pizza|salad|"
    r"burger|steak|chicken|beef|pork|fish|seafood|"
    r"calamari|bacon|waffles?|desserts?|bread|"
    r"ingredients?|sauce|dressing|burrata|buratta|"
    r"frittata|entrees?|entrée|appetizers?)\b",
    re.IGNORECASE
)

DRINK_CONTEXT = re.compile(
    r"\b(?:drinks?|cocktails?|wine|beer|coffee|"
    r"latte|cappuccino|martini|beverages?)\b",
    re.IGNORECASE
)

EXTERNAL_CONTEXT = re.compile(
    r"\b(?:neighbou?rhood|street|parking lot|"
    r"surrounding area|traffic)\b",
    re.IGNORECASE
)

VENUE_CONTEXT = re.compile(
    r"\b(?:restaurant|dining room|interior|"
    r"atmosphere|inside|seating area)\b",
    re.IGNORECASE
)


# V2: Noise descriptions attributed to external locations.
EXTERNAL_QUIET = re.compile(
    r"\b(?:neighbou?rhood|street|parking lot|"
    r"surrounding area|traffic)"
    r"(?:\s+(?:around|near|outside|behind|"
    r"in front of)\s+(?:the\s+)?"
    r"(?:restaurant|building|venue|place))?"
    r"\s+(?:was|were|is|are|seemed|felt)"
    r"\s+(?:(?:very|really|quite|relatively|"
    r"extremely)\s+)?"
    r"(?:quiet|peaceful|noisy|loud|tranquil)\b",
    re.IGNORECASE
)


# V2: Negative suitability for quiet dining.
NEGATIVE_QUIET_SUITABILITY = re.compile(
    r"\bnot\s+(?:(?:so|very|really)\s+)?"
    r"(?:great|good|ideal|suitable|recommended)"
    r"\b[^.!?;]{0,120}"
    r"\b(?:quiet|peaceful|tranquil)\s+"
    r"(?:meal|dinner|lunch|conversation|"
    r"experience|evening)\b",
    re.IGNORECASE
)


# V2: Implicit excessive noise.
IMPLICIT_NOISE = re.compile(
    r"\b(?:had to|have to|needed to|"
    r"need to|forced to)\s+"
    r"(?:shout|yell|raise (?:our|their|your) voices)"
    r"\b[^.!?;]{0,60}"
    r"\b(?:hear|talk|communicate|conversation)\b",
    re.IGNORECASE
)


def context_allowed(text, preference):
    """Reject clearly unrelated evidence contexts."""

    if preference.aspect == "food":

        has_food = bool(FOOD_CONTEXT.search(text))
        has_drink = bool(DRINK_CONTEXT.search(text))

        if has_drink and not has_food:
            return False

    if preference.aspect == "atmosphere":

        has_external = bool(EXTERNAL_CONTEXT.search(text))
        has_venue = bool(VENUE_CONTEXT.search(text))

        if has_external and not has_venue:
            return False

    return True


def remove_external_noise_context(text, preference):
    """Remove noise descriptions attributed to external places.

    Only used for classification. Original evidence excerpts
    must remain unchanged.
    """

    if (
        preference.aspect == "atmosphere"
        and preference.property == "quiet"
    ):
        return EXTERNAL_QUIET.sub(" ", text)

    return text


def special_polarity(text, preference):
    """Handle explicit contextual expressions.

    Return:
        1: positive property
       -1: negative property
        None: defer to existing classifier
    """

    prop = preference.property
    text = text.casefold()

    if prop == "quiet":

        # V2: Long-distance negative suitability.
        if NEGATIVE_QUIET_SUITABILITY.search(text):
            return -1

        # V2: Implicit excessive noise.
        if IMPLICIT_NOISE.search(text):
            return -1

        # Difficulty hearing.
        if re.search(
            r"\b(?:barely|hardly|couldn't|could not|"
            r"can't|cannot)\s+hear\b",
            text
        ):
            return -1

        # Desire for a quieter environment.
        if re.search(
            r"\bwish\b[^.!?;]{0,60}\bquieter\b",
            text
        ):
            return -1

        # Easy conversation.
        if re.search(
            r"\b(?:easily|clearly)\s+hear each other\b",
            text
        ):
            return 1

    if prop == "attentive service":

        if re.search(
            r"\b(?:staff|servers?|waiters?|waitresses?)"
            r"\s+(?:was|were|is|are)\s+"
            r"(?:not|never)\s+friendly\b",
            text
        ):
            return -1

        if re.search(
            r"\b(?:staff|servers?|waiters?|waitresses?)"
            r"\s+(?:was|were|is|are)\s+friendly\b",
            text
        ):
            return 1

    if prop == "cozy":

        if re.search(
            r"\b(?:shoulder[\s-]+to[\s-]+shoulder|"
            r"packed like sardines|no elbow room)\b",
            text
        ):
            return -1

    return None
