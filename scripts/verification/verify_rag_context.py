
"""Verify RAG context using existing search output."""

import json
from pathlib import Path

from rag.context import build_context


path = Path("evaluation/run/hybrid_q01.json")

with path.open() as f:
    result = json.load(f)

# CLI search output does not include all API metadata.
result.update({
    "query": "quiet Italian restaurant with excellent food",
    "retrieval": "hybrid",
    "weights": {
        "food": 5,
        "service": 0,
        "atmosphere": 3
    }
})

context = build_context(result)

print("Query:", context["query"])
print("Weights:", context["weights"])

print("\nRESTAURANTS")

for restaurant in context["restaurants"]:

    print(
        "\n",
        restaurant["id"],
        restaurant["name"],
        "Rank:", restaurant["rank"],
        "Score:", restaurant["score"]
    )

    for prop in restaurant["preferences"]:

        print(
            " ",
            prop["property"],
            "| status:", prop["status"],
            "| score:", prop["score"],
            "| evidence:", prop["evidence_ids"]
        )

print("\nSOURCES")

for source in context["sources"]:

    print(
        source["id"],
        "|", source["restaurant_id"],
        "|", source["aspect"],
        "|", source["direction"]
    )

    print(" ", source["excerpt"])

output = Path("evaluation/run/rag_context_q01.json")

output.write_text(
    json.dumps(
        context,
        indent=2,
        ensure_ascii=False
    ),
    encoding="utf-8"
)

print("\nTotal sources:", len(context["sources"]))
print("Saved:", output)
