"""Create blinded restaurant judgments and score completed ReviewRadar evaluations."""
import argparse
import csv
import json
import math
import random
from collections import Counter
from pathlib import Path
from statistics import median, quantiles
from time import perf_counter

from reviewradar import ASPECTS, SearchEngine, judge, parse_query, rank, search_options, statements


def pool(engine, queries, output, split='test'):
    rng = random.Random(547)
    judgments = []
    runs = []
    seen = set()
    for query in queries:
        identifier = query['query_id']
        if identifier in seen:
            raise ValueError(f'Duplicate query ID: {identifier}')
        seen.add(identifier)
        if query['split'] != split:
            continue
        weights = dict(zip(ASPECTS, map(float, (query[a] for a in ASPECTS))))
        start = perf_counter()
        cuisine, preferences, candidates = engine.retrieve(query['query'])
        retrieved = perf_counter()
        baseline, weighted = rank(candidates, preferences, weights)
        ranked = perf_counter()
        order = {name: [row['business_id'] for row in results]
                 for name, results in [('baseline', baseline), ('weighted', weighted)]}
        runs.append(dict(query_id=identifier, **order, retrieval_ms=1000 * (retrieved - start),
                         ranking_ms=1000 * (ranked - retrieved)))
        ids = sorted(set(order['baseline']) | set(order['weighted']))
        rng.shuffle(ids)
        for business_id in ids:
            reviews = candidates[business_id]
            evidence = [{'review_id': r['review_id'], 'text': r['clean_text']} for r in reviews]
            judgments.append(dict(query_id=identifier, query=query['query'], cuisine=cuisine,
                                  **weights, business_id=business_id, restaurant=reviews[0]['business_name'],
                                  reviews=json.dumps(evidence, ensure_ascii=False),
                                  relevance='', insufficient_evidence=''))
    if not runs or not judgments:
        raise ValueError(f'No {split} queries with restaurant candidates.')
    output.mkdir(parents=True, exist_ok=True)
    with (output / 'judgments.csv').open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(judgments[0]))
        writer.writeheader()
        writer.writerows(judgments)
    with (output / 'runs.json').open('x', encoding='utf-8') as stream:
        json.dump(runs, stream, indent=2)
    print(f'{len(runs)} {split} queries and {len(judgments)} blinded restaurant judgments.')


def dcg(grades):
    return sum((2 ** grade - 1) / math.log2(index + 2) for index, grade in enumerate(grades[:5]))


def score(runs, judgments):
    labels = {}
    for row in judgments:
        key = (row['query_id'], row['business_id'])
        relevance = row['relevance'].strip()
        if key in labels or relevance not in {'0', '1', '2'}:
            raise ValueError(f'Expected a unique relevance label of 0, 1 or 2 for {key}.')
        if row['insufficient_evidence'].strip().lower() not in {'yes', 'no'}:
            raise ValueError(f'Expected yes or no for insufficient evidence for {key}.')
        labels[key] = int(relevance)
    summary = []
    for run in runs:
        identifier = run['query_id']
        baseline, weighted = run['baseline'], run['weighted']
        pool_ids = set(baseline) | set(weighted)
        missing = [item for item in pool_ids if (identifier, item) not in labels]
        if missing:
            raise ValueError(f'Missing {len(missing)} judgments for query {identifier}.')
        ideal = dcg(sorted((labels[identifier, item] for item in pool_ids), reverse=True))
        a = dcg([labels[identifier, item] for item in baseline]) / ideal if ideal else 0
        b = dcg([labels[identifier, item] for item in weighted]) / ideal if ideal else 0
        summary.append(dict(query_id=identifier, baseline=a, weighted=b, difference=b-a, zero_idcg=not ideal))
    if not summary:
        raise ValueError('No test results to score.')
    means = {key: sum(row[key] for row in summary) / len(summary)
             for key in ('baseline', 'weighted', 'difference')}
    differences = [row['difference'] for row in summary]
    rng = random.Random(547)
    bootstrap = sorted(sum(rng.choices(differences, k=len(differences))) / len(differences)
                       for _ in range(5000))
    outcomes = Counter('win' if delta > 0 else 'loss' if delta < 0 else 'tie'
                       for delta in differences)
    return dict(mean_ndcg_at_5=means,
                paired_bootstrap_95_ci=[bootstrap[125], bootstrap[4874]],
                weighted_outcomes={key: outcomes[key] for key in ('win', 'tie', 'loss')},
                zero_idcg_queries=sum(row['zero_idcg'] for row in summary),
                per_query=summary)


