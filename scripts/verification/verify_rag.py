
"""Verify the complete RAG pipeline."""

import json
from pathlib import Path

from rag.context import build_context
from rag.generator import generator


path = Path("evaluation/run/hybrid_q01.json")

result = json.loads(
    path.read_text(encoding="utf-8")
)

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

print("Restaurants:")

for restaurant in context["restaurants"]:
    print(
        restaurant["id"],
        restaurant["name"],
        restaurant["score"]
    )

print("\nGenerating comparison...")

output = generator.compare(context)

print(json.dumps(
    output,
    indent=2,
    ensure_ascii=False
))

print("\nMode:", output["mode"])
print("Claims:", len(output["claims"]))
print("Rejected:", output["rejected_count"])
print("Latency:", output["latency_ms"], "ms")

assert len(output["restaurants"]) == 2

assert output["recommended"] == "R1"

assert output["mode"] in (
    "llm",
    "partial_llm",
    "evidence_only"
)

assert len(output["evidence_summary"]) == 2

print("\nRAG pipeline completed.")
