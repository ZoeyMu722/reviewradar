
"""Verify all retrieval methods through FastAPI."""

import json
import time
from urllib.request import Request, urlopen


URL = "http://127.0.0.1:8000/api/search"

METHODS = [
    "bm25",
    "tfidf",
    "semantic",
    "hybrid"
]

for method in METHODS:

    payload = {
        "query": (
            "quiet Italian restaurant "
            "with excellent food"
        ),
        "cuisine": "Italian",
        "retrieval": method,
        "weights": {
            "food": 5,
            "service": 0,
            "atmosphere": 3
        }
    }

    request = Request(
        URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    start = time.perf_counter()

    with urlopen(request, timeout=120) as response:

        result = json.load(response)

    elapsed = (
        time.perf_counter() - start
    ) * 1000

    assert result["retrieval"] == method
    assert result["cuisine"] == "Italian"
    assert result["candidates"] == 51
    assert len(result["weighted"]) == 5

    print("\n" + "=" * 60)
    print("Method:", method)
    print("Candidates:", result["candidates"])
    print("Server latency:", result["latency_ms"], "ms")
    print("End-to-end:", round(elapsed, 2), "ms")

    for i, item in enumerate(result["weighted"], 1):

        print(
            f"#{i} {item['name']}"
            f" | Evidence={item['score']:.4f}"
        )

print("\nAll four retrieval API checks passed.")
