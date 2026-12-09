
"""Local Qwen generation with citation checks and fallback."""

import os
import re
import time
from threading import Lock

from rag.prompts import build_messages


MODEL_NAME = os.getenv(
    "RAG_MODEL",
    "Qwen/Qwen2.5-0.5B-Instruct"
)


class RAGGenerator:

    def __init__(self, model_name=MODEL_NAME):

        self.model_name = model_name
        self.tokenizer = None
        self.model = None
        self.lock = Lock()

    def load_model(self):

        if self.model is not None:
            return

        import torch

        from transformers import (
            AutoTokenizer,
            AutoModelForCausalLM
        )

        torch.set_num_threads(
            int(os.getenv("RAG_THREADS", "2"))
        )

        print("Loading RAG model:", self.model_name)

        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name
        )

        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            torch_dtype=torch.float32,
            use_safetensors=True
        ).eval()

        # Remove sampling parameters for greedy decoding.
        config = self.model.generation_config

        config.do_sample = False
        config.temperature = None
        config.top_p = None
        config.top_k = None

        print("RAG model ready.")


    def generate_text(self, context):

        import torch

        lines = []

        with self.lock:

            self.load_model()

            for restaurant in context["restaurants"]:

                sources = [
                    source
                    for source in context["sources"]
                    if source["restaurant_id"] == restaurant["id"]
                ]

                if not sources:
                    continue

                # Prioritize evidence for highly weighted preferences.
                weights = restaurant.get(
                    "normalized_weights", {}
                )

                source = max(
                    sources,
                    key=lambda item: weights.get(
                        item["aspect"], 0
                    )
                )

                messages = [
                    {
                        "role": "system",
                        "content": (
                            "Summarize the given restaurant review "
                            "in one short factual sentence. "
                            "Use only the review. "
                            "Do not invent information. "
                            "Do not use quotation marks."
                        )
                    },
                    {
                        "role": "user",
                        "content": (
                            "Review: "
                            + source["excerpt"]
                            + "\nSummary:"
                        )
                    }
                ]

                tokens = self.tokenizer.apply_chat_template(
                    messages,
                    add_generation_prompt=True,
                    return_dict=True,
                    return_tensors="pt"
                )

                with torch.inference_mode():

                    output = self.model.generate(
                        **tokens,
                        max_new_tokens=40,
                        do_sample=False,
                        pad_token_id=self.tokenizer.eos_token_id
                    )

                generated = output[
                    0,
                    tokens["input_ids"].shape[1]:
                ]

                claim = self.tokenizer.decode(
                    generated,
                    skip_special_tokens=True
                ).strip()

                claim = " ".join(claim.split())

                if claim:
                    lines.append(
                        f"{source['id']}: {claim}"
                    )

        return "\n".join(lines)


    @staticmethod
    def validate(text, context):

        sources = {
            source["id"]: source
            for source in context["sources"]
        }

        claims = []
        rejected = []
        used = set()

        names = {
            restaurant["name"].casefold()
            for restaurant in context["restaurants"]
        }

        for line in text.splitlines():

            line = line.strip()

            if not line:
                continue

            match = re.fullmatch(
                r"(E\d+):\s*(.+)",
                line
            )

            if not match:
                rejected.append(line)
                continue

            evidence_id, claim = match.groups()

            source = sources.get(evidence_id)

            if source is None or evidence_id in used:
                rejected.append(line)
                continue

            other_names = names - {
                source["restaurant"].casefold()
            }

            if any(
                name in claim.casefold()
                for name in other_names
            ):
                rejected.append(line)
                continue

            # Reject direct quotations that are not
            # present in the original evidence.
            quotes = re.findall(
                r'["“]([^"”]+)["”]',
                claim
            )

            if any(
                quote.casefold()
                not in source["excerpt"].casefold()
                for quote in quotes
            ):
                rejected.append(line)
                continue

            claims.append({
                "evidence_id": evidence_id,
                "restaurant_id": source["restaurant_id"],
                "claim": claim,
                "source": source
            })

            used.add(evidence_id)

        return claims, rejected

    @staticmethod
    def fallback(context):

        summaries = []

        for restaurant in context["restaurants"]:

            observations = []

            for prop in restaurant["preferences"]:

                observations.append({
                    "aspect": prop["aspect"],
                    "property": prop["property"],
                    "status": prop["status"],
                    "evidence_ids": prop["evidence_ids"]
                })

            summaries.append({
                "restaurant_id": restaurant["id"],
                "name": restaurant["name"],
                "observations": observations
            })

        return summaries

    def compare(self, context):

        start = time.perf_counter()

        claims = []
        rejected = []
        mode = "evidence_only"

        expected = {
            source["restaurant_id"]
            for source in context["sources"]
        }

        if expected:

            try:

                text = self.generate_text(context)

                if os.getenv("RAG_DEBUG") == "1":
                    print("\n========== RAW LLM OUTPUT ==========")
                    print(text)
                    print("====================================\n")

                claims, rejected = self.validate(
                    text,
                    context
                )

                if os.getenv("RAG_DEBUG") == "1":
                    print("Accepted claims:", len(claims))

                    print("\nRejected lines:")
                    for line in rejected:
                        print(repr(line))

                covered = {
                    claim["restaurant_id"]
                    for claim in claims
                }

                if claims and expected.issubset(covered):
                    mode = "llm"
                elif claims:
                    mode = "partial_llm"

            except Exception as exc:

                print(
                    "RAG generation failed:",
                    type(exc).__name__,
                    str(exc)
                )

        return {
            "mode": mode,
            "model": self.model_name,
            "recommended": context["restaurants"][0]["id"],
            "restaurants": context["restaurants"],
            "claims": claims,
            "evidence_summary": self.fallback(context),
            "sources": context["sources"],
            "rejected_count": len(rejected),
            "latency_ms": round(
                (time.perf_counter() - start) * 1000,
                2
            ),
            "disclaimer": (
                "Based on retrieved historical reviews. "
                "Generated observations may contain errors. "
                "Missing evidence does not establish "
                "restaurant conditions."
            )
        }


# Reuse the model across API requests.
generator = RAGGenerator()
