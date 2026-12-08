"""End-to-end checks that run without downloading MiniLM, FAISS or Qwen."""
import csv
import hashlib
import json
import tempfile
import threading
import unittest
from http.server import HTTPServer
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import numpy as np

import annotation_agreement
import evaluate
import prepare_data
from explanations import build_evidence, parse_claims
from reviewradar import Preference, SearchEngine, judge, parse_query, rank, search

REVIEWS = [
    ('b1', 'Quiet Trattoria', 'Restaurants, Italian', 'r01', 'It was quiet and the pasta was delicious.'),
    ('b1', 'Quiet Trattoria', 'Restaurants, Italian', 'r02', 'Easy to talk; friendly staff.'),
    ('b2', 'Loud Pizzeria', 'Restaurants, Italian, Pizza', 'r03', 'Way too loud, but tasty food.'),
    ('b2', 'Loud Pizzeria', 'Restaurants, Italian, Pizza', 'r04', 'We could barely hear each other.'),
    ('b3', 'Noodle House', 'Restaurants, Chinese', 'r05', 'Quick service and flavorful noodles.'),
    ('b3', 'Noodle House', 'Restaurants, Chinese', 'r06', 'Long wait but great food.'),
]


def fake_encode(self, texts):
    """Deterministic unit vectors, so tests never load a model."""
    rows = [np.frombuffer(hashlib.sha256(text.encode()).digest(), dtype=np.uint8)[:16].astype(np.float32)
            for text in texts]
    vectors = np.vstack(rows) - 127.5
    return (vectors / np.linalg.norm(vectors, axis=1, keepdims=True)).astype(np.float32)


class EngineCase(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / 'reviews.csv'
        with self.path.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['business_id', 'business_name', 'city', 'categories', 'review_id', 'clean_text'])
            for business, name, categories, review, text in REVIEWS:
                writer.writerow([business, name, 'Philadelphia', categories, review, text])
        patcher = mock.patch.object(SearchEngine, 'encode', fake_encode)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.directory.cleanup)
        self.engine = SearchEngine(self.path, backend='numpy')


class NegationTests(unittest.TestCase):
    def test_extra_negators_and_intensifiers(self):
        quiet = Preference('atmosphere', 'quiet', 1)
        food = Preference('food', 'excellent food', 1)
        cases = [
            ('We could barely hear each other.', quiet, 'contradict'),
            ('We could hardly hear each other.', quiet, 'contradict'),
            ('It is not that loud.', quiet, 'support'),
            ('It was not so loud.', quiet, 'support'),
            ('Nothing tasty here.', food, 'contradict'),
            ('Not only delicious, also cheap.', food, 'support'),
            ('I know delicious when I see it.', food, 'support'),
        ]
        for statement, preference, expected in cases:
            with self.subTest(statement=statement):
                self.assertEqual(judge(statement, preference), expected)

    def test_every_evaluation_query_parses_its_weighted_aspects(self):
        path = Path(__file__).with_name('evaluation') / 'queries.csv'
        if not path.exists():
            self.skipTest('evaluation/queries.csv is not present')
        for row in evaluate.read_csv(path):
            cuisine, preferences = parse_query(row['query'])
            aspects = {pref.aspect for pref in preferences}
            with self.subTest(query=row['query_id']):
                self.assertIsNotNone(cuisine)
                self.assertTrue(all(pref.direction == 1 for pref in preferences))
                for aspect in ('food', 'service', 'atmosphere'):
                    if float(row[aspect]) > 0:
                        self.assertIn(aspect, aspects)


