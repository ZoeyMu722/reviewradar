# ReviewRadar


## Live Demo

**[Launch ReviewRadar](http://54.226.96.67:8080/)**

The interactive application is deployed on AWS EC2.
No local installation is required.

Users can:

- Search restaurants using natural-language queries.
- Select BM25, TF-IDF, Semantic, or Hybrid retrieval.
- Customize food, service, and atmosphere preferences.
- Inspect supporting and contradictory review evidence.
- Generate evidence-grounded AI restaurant comparisons.

The application uses historical Yelp reviews and is
intended as an academic demonstration.


**Evidence-grounded, preference-aware restaurant retrieval**

Ping Li, Zongyu Mu, and Yongli Bao · WPI CS 547 / DS 547 Information Retrieval · Fall 2026

[Source repository](https://github.com/taloos113/reviewradar) · [Philadelphia source data](https://www.kaggle.com/datasets/reisdrj/finaldata) · [Yelp dataset](https://www.yelp.com/dataset)

## Overview

ReviewRadar helps users find Philadelphia restaurants based on natural-language queries and explicit preferences for food, service, and atmosphere. It retrieves historical reviews, applies cuisine constraints, reranks restaurants using preference evidence, and displays supporting and contradictory excerpts. An optional Qwen-powered comparison summarizes evidence for the top two restaurants.

## Methods

- BM25 and TF-IDF with cosine similarity provide lexical retrieval baselines.
- MiniLM (`sentence-transformers/all-MiniLM-L6-v2`) provides dense semantic retrieval.
- Hybrid retrieval combines BM25 and semantic rankings using reciprocal rank fusion.
- Preference-aware ranking uses bounded, direction-aware review evidence, with weights normalized over active preferences.
- Qwen2.5-0.5B-Instruct generates short evidence-linked observations; structured evidence remains available when generation fails.

## Dataset

The final dataset contains 9,130 unique reviews from 466 Philadelphia restaurants, with 11 columns and no missing original review text. The original pipeline retained 71,587 cleaned and joined reviews, then 51,308 restaurant reviews. Original review text was restored by exact `(review_id, business_id)` matching.

See [Dataset preparation and sources](docs/DATASET.md) for the actual pipeline, required inputs and reproduction limitations. The runtime file is `data/philadelphia_yelp_enriched.csv`. Data is excluded from Git. Obtain the exact subset through authorized team access, or rebuild using the documented source inputs. Exact reproduction from a fresh download has not yet been verified.

## Quick start (Docker, recommended)

Requirements: Docker Engine or Docker Desktop with Compose v2, internet access for dependency and model downloads, and the enriched dataset described above. The tested cloud environment is Linux x86-64 with 2 vCPUs and 8 GB RAM.

```bash
git clone https://github.com/taloos113/reviewradar.git
cd reviewradar
# Place philadelphia_yelp_enriched.csv in data/ before starting.
docker compose up -d --build
curl -fsS http://localhost:8080/api/health
```

Open http://localhost:8080. The first semantic search may take several minutes while embeddings are computed. The first AI comparison downloads and loads Qwen. Persistent Docker volumes retain model and embedding caches. Avoid `docker compose down -v` unless you intend to remove those caches.

Stop the application with `docker compose down`.

## Local development

Use Python 3.12 and Node.js 22 (tested with 22.23.3). For lexical search and lightweight tests:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-local.txt
python -m pytest tests/ -v
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

For semantic retrieval and RAG, use a separate environment with `requirements-semantic.txt` and compatible PyTorch dependencies, or use the recommended Docker setup. CPU inference is supported. The lexical-only environment does not provide all model dependencies.

In a separate terminal:

```bash
cd frontend
npm ci
npm run lint
npm run dev
```

Open http://localhost:5173. The development frontend requires a running backend; check `frontend/vite.config.js` for the API proxy target.

## Demo

Search for `quiet Italian restaurant with excellent food`, choose Italian cuisine, and set food/service/atmosphere weights to 5/0/3. Inspect the ranked restaurants and review evidence. Change the weights to 1/0/5 to explore preference sensitivity. Select **AI Compare Top 2** to generate evidence-linked observations. Missing evidence is not proof that a restaurant lacks a property.

## Architecture

React → Nginx → FastAPI → retrieval → preference-aware ranking → review evidence → optional Qwen comparison.

API endpoints: `GET /api/health`, `GET /api/metadata`, `POST /api/search`, and `POST /api/compare`.

GitHub Actions runs backend tests and frontend lint/build checks. The configured deployment workflow uses AWS OIDC and Systems Manager to update Docker Compose on EC2. Deployment currently targets the feature branch; main contains the merged final implementation.

## Evaluation and limitations

Pilot ranking comparisons use six development queries and compare top-five restaurant overlap across retrieval methods and between relevance-only and preference-aware ranking. Mean top-five Jaccard overlap between relevance-only and preference-aware rankings was 0.217 (BM25), 0.210 (TF-IDF), and 0.250 (MiniLM) across the six development queries. Top-ranked restaurants changed in 3/6, 4/6, and 6/6 queries, respectively. These descriptive results do not establish improved relevance or user satisfaction; independent human relevance judgments remain future work. Review evidence classification is heuristic, historical reviews may be outdated, and generated summaries may contain errors. The system is a research/demo prototype, not a production restaurant recommendation service.

## Repository layout

- `backend/`: FastAPI application and API routes
- `frontend/`: React application and Nginx configuration
- `rag/`: evidence context and generation
- `evaluation/`: evaluation queries, metrics and analysis
- `scripts/data/`: original preprocessing, raw-text restoration and alternative sampling
- `scripts/verification/`, `scripts/debug/`: diagnostic utilities
- `scripts/deploy.sh`: deployment
- `tests/`: unit tests (55 passed in the latest local run)
- `legacy/`: earlier Gradio prototype
- `docs/`: dataset documentation
- Root Python modules: retrieval, ranking and evidence classification
- `Dockerfile`, `docker-compose.yml`, `requirements*.txt`: runtime and dependency configuration
- `.github/workflows/`: CI/CD

The original Gradio prototype is retained for project history; the React application is the final demo.
