
from fastapi import FastAPI

from backend.routers.search import router as search_router
from backend.routers.compare import router as compare_router


app = FastAPI(
    title="ReviewRadar API",
    description="Preference-aware restaurant retrieval",
    version="2.0.0"
)


app.include_router(search_router)
app.include_router(compare_router)

@app.get("/api/health")
def health():

    return {
        "status": "ok",
        "service": "ReviewRadar API"
    }
