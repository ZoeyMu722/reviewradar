
from pathlib import Path
from threading import Lock

from reviewradar import SearchEngine


ROOT = Path(__file__).resolve().parents[1]

DATA_PATH = (
    ROOT / "data" / "philadelphia_yelp_enriched.csv"
)

SUPPORTED_METHODS = (
    "bm25",
    "tfidf",
    "semantic",
    "hybrid"
)

_engines = {}
_lock = Lock()


def get_engine(method="bm25"):

    if method not in SUPPORTED_METHODS:
        raise ValueError(
            f"Unsupported retrieval method: {method}"
        )

    with _lock:

        if method not in _engines:

            print(f"Initializing {method} engine...")

            _engines[method] = SearchEngine(
                path=DATA_PATH,
                retrieval=method,
                backend="numpy"
            )

            print(f"{method} engine ready.")

        return _engines[method]