def diagnostics(runs, judgments):
    warm_runs = runs[1:]
    latency = {}
    if len(warm_runs) >= 2:
        for key in ('retrieval_ms', 'ranking_ms'):
            times = [run[key] for run in warm_runs]
            latency[key] = dict(median=median(times), p95=quantiles(times, n=20, method='inclusive')[-1])
    return dict(test_queries=len(runs), pooled_judgments=len(judgments),
                completed_judgments=sum(row['relevance'].strip() in {'0', '1', '2'}
                                        and row['insufficient_evidence'].strip().lower() in {'yes', 'no'}
                                        for row in judgments),
                different_top5_order=sum(run['baseline'] != run['weighted'] for run in runs),
                different_top5_members=sum(set(run['baseline']) != set(run['weighted']) for run in runs),
                latency_excluding_first_query=latency)


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


EVIDENCE_LABELS = ('support', 'contradict', 'unknown')


def evidence_sample(judgments, output):
    rng = random.Random(547)
    buckets = {label: [] for label in EVIDENCE_LABELS}
    seen = set()
    for row in judgments:
        _, preferences = parse_query(row['query'])
        for review in json.loads(row['reviews']):
            for excerpt in statements(review['text']):
                for pref in preferences:
                    key = (row['query_id'], review['review_id'], pref.property, excerpt)
                    if key in seen:
                        continue
                    seen.add(key)
                    direction = 'seek' if pref.direction > 0 else 'avoid'
                    buckets[judge(excerpt, pref)].append(dict(query_id=row['query_id'], query=row['query'],
                        review_id=review['review_id'], aspect=pref.aspect, property=pref.property,
                        direction=direction, excerpt=excerpt, label=''))
    sample = [row for bucket in buckets.values() for row in rng.sample(bucket, min(30, len(bucket)))]
    if not sample:
        raise ValueError('No evidence examples found.')
    rng.shuffle(sample)
    with output.open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(sample[0]))
        writer.writeheader()
        writer.writerows(sample)
    print(f'{len(sample)} blinded evidence judgments.')


def evidence_score(rows):
    if not rows:
        raise ValueError('No evidence judgments supplied.')
    counts = Counter()
    for row in rows:
        label = row['label'].strip().lower()
        if label not in EVIDENCE_LABELS:
            raise ValueError(f"Missing or invalid evidence label for {row['query_id']} / {row['review_id']}.")
        _, preferences = parse_query(row['query'])
        pref = next((p for p in preferences if p.aspect == row['aspect'] and p.property == row['property']), None)
        if pref is None:
            raise ValueError(f"Query {row['query_id']} no longer parses to {row['aspect']} / {row['property']}.")
        counts[label, judge(row['excerpt'], pref)] += 1
    f1 = {}
    for label in EVIDENCE_LABELS:
        tp = counts[label, label]
        total = sum(counts[label, other] + counts[other, label] for other in EVIDENCE_LABELS)
        f1[label] = 2 * tp / total if total else 0.0
    return dict(examples=len(rows), macro_f1=sum(f1.values()) / len(f1), f1=f1,
                confusion_actual_by_predicted={actual: {predicted: counts[actual, predicted]
                    for predicted in EVIDENCE_LABELS} for actual in EVIDENCE_LABELS})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    pool_args = commands.add_parser('pool')
    search_options(pool_args)
    pool_args.add_argument('--queries', type=Path, default=Path('evaluation/queries.csv'))
    pool_args.add_argument('--output', type=Path, default=Path('evaluation/run'))
    pool_args.add_argument('--split', choices=('dev', 'test'), default='test')
    score_args = commands.add_parser('score')
    score_args.add_argument('run', type=Path)
    score_args.add_argument('--judgments', type=Path)
    diagnostics_args = commands.add_parser('diagnostics')
    diagnostics_args.add_argument('run', type=Path)
    diagnostics_args.add_argument('--judgments', type=Path)
    evidence_args = commands.add_parser('evidence-sample')
    evidence_args.add_argument('judgments', type=Path)
    evidence_args.add_argument('output', type=Path)
    evidence_score_args = commands.add_parser('evidence-score')
    evidence_score_args.add_argument('judgments', type=Path)
    args = parser.parse_args()
    if args.command == 'pool':
        if any((args.output / name).exists() for name in ('judgments.csv', 'runs.json')):
            parser.error('Choose a new output directory to preserve existing runs and labels.')
        engine = SearchEngine(args.data, args.model, args.backend, args.local_only)
        pool(engine, read_csv(args.queries), args.output, args.split)
    elif args.command == 'evidence-sample':
        evidence_sample(read_csv(args.judgments), args.output)
    elif args.command == 'evidence-score':
        print(json.dumps(evidence_score(read_csv(args.judgments)), indent=2))
    else:
        runs = json.loads((args.run / 'runs.json').read_text(encoding='utf-8'))
        labels = read_csv(args.judgments or args.run / 'judgments.csv')
        result = diagnostics(runs, labels) if args.command == 'diagnostics' else score(runs, labels)
        print(json.dumps(result, indent=2))

