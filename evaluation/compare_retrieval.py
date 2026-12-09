
import time
import torch

from reviewradar import SearchEngine, search

torch.set_num_threads(2)

DATA_PATH = "data/philadelphia_yelp_enriched.csv"

METHODS = [
    "tfidf",
    "bm25",
    "semantic"
]

QUERIES = [
    {
        "query": "quiet Italian restaurant with excellent food",
        "weights": {
            "food": 5,
            "service": 0,
            "atmosphere": 3
        }
    },
    {
        "query": "Chinese restaurant with delicious food",
        "weights": {
            "food": 5,
            "service": 0,
            "atmosphere": 0
        }
    },
    {
        "query": "restaurant with great food and friendly staff",
        "weights": {
            "food": 5,
            "service": 5,
            "atmosphere": 0
        }
    }
]


def print_ranking(restaurants):
    for rank, restaurant in enumerate(restaurants, 1):
        print(
            f"{rank}. {restaurant['name']}"
            f" | relevance={restaurant['baseline_score']:.4f}"
            f" | evidence={restaurant['score']:.4f}"
        )

        for aspect, properties in restaurant["evidence"].items():
            for prop in properties:
                print(
                    f"   {aspect}: {prop['property']}"
                    f" | {prop['status']}"
                    f" | +{len(prop['support'])}"
                    f" / -{len(prop['contradict'])}"
                )


def main():

    for method in METHODS:

        print("\n" + "#" * 75)
        print("RETRIEVAL METHOD:", method.upper())
        print("#" * 75)

        start = time.perf_counter()

        engine = SearchEngine(
            DATA_PATH,
            retrieval=method,
            backend="numpy"
        )

        init_time = time.perf_counter() - start

        print(f"Initialization: {init_time:.3f}s")

        for item in QUERIES:

            query = item["query"]
            weights = item["weights"]

            start = time.perf_counter()

            result = search(
                engine,
                query,
                weights=weights
            )

            latency = (
                time.perf_counter() - start
            ) * 1000

            print("\n" + "=" * 75)
            print("QUERY:", query)
            print("Cuisine:", result["cuisine"])
            print("Preferences:", result["preferences"])
            print("Candidates:", result["candidates"])
            print(f"Latency: {latency:.2f}ms")

            print("\n--- RELEVANCE-ONLY ---")
            print_ranking(result["baseline"])

            print("\n--- PREFERENCE-AWARE ---")
            print_ranking(result["weighted"])

        del engine


if __name__ == "__main__":
    main()
