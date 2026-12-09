
from typing import Literal

from pydantic import BaseModel, Field


class PreferenceWeights(BaseModel):

    food: float = Field(
        default=1, ge=0, le=5
    )

    service: float = Field(
        default=1, ge=0, le=5
    )

    atmosphere: float = Field(
        default=1, ge=0, le=5
    )


class SearchRequest(BaseModel):

    query: str = Field(
        min_length=1,
        max_length=500
    )

    cuisine: str | None = None

    retrieval: Literal[
        "bm25",
        "tfidf",
        "semantic",
        "hybrid"
    ] = "bm25"

    weights: PreferenceWeights = Field(
        default_factory=PreferenceWeights
    )