class EngineTests(EngineCase):
    def test_cuisines_and_cache(self):
        self.assertEqual(self.engine.cuisines, ['Chinese', 'Italian', 'Pizza'])
        cached = list((self.path.parent / '.reviewradar-cache').glob('*.npy'))
        self.assertEqual(len(cached), 1)
        # Loading from cache must not re-encode the corpus.
        with mock.patch.object(SearchEngine, 'encode', side_effect=AssertionError('cache ignored')):
            again = SearchEngine(self.path, backend='numpy')
        np.testing.assert_array_equal(again.vectors, self.engine.vectors)

    def test_stale_cache_is_rebuilt(self):
        cache = next((self.path.parent / '.reviewradar-cache').glob('*.npy'))
        np.save(cache, np.zeros((2, 16), dtype=np.float32))
        rebuilt = SearchEngine(self.path, backend='numpy')
        self.assertEqual(rebuilt.vectors.shape, (len(REVIEWS), 16))

    def test_retrieve_order_matches_reference_sort(self):
        query = 'quiet Italian restaurant'
        _, _, candidates = self.engine.retrieve(query)
        scores = self.engine.vectors @ fake_encode(None, [query])[0]
        reference = sorted(range(len(REVIEWS)), key=lambda i: (-scores[i], self.engine.reviews[i]['review_id']))
        expected = {}
        for index in reference:
            row = self.engine.reviews[index]
            if 'italian' in row['categories'].casefold():
                expected.setdefault(row['business_id'], []).append(row['review_id'])
        self.assertEqual({key: [r['review_id'] for r in rows] for key, rows in candidates.items()}, expected)

    def test_search_filters_cuisine_and_ranks_by_evidence(self):
        result = search(self.engine, 'quiet Italian restaurant', weights={'food': 0, 'service': 0, 'atmosphere': 1})
        self.assertEqual(result['cuisine'], 'Italian')
        self.assertEqual(result['candidates'], 2)
        self.assertEqual([row['name'] for row in result['weighted']], ['Quiet Trattoria', 'Loud Pizzeria'])
        loud = result['weighted'][1]['evidence']['atmosphere'][0]
        self.assertEqual(loud['status'], 'contradict')

    def test_any_cuisine_and_invalid_weights(self):
        self.assertEqual(search(self.engine, 'quick service', 'Any cuisine')['candidates'], 3)
        for bad in (-1, float('nan'), float('inf')):
            with self.subTest(weight=bad), self.assertRaises(ValueError):
                search(self.engine, 'quiet', weights={'food': 1, 'service': 1, 'atmosphere': bad})
        with self.assertRaises(ValueError):
            search(self.engine, '   ')

    def test_zero_weights_fall_back_to_similarity(self):
        _, preferences, candidates = self.engine.retrieve('quiet Italian')
        baseline, weighted = rank(candidates, preferences, {'food': 1, 'service': 1, 'atmosphere': 0})
        self.assertEqual([r['business_id'] for r in baseline], [r['business_id'] for r in weighted])
        self.assertEqual(weighted[0]['normalized_weights'], {})


class ExplanationTests(unittest.TestCase):
    restaurants = [
        dict(name='Cafe Blue', business_id='b1', evidence={'atmosphere': [dict(
            property='quiet', direction=1, support=[dict(review_id='r1', excerpt='It was quiet.')], contradict=[])]}),
        dict(name='Red Door', business_id='b2', evidence={'atmosphere': [dict(
            property='quiet', direction=1, support=[], contradict=[dict(review_id='r2', excerpt='Too loud.')])]}),
    ]

    def test_parse_formats_and_rejections(self):
        evidence = build_evidence(self.restaurants)
        self.assertEqual([item['key'] for item in evidence], ['E1', 'E2'])
        text = '\n'.join([
            '- **E1**: A reviewer found Cafe Blue quiet.',
            'E9: Unknown evidence.',
            'E2: Unlike Cafe Blue, this place is loud.',
            'Some preamble without an ID.',
            '[E2] A reviewer called it too loud.',
            'E1: A third claim is over the limit.',
        ])
        result = parse_claims(text, evidence, self.restaurants)
        self.assertEqual([c['claim'] for c in result['claims']],
                         ['A reviewer found Cafe Blue quiet.', 'A reviewer called it too loud.'])
        self.assertEqual([c['review_id'] for c in result['claims']], ['r1', 'r2'])
        self.assertEqual(len(result['rejected']), 4)

    def test_no_evidence(self):
        empty = [dict(name='A', business_id='a', evidence={}), dict(name='B', business_id='b', evidence={})]
        with self.assertRaises(ValueError):
            build_evidence(empty)


