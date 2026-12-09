"""Verify the data, retrieval, and ranking used by a ReviewRadar demo."""
import argparse
import hashlib
import json
import platform
from collections import Counter

import numpy as np

from reviewradar import MODEL, SearchEngine, parse_query, judge, search, search_options


def verify(args):
    engine = SearchEngine(args.data, args.model, args.backend, args.local_only)
    reviews = {row['review_id']: row for row in engine.reviews}
    restaurants = Counter(row['business_id'] for row in engine.reviews)
    if len(engine.reviews) != 9130 or len(restaurants) != 466 or len(reviews) != 9130:
        raise RuntimeError('Unexpected Philadelphia subset size or duplicate review IDs.')
    if args.model == MODEL and engine.vectors.shape != (9130, 384):
        raise RuntimeError('MiniLM did not produce the expected 384-dimensional embeddings.')
    if not np.allclose(np.linalg.norm(engine.vectors, axis=1), 1, atol=1e-5):
        raise RuntimeError('Review embeddings are not normalized.')
    if args.backend == 'faiss' and engine.index.ntotal != len(reviews):
        raise RuntimeError('FAISS does not index every review.')

    _, preferences = parse_query('quiet Italian restaurant with excellent food')
    quiet = next(pref for pref in preferences if pref.property == 'quiet')
    for excerpt, expected in [('It was quiet.', 'support'), ('It was not quiet.', 'contradict'),
                              ('I ordered pizza.', 'unknown')]:
        if judge(excerpt, quiet) != expected:
            raise RuntimeError(f'Unexpected evidence direction for {excerpt!r}.')

    examples = []
    checked = 0
    baseline_orders = []
    for weights in ((1, 0, 5), (5, 0, 1)):
        result = search(engine, 'quiet Italian restaurant with excellent food',
                        weights=dict(zip(('food', 'service', 'atmosphere'), weights, strict=True)))
        if result['cuisine'] != 'Italian' or result['candidates'] != 48 or len(result['weighted']) != 5:
            raise RuntimeError('Unexpected cuisine candidates or result count.')
        baseline_orders.append([row['business_id'] for row in result['baseline']])
        for restaurant in result['weighted']:
            for properties in restaurant['evidence'].values():
                for prop in properties:
                    for direction in ('support', 'contradict'):
                        for evidence in prop[direction]:
                            review = reviews[evidence['review_id']]
                            if review['business_id'] != restaurant['business_id'] or evidence['excerpt'] not in review['clean_text']:
                                raise RuntimeError('A ranked excerpt does not match its original review.')
                            checked += 1
        examples.append(dict(weights=weights, restaurants=[row['name'] for row in result['weighted']]))
    if baseline_orders[0] != baseline_orders[1] or not checked:
        raise RuntimeError('Unexpected baseline ordering or missing review evidence.')
    with args.data.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
    print(json.dumps(dict(model=args.model, backend=args.backend, python=platform.python_version(),
                          operating_system=platform.platform(), processor=platform.processor(),
                          dataset_sha256=digest, review_count=len(reviews), restaurant_count=len(restaurants),
                          evidence_records_checked=checked, demo_examples=examples), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    search_options(parser)
    verify(parser.parse_args())
