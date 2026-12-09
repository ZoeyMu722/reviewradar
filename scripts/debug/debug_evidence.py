
"""Inspect restaurant evidence before and after raw text restoration."""

import argparse
import json

from reviewradar import SearchEngine, rank


QUERY = "quiet Italian restaurant with excellent food"

WEIGHTS = {
    "food": 5,
    "service": 0,
    "atmosphere": 3
}

DATASETS = {
    "CLEAN TEXT": "data/philadelphia_yelp.csv",
    "RAW TEXT": "data/philadelphia_yelp_enriched.csv"
}


def inspect_restaurant(path, restaurant):

    engine = SearchEngine(
        path,
        retrieval="bm25"
    )

    cuisine, preferences, candidates = (
        engine.retrieve(QUERY)
    )

    baseline, weighted = rank(
        candidates,
        preferences,
        WEIGHTS,
        limit=len(candidates)
    )

    baseline_positions = {
        row["business_id"]: position
        for position, row in enumerate(baseline, 1)
    }

    found = False

    for position, row in enumerate(weighted, 1):

        if row["name"].casefold() != restaurant.casefold():
            continue

        found = True

        print("Restaurant:", row["name"])
        print("Business ID:", row["business_id"])

        print(
            "Baseline rank:",
            baseline_positions[row["business_id"]]
        )

        print("Weighted rank:", position)

        print(
            "BM25 score:",
            round(row["baseline_score"], 4)
        )

        print(
            "Evidence score:",
            round(row["score"], 4)
        )

        print("Aspect scores:", row["aspect_scores"])

        print("\n=== EVIDENCE DETAILS ===")

        print(json.dumps(
            row["evidence"],
            indent=2,
            ensure_ascii=False
        ))

        print("\n=== RETRIEVED REVIEWS ===")

        for i, review in enumerate(
            candidates[row["business_id"]], 1
        ):

            print(f"\nReview {i}")

            print("ID:", review["review_id"])

            print(
                "Relevance:",
                round(review["similarity"], 4)
            )

            print(
                review.get("raw_text")
                or review["clean_text"]
            )

    if not found:
        print("Restaurant not found:", restaurant)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--restaurant",
        default="24"
    )

    args = parser.parse_args()

    print("Query:", QUERY)
    print("Weights:", WEIGHTS)

    for label, path in DATASETS.items():

        print("\n" + "=" * 60)
        print(label)
        print("=" * 60)

        inspect_restaurant(
            path,
            args.restaurant
        )


if __name__ == "__main__":
    main()