class EvaluationTests(unittest.TestCase):
    def test_ndcg_and_bootstrap(self):
        runs = [dict(query_id='q1', baseline=['a', 'b'], weighted=['b', 'a']),
                dict(query_id='q2', baseline=['c'], weighted=['c'])]
        judgments = [dict(query_id='q1', business_id='a', relevance='0', insufficient_evidence='no'),
                     dict(query_id='q1', business_id='b', relevance=' 2 ', insufficient_evidence='Yes'),
                     dict(query_id='q2', business_id='c', relevance='0', insufficient_evidence='no')]
        result = evaluate.score(runs, judgments)
        self.assertAlmostEqual(result['mean_ndcg_at_5']['weighted'], 0.5)
        self.assertAlmostEqual(result['per_query'][0]['baseline'], (3 / np.log2(3)) / 3)
        self.assertEqual(result['weighted_outcomes'], dict(win=1, tie=1, loss=0))
        self.assertEqual(result['zero_idcg_queries'], 1)
        low, high = result['paired_bootstrap_95_ci']
        self.assertLessEqual(low, high)

    def test_missing_label_is_rejected(self):
        runs = [dict(query_id='q1', baseline=['a'], weighted=['a'])]
        with self.assertRaises(ValueError):
            evaluate.score(runs, [])

    def test_agreement(self):
        first = {('q', str(i)): (i % 3, 'no') for i in range(9)}
        same = annotation_agreement.compare(first, dict(first))
        self.assertEqual(same['relevance_exact_agreement'], 1)
        self.assertAlmostEqual(same['relevance_quadratic_weighted_kappa'], 1)
        flipped = {key: (2 - grade, flag) for key, (grade, flag) in first.items()}
        self.assertLess(annotation_agreement.compare(first, flipped)['relevance_quadratic_weighted_kappa'], 0)


class PrepareDataTests(unittest.TestCase):
    def test_reproducible_subset(self):
        businesses = [dict(business_id=f'b{i}', name=f'Place {i}', city='Philadelphia', state='PA',
                           categories='Restaurants, Italian', review_count='5.0') for i in range(4)]
        businesses.append(dict(business_id='x', name='Elsewhere', city='Pittsburgh', state='PA',
                               categories='Restaurants', review_count='50'))
        reviews = [dict(business_id=f'b{i % 4}', review_id=f'r{i:02d}', text=f'Review {i}', stars='4',
                        date='2020-01-01') for i in range(20)]
        with tempfile.TemporaryDirectory() as directory:
            outputs = []
            for name in ('one.csv', 'two.csv'):
                output = Path(directory) / name
                with mock.patch('builtins.print'):
                    prepare_data.build_subset(iter(businesses), iter(reviews), output, 2, 6, 547, 'test')
                outputs.append(output.read_text(encoding='utf-8'))
                manifest = json.loads(output.with_suffix('.manifest.json').read_text(encoding='utf-8'))
                self.assertEqual((manifest['businesses'], manifest['reviews']), (2, 6))
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(len(outputs[0].strip().splitlines()), 7)
            self.assertEqual([p.name for p in Path(directory).iterdir() if p.suffix == '.tmp'], [])


class HttpTests(EngineCase):
    def setUp(self):
        super().setUp()
        import app
        captured = {}

        class Server(HTTPServer):
            def __init__(self, address, handler):
                super().__init__(('127.0.0.1', 0), handler)
                captured['server'] = self

            def serve_forever(self, *args, **kwargs):
                captured['ready'].set()
                super().serve_forever(*args, **kwargs)

        captured['ready'] = threading.Event()
        quiet_log = mock.patch('http.server.BaseHTTPRequestHandler.log_message')
        quiet_log.start()
        self.addCleanup(quiet_log.stop)
        with mock.patch.object(app, 'HTTPServer', Server), mock.patch('builtins.print'):
            thread = threading.Thread(target=app.serve, args=(self.engine, 0), daemon=True)
            thread.start()
            captured['ready'].wait(5)
        self.server = captured['server']
        self.addCleanup(self.server.shutdown)
        self.base = f'http://127.0.0.1:{self.server.server_port}'

    def post(self, path, payload):
        request = Request(self.base + path, json.dumps(payload).encode(), {'Content-Type': 'application/json'})
        try:
            with urlopen(request, timeout=5) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            return error.code, json.load(error)

    def test_endpoints(self):
        with urlopen(self.base + '/', timeout=5) as response:
            self.assertIn(b'ReviewRadar', response.read())
        with urlopen(self.base + '/api/cuisines', timeout=5) as response:
            self.assertEqual(json.load(response), ['Chinese', 'Italian', 'Pizza'])
        status, body = self.post('/api/search', dict(query='quiet Italian', cuisine='Auto',
                                                     weights=dict(food=1, service=1, atmosphere=5)))
        self.assertEqual(status, 200)
        self.assertEqual(body['weighted'][0]['name'], 'Quiet Trattoria')
        self.assertNotIn('comparison_token', body)
        for payload in (dict(query='x', cuisine='Klingon'), dict(query='x', weights=dict(food='nan')),
                        dict(query=7), ['not', 'an', 'object']):
            with self.subTest(payload=payload):
                self.assertEqual(self.post('/api/search', payload)[0], 400)
        self.assertEqual(self.post('/api/explain', dict(token='x'))[0], 400)


if __name__ == '__main__':
    unittest.main()
