
import time

from fastapi import APIRouter, HTTPException

from backend.engine import get_engine
from backend.schemas import SearchRequest
from reviewradar import search


router = APIRouter(
    prefix="/api",
    tags=["Search"]
)


@router.get("/metadata")
def metadata():

    engine = get_engine("bm25")

    return {
        "review_count": len(engine.reviews),

        "restaurant_count": len({
            row["business_id"]
            for row in engine.reviews
        }),

        "cuisines": engine.cuisines,

        "retrieval_methods": [
    {
        "id": "bm25",
        "name": "BM25"
    },
    {
        "id": "tfidf",
        "name": "TF-IDF + Cosine"
    },
    {
        "id": "semantic",
        "name": "MiniLM Semantic Search"
    },
    {
        "id": "hybrid",
        "name": "BM25 + MiniLM (RRF)"
    }
]
    }


@router.post("/search")
def search_restaurants(request: SearchRequest):

    query = request.query.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty."
        )

    engine = get_engine(request.retrieval)

    if request.cuisine not in (
        None,
        "Auto",
        "Any cuisine"
    ) and request.cuisine not in engine.cuisines:

        raise HTTPException(
            status_code=400,
            detail="Unsupported cuisine."
        )

    start = time.perf_counter()

    try:

        result = search(
            engine=engine,
            query=query,
            cuisine=request.cuisine,
            weights=request.weights.model_dump()
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    latency_ms = (
        time.perf_counter() - start
    ) * 1000

    return {
        **result,

        "query": query,

        "retrieval": request.retrieval,

        "weights": request.weights.model_dump(),

        "latency_ms": round(latency_ms, 2)
    }
