
"""Build a pooled restaurant relevance annotation dataset."""

import argparse
import csv
import json
import random
import time

from collections import defaultdict
from pathlib import Path

from reviewradar import SearchEngine, search


ROOT = Path(__file__).resolve().parents[1]

DEFAULT_DATA = (
    ROOT / "data" / "philadelphia_yelp_enriched.csv"
)

DEFAULT_QUERIES = (
    ROOT / "evaluation" / "queries.json"
)

DEFAULT_OUTPUT = ROOT / "evaluation" / "run"


def build_pool(
    data_path,
    query_path,
    output_dir,
    methods,
    depth=5,
    split="all"
):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    with open(query_path, encoding="utf-8") as f:
        queries = json.load(f)

    if split != "all":
        queries = [
            q for q in queries
            if q["split"] == split
        ]

    if not queries:
        raise ValueError("No queries selected.")

    if depth != 5:
        raise ValueError(
            "Current search() returns top 5. Use depth=5."
        )

    rankings = []
    pool = {}
    reviews_by_business = defaultdict(list)

    for method in methods:

        print("\n" + "=" * 60)
        print("Retrieval method:", method)
        print("=" * 60)

        start = time.perf_counter()

        engine = SearchEngine(
            data_path,
            retrieval=method,
            backend="numpy"
        )

        build_seconds = time.perf_counter() - start

        print(
            "Index build time:",
            round(build_seconds, 3),
            "seconds"
        )

        # All original reviews, independent of ranking.
        if not reviews_by_business:

            for review in engine.reviews:

                reviews_by_business[
                    review["business_id"]
                ].append({
                    "review_id": review["review_id"],
                    "text": (
                        review.get("raw_text")
                        or review["clean_text"]
                    )
                })

        for item in queries:

            query_id = item["query_id"]
            query = item["query"]
            weights = item["weights"]

            start = time.perf_counter()

            result = search(
                engine,
                query,
                weights=weights
            )

            latency_ms = (
                time.perf_counter() - start
            ) * 1000

            print(
                query_id,
                "| Cuisine:", result["cuisine"],
                "| Candidates:", result["candidates"],
                "| Latency:", round(latency_ms, 2), "ms"
            )

            for strategy in ["baseline", "weighted"]:

                rows = result[strategy][:depth]

                rankings.append({
                    "query_id": query_id,
                    "query": query,
                    "split": item["split"],
                    "retrieval": method,
                    "ranking": strategy,
                    "weights": weights,
                    "cuisine": result["cuisine"],
                    "candidate_count": result["candidates"],
                    "index_build_seconds": build_seconds,
                    "search_latency_ms": latency_ms,
                    "results": [
                        {
                            "rank": position,
                            "business_id": row["business_id"],
                            "business_name": row["name"],
                            "relevance_score": row["baseline_score"],
                            "evidence_score": row["score"]
                        }
                        for position, row in enumerate(rows, 1)
                    ]
                })

                for row in rows:

                    key = (
                        query_id,
                        row["business_id"]
                    )

                    if key not in pool:

                        pool[key] = {
                            "query_id": query_id,
                            "split": item["split"],
                            "query": query,
                            "cuisine": result["cuisine"] or "",
                            "food_weight": weights["food"],
                            "service_weight": weights["service"],
                            "atmosphere_weight": weights["atmosphere"],
                            "business_id": row["business_id"],
                            "business_name": row["name"],
                            "review_count": len(
                                reviews_by_business[
                                    row["business_id"]
                                ]
                            ),
                            "relevance_grade": "",
                            "annotation_notes": ""
                        }

        del engine

    # Randomize annotation order to reduce ranking bias.
    annotation_rows = sorted(
        pool.values(),
        key=lambda row: (
            row["query_id"],
            row["business_id"]
        )
    )

    random.Random(547).shuffle(annotation_rows)

    if not annotation_rows:
        raise ValueError("No candidate restaurants found.")

    selected_ids = {
        row["business_id"]
        for row in annotation_rows
    }

    annotation_reviews = {
        business_id: reviews_by_business[business_id]
        for business_id in sorted(selected_ids)
    }

    rankings_path = output_dir / "rankings.json"
    pool_path = output_dir / "annotation_pool.csv"
    reviews_path = output_dir / "annotation_reviews.json"

    # Prevent accidental loss of manual annotations.
    if pool_path.exists():
        raise FileExistsError(
            f"{pool_path} already exists. "
            "Use a new output directory."
        )

    with open(rankings_path, "w", encoding="utf-8") as f:
        json.dump(
            rankings,
            f,
            indent=2,
            ensure_ascii=False
        )

    with open(
        pool_path,
        "w",
        encoding="utf-8",
        newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=list(annotation_rows[0])
        )

        writer.writeheader()
        writer.writerows(annotation_rows)

    with open(reviews_path, "w", encoding="utf-8") as f:
        json.dump(
            annotation_reviews,
            f,
            indent=2,
            ensure_ascii=False
        )

    print("\n" + "=" * 60)
    print("POOL SUMMARY")
    print("=" * 60)

    print("Queries:", len(queries))
    print("Retrieval methods:", methods)
    print("Ranking runs:", len(rankings))
    print("Unique restaurants:", len(selected_ids))
    print("Query-restaurant pairs:", len(annotation_rows))

    print("\nPairs per query:")

    for item in queries:

        count = sum(
            row["query_id"] == item["query_id"]
            for row in annotation_rows
        )

        print(item["query_id"], count)

    print("\nSaved:", rankings_path)
    print("Saved:", pool_path)
    print("Saved:", reviews_path)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA
    )

    parser.add_argument(
        "--queries",
        type=Path,
        default=DEFAULT_QUERIES
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT
    )

    parser.add_argument(
        "--methods",
        nargs="+",
        choices=["bm25", "tfidf", "semantic"],
        default=["bm25", "tfidf"]
    )

    parser.add_argument(
        "--split",
        choices=["dev", "test", "all"],
        default="all"
    )

    args = parser.parse_args()

    build_pool(
        data_path=args.data,
        query_path=args.queries,
        output_dir=args.output,
        methods=args.methods,
        split=args.split
    )


if __name__ == "__main__":
    main()
