import unittest

from reviewradar import Preference, judge, parse_query, rank


class EvidenceTests(unittest.TestCase):
    quiet = Preference('atmosphere', 'quiet', 1)

    def test_negated_phrases(self):
        cases = [
            ("We couldn't hear each other.", 'contradict'),
            ("We couldn’t even hear each other.", 'contradict'),
            ("We cannot hear each other.", 'contradict'),
            ("It wasn’t particularly loud.", 'support'),
            ("We could hear each other.", 'support'),
            ("It wasn't cheap, and it was loud.", 'contradict'),
            ("It was quiet downstairs and loud upstairs.", 'unknown'),
        ]
        for statement, expected in cases:
            with self.subTest(statement=statement):
                self.assertEqual(judge(statement, self.quiet), expected)

    def test_query_direction(self):
        cuisine, preferences = parse_query("Italian place that isn’t too loud")
        self.assertEqual(cuisine, 'Italian')
        self.assertEqual(preferences, [self.quiet])

    def test_weighted_rank_and_verbatim_citations(self):
        candidates = {}
        for name, text, similarity in [
            ('A', 'We couldn’t hear each other.', 0.95),
            ('B', 'We could hear each other.', 0.80),
        ]:
            candidates[name] = [dict(review_id=name, business_name=name,
                                     clean_text=text, similarity=similarity)]
        baseline, weighted = rank(candidates, [self.quiet], {'atmosphere': 1})
        self.assertEqual([r['name'] for r in baseline], ['A', 'B'])
        self.assertEqual([r['name'] for r in weighted], ['B', 'A'])
        for restaurant, direction in zip(weighted, ['support', 'contradict']):
            evidence = restaurant['evidence']['atmosphere'][0][direction]
            source = candidates[restaurant['name']][0]
            self.assertEqual(evidence, [dict(review_id=source['review_id'],
                                            excerpt=source['clean_text'])])


if __name__ == '__main__':
    unittest.main()
