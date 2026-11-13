"""Prepare and score human review of Qwen claims against original Yelp text."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import median
from time import perf_counter

from evaluate import read_csv
from explanations import ComparisonGenerator
from reviewradar import ASPECTS, SearchEngine, search, search_options


def collect(args):
    audit_path = args.output.with_suffix('.json')
    if args.output == audit_path or args.output.exists() or audit_path.exists():
        raise ValueError('Choose a new output path to preserve existing annotations.')
    engine = SearchEngine(args.data, args.model, args.backend, args.local_only)
    generator = ComparisonGenerator(args.rag_model, args.local_only)
    originals = {row['review_id']: row for row in engine.reviews}
    rows = []
    attempts = []
    for query in read_csv(args.queries):
        if query['split'] != args.split:
            continue
        weights = {aspect: float(query[aspect]) for aspect in ASPECTS}
        result = search(engine, query['query'], weights=weights)
        if len(result['weighted']) < 2:
            attempts.append(dict(query_id=query['query_id'], error='Fewer than two restaurants.'))
            continue
        started = perf_counter()
        try:
            generated = generator.generate(result['weighted'][:2])
        except ValueError as error:
            attempts.append(dict(query_id=query['query_id'], error=str(error)))
            continue
        claims = generated['claims']
        attempt = dict(query_id=query['query_id'], generation_ms=1000 * (perf_counter() - started),
                       returned_claims=len(claims), rejected_lines=generated['rejected'])
        if not claims:
            attempt['error'] = 'No cited claim returned.'
        attempts.append(attempt)
        for index, claim in enumerate(claims, 1):
            source = originals.get(claim['review_id'])
            valid = bool(source and claim['excerpt'] in source['clean_text']
                         and claim['business_id'] == source['business_id'])
            rows.append(dict(query_id=query['query_id'], claim_number=index, claim=claim['claim'],
                             restaurant=claim['restaurant'], review_id=claim['review_id'],
                             excerpt=claim['excerpt'], original_review=source['clean_text'] if source else '',
                             citation_valid='yes' if valid else 'no', claim_supported=''))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fields = ('query_id', 'claim_number', 'claim', 'restaurant', 'review_id', 'excerpt',
              'original_review', 'citation_valid', 'claim_supported')
    with args.output.open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    with audit_path.open('x', encoding='utf-8') as stream:
        json.dump(dict(model=args.rag_model, embedding_model=args.model, backend=args.backend,
                       split=args.split, attempts=attempts), stream, indent=2)
    print(f'{len(rows)} returned claims from {len(attempts)} queries.')


def score(path):
    rows = read_csv(path)
    audit = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
    attempts = audit['attempts']
    timed = [attempt for attempt in attempts if 'generation_ms' in attempt]
    success = [attempt for attempt in timed if attempt['returned_claims']]
    labels = [row['claim_supported'].strip().lower() for row in rows]
    if any(label not in ('yes', 'no') for label in labels):
        raise ValueError('Complete claim_supported as yes or no for every row.')
    if len(rows) != sum(attempt['returned_claims'] for attempt in success):
        raise ValueError('The claim table does not match its run metadata.')
    valid = sum(row['citation_valid'] == 'yes' for row in rows)
    supported = sum(row['citation_valid'] == 'yes' and label == 'yes' for row, label in zip(rows, labels))
    return dict(queries=len(attempts), successful_queries=len(success), claims=len(rows),
                rejected_output_lines=sum(len(attempt['rejected_lines']) for attempt in timed),
                citation_validity=valid / len(rows) if rows else None,
                claim_support_rate=supported / len(rows) if rows else None,
                median_warm_generation_ms=median(a['generation_ms'] for a in timed[1:]) if len(timed) > 1 else None,
                failures=dict(Counter(a['error'] for a in attempts if 'error' in a)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    prepare = sub.add_parser('collect')
    search_options(prepare)
    prepare.add_argument('--rag-model', default='Qwen/Qwen2.5-0.5B-Instruct')
    prepare.add_argument('--queries', type=Path, default=Path('evaluation/queries.csv'))
    prepare.add_argument('--split', choices=('dev', 'test'), default='test')
    prepare.add_argument('--output', type=Path, required=True)
    calculate = sub.add_parser('score')
    calculate.add_argument('judgments', type=Path)
    args = parser.parse_args()
    if args.command == 'collect':
        collect(args)
    else:
        print(json.dumps(score(args.judgments), indent=2))
