
"""Build structured, preference-aware RAG context."""


def build_context(
    search_result,
    business_ids=None,
    max_per_direction=2
):
    """Build comparison context from trusted search results."""

    if max_per_direction < 1:
        raise ValueError(
            "max_per_direction must be positive."
        )

    ranked = search_result["weighted"]

    if business_ids is None:
        selected = list(enumerate(ranked[:2], start=1))
    else:
        if len(business_ids) != 2 or len(set(business_ids)) != 2:
            raise ValueError(
                "Select two different restaurants."
            )

        requested = set(business_ids)

        selected = [
            (rank, restaurant)
            for rank, restaurant in enumerate(ranked, start=1)
            if restaurant["business_id"] in requested
        ]

    if len(selected) != 2:
        raise ValueError(
            "Two valid search results are required."
        )

    context = {
        "query": search_result.get("query", ""),
        "cuisine": search_result.get("cuisine"),
        "retrieval": search_result.get("retrieval"),
        "weights": search_result.get("weights", {}),
        "preferences": search_result.get("preferences", []),
        "restaurants": [],
        "sources": []
    }

    for index, (rank, restaurant) in enumerate(
        selected, start=1
    ):
        restaurant_id = f"R{index}"

        entry = {
            "id": restaurant_id,
            "business_id": restaurant["business_id"],
            "name": restaurant["name"],
            "rank": rank,
            "score": restaurant["score"],
            "aspect_scores": restaurant["aspect_scores"],
            "normalized_weights": restaurant.get(
                "normalized_weights", {}
            ),
            "preferences": []
        }

        for aspect, properties in restaurant["evidence"].items():

            for prop in properties:

                preference = {
                    "aspect": aspect,
                    "property": prop["property"],
                    "direction": prop["direction"],
                    "status": prop["status"],
                    "score": prop["score"],
                    "support_count": len(prop["support"]),
                    "contradict_count": len(prop["contradict"]),
                    "unknown_reviews": prop["unknown_reviews"],
                    "evidence_ids": []
                }

                for direction in ("support", "contradict"):

                    reviews = prop[direction][:max_per_direction]

                    for review in reviews:

                        evidence_id = (
                            f"E{len(context['sources']) + 1}"
                        )

                        source = {
                            "id": evidence_id,
                            "restaurant_id": restaurant_id,
                            "business_id": restaurant["business_id"],
                            "restaurant": restaurant["name"],
                            "aspect": aspect,
                            "property": prop["property"],
                            "preference_direction": prop["direction"],
                            "direction": direction,
                            "review_id": review["review_id"],
                            "excerpt": review["excerpt"]
                        }

                        context["sources"].append(source)

                        preference["evidence_ids"].append(
                            evidence_id
                        )

                entry["preferences"].append(preference)

        context["restaurants"].append(entry)

    return context
