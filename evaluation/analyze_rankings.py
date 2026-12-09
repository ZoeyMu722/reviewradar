
"""Analyze retrieval and ranking differences."""

import argparse
import json

from itertools import combinations
from pathlib import Path
from statistics import mean


METHODS = ["bm25", "tfidf", "semantic"]
RANKINGS = ["baseline", "weighted"]


def load_rankings(path):
    with open(path, encoding="utf-8") as f:
        runs = json.load(f)

    return {
        (
            run["query_id"],
            run["retrieval"],
            run["ranking"]
        ): run
        for run in runs
    }


def get_ids(run):
    return [
        item["business_id"]
        for item in run["results"]
    ]


def jaccard(a, b):
    a, b = set(a), set(b)

    if not a and not b:
        return 1.0

    return len(a & b) / len(a | b)


def analyze(path):

    runs = load_rankings(path)

    query_ids = sorted({
        key[0] for key in runs
    })

    print("Queries:", len(query_ids))
    print("Ranking runs:", len(runs))

    # 1. Compare retrieval methods.
    for ranking in RANKINGS:

        print("\n" + "=" * 65)
        print("RETRIEVAL OVERLAP:", ranking.upper())
        print("=" * 65)

        for a, b in combinations(METHODS, 2):

            scores = []

            print(f"\n{a} vs {b}")

            for qid in query_ids:

                left = get_ids(
                    runs[(qid, a, ranking)]
                )

                right = get_ids(
                    runs[(qid, b, ranking)]
                )

                overlap = len(
                    set(left) & set(right)
                )

                score = jaccard(left, right)
                scores.append(score)

                print(
                    f"{qid}: "
                    f"shared={overlap} | "
                    f"Jaccard={score:.4f}"
                )

            print(
                f"Mean Jaccard: {mean(scores):.4f}"
            )

    # 2. Compare baseline and weighted ranking.
    print("\n" + "=" * 65)
    print("EFFECT OF PREFERENCE-AWARE RANKING")
    print("=" * 65)

    for method in METHODS:

        scores = []
        top1_changes = 0

        print(f"\n{method.upper()}")

        for qid in query_ids:

            baseline = get_ids(
                runs[(qid, method, "baseline")]
            )

            weighted = get_ids(
                runs[(qid, method, "weighted")]
            )

            score = jaccard(baseline, weighted)
            scores.append(score)

            changed = baseline[:1] != weighted[:1]
            top1_changes += int(changed)

            print(
                f"{qid}: "
                f"Jaccard={score:.4f} | "
                f"Top1 changed={changed}"
            )

        print(
            f"Mean Jaccard: {mean(scores):.4f}"
        )

        print(
            f"Top1 changes: "
            f"{top1_changes}/{len(query_ids)}"
        )

    # 3. Compare the effect of different weights.
    print("\n" + "=" * 65)
    print("WEIGHT SENSITIVITY: Q01 vs Q02")
    print("=" * 65)

    for method in METHODS:

        print(f"\n{method.upper()}")

        for qid in ["Q01", "Q02"]:

            run = runs.get(
                (qid, method, "weighted")
            )

            if run is None:
                continue

            print(f"\n{qid}: {run['weights']}")

            for item in run["results"]:

                print(
                    f"  #{item['rank']} "
                    f"{item['business_name']} "
                    f"| score="
                    f"{item['evidence_score']:.4f}"
                )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        type=Path,
        default=Path(
            "evaluation/run/"
            "dev_all_methods_v2/rankings.json"
        )
    )

    args = parser.parse_args()

    analyze(args.input)


if __name__ == "__main__":
    main()
