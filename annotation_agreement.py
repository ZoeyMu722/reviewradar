"""Measure agreement on independent restaurant labels for the same blinded rows."""
import argparse
import json
from pathlib import Path

from evaluate import read_csv


def labels(path):
    result = {}
    for row in read_csv(path):
        key = (row['query_id'], row['business_id'])
        grade, insufficient = row['relevance'].strip(), row['insufficient_evidence'].strip().lower()
        if not grade and not insufficient:
            continue
        if key in result or grade not in ('0', '1', '2') or insufficient not in ('yes', 'no'):
            raise ValueError(f'{path}: duplicate or incomplete label for {key}.')
        result[key] = (int(grade), insufficient)
    return result


def compare(first, second):
    overlap = sorted(first.keys() & second.keys())
    if not overlap:
        raise ValueError('The two files have no overlapping completed judgments.')
    n = len(overlap)
    observed = sum((first[key][0] - second[key][0]) ** 2 for key in overlap) / n
    expected = sum((first[a][0] - second[b][0]) ** 2 for a in overlap for b in overlap) / n ** 2
    return dict(overlapping_judgments=n,
                relevance_exact_agreement=sum(first[key][0] == second[key][0] for key in overlap) / n,
                relevance_quadratic_weighted_kappa=1 - observed / expected if expected else None,
                insufficient_evidence_agreement=sum(first[key][1] == second[key][1] for key in overlap) / n,
                disagreements=[dict(query_id=key[0], business_id=key[1], reviewer_a=first[key], reviewer_b=second[key])
                               for key in overlap if first[key] != second[key]])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reviewer_a', type=Path)
    parser.add_argument('reviewer_b', type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(labels(args.reviewer_a), labels(args.reviewer_b)), indent=2))
