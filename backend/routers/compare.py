
"""Restaurant comparison API."""

import logging

from fastapi import APIRouter, HTTPException

from backend.engine import get_engine
from backend.schemas import SearchRequest

from reviewradar import search

from rag.context import build_context
from rag.generator import generator


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api",
    tags=["comparison"]
)


@router.post("/compare")
def compare_restaurants(request: SearchRequest):

    query = request.query.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty."
        )

    try:

        engine = get_engine(request.retrieval)

        cuisine = request.cuisine

        if cuisine not in (None, "Auto", "Any cuisine"):
            if cuisine not in engine.cuisines:
                raise HTTPException(
                    status_code=400,
                    detail="Unsupported cuisine."
                )

        weights = request.weights.model_dump()

        result = search(
            engine,
            query,
            cuisine=cuisine,
            weights=weights
        )

        if len(result["weighted"]) < 2:

            raise HTTPException(
                status_code=422,
                detail=(
                    "At least two restaurants "
                    "are required for comparison."
                )
            )

        result.update({
            "query": query,
            "retrieval": request.retrieval,
            "weights": weights
        })

        context = build_context(result)

        output = generator.compare(context)

        return output

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Restaurant comparison failed."
        )

        raise HTTPException(
            status_code=500,
            detail="Restaurant comparison failed."
        )
