"""Negation words and intensifiers that the keyword rules must handle."""
import pytest

from reviewradar import Preference, judge, parse_query

QUIET = Preference('atmosphere', 'quiet', 1)
FOOD = Preference('food', 'excellent food', 1)
FAST = Preference('service', 'fast service', 1)


@pytest.mark.parametrize('statement, preference, expected', [
    ('We could barely hear each other.', QUIET, 'contradict'),
    ('We could hardly hear each other.', QUIET, 'contradict'),
    ('It is not that loud.', QUIET, 'support'),
    ('It was not so loud.', QUIET, 'support'),
    ('It was not too loud.', QUIET, 'support'),
    ('Nothing tasty here.', FOOD, 'contradict'),
    ('The pasta was hardly tasty.', FOOD, 'contradict'),
    ('The food was barely delicious.', FOOD, 'contradict'),
    ('Not only delicious, the pasta was cheap.', FOOD, 'support'),
    ('I know delicious pasta when I see it.', FOOD, 'support'),
    ('There was no long wait.', FAST, 'support'),
])
def test_negation(statement, preference, expected):
    assert judge(statement, preference) == expected


def test_query_negation_sets_direction():
    _, preferences = parse_query('Italian place that is not that loud')
    assert preferences == [QUIET]
