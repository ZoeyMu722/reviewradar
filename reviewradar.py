"""Philadelphia restaurant search with shared retrieval and two ranking methods."""

import argparse
import csv
import hashlib
import json
import re
import tempfile
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
import os
import numpy as np

from evidence_context import (
    context_allowed,
    special_polarity,
    remove_external_noise_context,
)

from hybrid_retrieval import reciprocal_rank_fusion

ASPECTS = ('food', 'service', 'atmosphere')
MODEL = 'sentence-transformers/all-MiniLM-L6-v2'
DEFAULT_DATA = Path('data/philadelphia_yelp_enriched.csv')
CUISINES = ('Italian', 'Chinese', 'Japanese', 'Mexican', 'Indian', 'Thai', 'Korean',
            'Vietnamese', 'French', 'Greek', 'Mediterranean', 'American', 'Ethiopian',
            'Middle Eastern', 'Pizza', 'Seafood', 'Vegan', 'Vegetarian', 'Sushi Bars')
PROPERTIES = {
    'food': {
        'excellent food': (r'excellent food|great food|delicious|tasty|amazing food|flavorful',
                           r'bad food|bland|tasteless|awful food|terrible food|disappointing food'),
        'fresh food': (r'fresh food|fresh ingredients|freshly made|fresh produce',
                       r'stale|not fresh|old ingredients'),
    },
    'service': {
        'attentive service': (r'attentive|friendly (?:staff|service|server)|helpful (?:staff|server)|great service',
                              r'inattentive|ignored|rude|unfriendly|poor service'),
        'fast service': (r'fast service|quick service|food arrived quickly|prompt|short wait',
                         r'slow service|long wait|waited forever|took forever|waited an hour'),
    },
    'atmosphere': {
        'quiet': (r'quiet|peaceful|easy to talk|hear each other',
                  r'noisy|loud|deafening|hard to hear|shout'),
        'cozy': (r'cozy|cosy|intimate|welcoming atmosphere', r'cramped|uncomfortable|cold atmosphere'),
    },
}


@dataclass(frozen=True)
class Preference:
    aspect: str
    property: str
    direction: int


# Limit negation to the phrase immediately before the matched property.
NEGATION = re.compile(
    r"\b(?:not|never|no|nothing|nor|avoid|without|cannot|hardly|barely|scarcely|[a-z]+n['’]t)\s+"
    r"(?:(?:too|very|particularly|really|especially|overly|even|that|so|all|super|terribly|a|an)\s+)*$",
    re.I,
)


def mentions(text, pattern):
    for match in re.finditer(r'\b(?:' + pattern + r')\b', text, re.I):
        yield -1 if NEGATION.search(text[:match.start()]) else 1


def parse_query(query, cuisine=None):
    if not query.strip():
        raise ValueError('Enter a restaurant preference or cuisine.')
    # Use the first explicitly mentioned cuisine when the user leaves the control on Auto.
    if cuisine in (None, 'Auto'):
        matches = [(match.start(), name) for name in CUISINES
                   if (match := re.search(r'\b' + re.escape(name) + r'\b', query, re.I))]
        cuisine = min(matches)[1] if matches else None
    elif cuisine == 'Any cuisine':
        cuisine = None
    preferences = []
    for aspect, properties in PROPERTIES.items():
        for name, (positive, negative) in properties.items():
            positive_hits = list(mentions(query, positive))
            negative_hits = list(mentions(query, negative))
            if positive_hits or negative_hits:
                direction = positive_hits[0] if positive_hits else -negative_hits[0]
                preferences.append(Preference(aspect, name, direction))
    return cuisine, preferences

def review_text(review):
    """Prefer original review text when available."""
    return review.get('raw_text') or review['clean_text']

def statements(text):
    return [match.strip() for match in re.split(r'(?<=[.!?])\s+|\s*;\s*|\n+|\s+but\s+', text,
                                                flags=re.I) if match.strip()]



def judge(statement, preference):

    # 1. Validate aspect context
    if not context_allowed(statement, preference):
        return 'unknown'

    # 2. Remove unrelated external descriptions
    statement = remove_external_noise_context(
        statement,
        preference
    )

    # 3. Handle special contextual expressions
    polarity = special_polarity(statement, preference)

    if polarity is not None:
        if polarity == preference.direction:
            return 'support'
        return 'contradict'

    # 4. Original keyword and negation logic
    positive, negative = PROPERTIES[
        preference.aspect
    ][preference.property]

    directions = (
        set(mentions(statement, positive))
        | {-sign for sign in mentions(statement, negative)}
    )

    if directions == {preference.direction}:
        return 'support'

    if directions == {-preference.direction}:
        return 'contradict'

    return 'unknown'



def load_reviews(path):
    required = {'business_id', 'business_name', 'city', 'categories', 'review_id', 'clean_text'}
    reviews = []
    seen = set()
    with Path(path).open(encoding='utf-8-sig', newline='') as source:
        reader = csv.DictReader(source)
        if missing := required.difference(reader.fieldnames or []):
            raise ValueError('Missing CSV columns: ' + ', '.join(sorted(missing)))
        for raw in reader:
            row = {field: (value or '').strip() for field, value in raw.items() if field is not None}
            if (row['city'].casefold() == 'philadelphia' and row['review_id'] not in seen
                    and all(row[field] for field in ('business_id', 'business_name', 'review_id', 'clean_text'))):
                reviews.append(row)
                seen.add(row['review_id'])
    if not reviews:
        raise ValueError('CSV contains no usable Philadelphia reviews.')
    return reviews



class SearchEngine:
    def __init__(
        self,
        path,
        model=MODEL,
        backend='faiss',
        local_only=False,
        retrieval='semantic'
    ):
        path = Path(path)

        self.reviews = load_reviews(path)
        self.model_name = model
        self.backend = backend
        self.local_only = local_only
        self.retrieval = retrieval

        self.model = None
        self.index = None
        self.vectors = None
        self.lexical = None

        self.cuisines = sorted({
            label
            for row in self.reviews
            for label in CUISINES
            if self.matches_cuisine(row, label)
        })

        # Lexical retrieval
        if retrieval in ('bm25', 'tfidf', 'hybrid'):

            from lexical_retrieval import LexicalRetriever

            documents = [
                row['clean_text']
                for row in self.reviews
            ]

            lexical_method = (
                'bm25'
                if retrieval == 'hybrid'
                else retrieval
            )

            self.lexical = LexicalRetriever(
                documents,
                method=lexical_method
            )

            if retrieval != 'hybrid':
                return

        if retrieval not in ('semantic', 'hybrid'):
            raise ValueError(
                f'Unsupported retrieval: {retrieval}'
            )

        # Existing semantic retrieval

        # Existing semantic retrieval
        digest = hashlib.sha256(
            f"{model}|raw-text-v1".encode()
        )

        with path.open('rb') as stream:
            for block in iter(
                lambda: stream.read(1024 * 1024),
                b''
            ):
                digest.update(block)

        cache = Path(
            os.getenv(
                "EMBEDDING_CACHE_DIR",
                str(path.parent / ".reviewradar-cache")
            )
        )

        cache.mkdir(parents=True, exist_ok=True)

        vectors = cache / f'{digest.hexdigest()}.npy'

        if vectors.exists():
            self.vectors = np.load(
                vectors,
                allow_pickle=False
            )

        else:
            self.vectors = self.encode([
                review_text(row)
                for row in self.reviews
            ])

            with tempfile.NamedTemporaryFile(
                dir=cache,
                suffix='.npy',
                delete=False
            ) as output:
                temporary = Path(output.name)

                np.save(
                    output,
                    self.vectors,
                    allow_pickle=False
                )

            temporary.replace(vectors)

        if backend == 'faiss':
            import faiss

            self.index = faiss.IndexFlatIP(
                self.vectors.shape[1]
            )

            self.index.add(self.vectors)


    @staticmethod
    def matches_cuisine(row, cuisine):
        categories = {name.strip().casefold() for name in row['categories'].split(',')}
        options = {'american': {'american', 'american (new)', 'american (traditional)'},
                   'japanese': {'japanese', 'sushi bars'}}
        return bool(categories & options.get(cuisine.casefold(), {cuisine.casefold()}))

    def encode(self, texts):
        import torch
        from transformers import AutoModel, AutoTokenizer

        if self.model is None:
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name, local_files_only=self.local_only)
            self.model = AutoModel.from_pretrained(self.model_name, local_files_only=self.local_only).eval()
        batches = []
        with torch.inference_mode():
            for start in range(0, len(texts), 32):
                tokens = self.tokenizer(texts[start:start + 32], padding=True, truncation=True,
                                        max_length=256, return_tensors='pt')
                hidden = self.model(**tokens).last_hidden_state
                if self.model_name.casefold().startswith('baai/bge-'):
                    pooled = hidden[:, 0]
                else:
                    mask = tokens['attention_mask'].unsqueeze(-1)
                    pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1)
                batches.append(torch.nn.functional.normalize(pooled, dim=1).cpu().numpy())
        return np.ascontiguousarray(np.vstack(batches), dtype=np.float32)



    def semantic_scores(self, query):
        """Return one semantic score per review."""

        vector = self.encode([query])

        if self.index is None:
            return self.vectors @ vector[0]

        distances, indices = self.index.search(
            vector,
            len(self.reviews)
        )

        scores = np.empty(
            len(self.reviews),
            dtype=np.float32
        )

        scores[indices[0]] = distances[0]

        return scores

    def ranked_indices(self, scores, indices):
        """Sort review indices deterministically."""

        return sorted(
            indices,
            key=lambda i: (
                -scores[i],
                self.reviews[i]['review_id']
            )
        )

    def hybrid_scores(self, query, eligible_indices):
        """Fuse BM25 and MiniLM review rankings."""

        bm25_scores = self.lexical.score(query)
        semantic_scores = self.semantic_scores(query)

        bm25_ranking = self.ranked_indices(
            bm25_scores,
            eligible_indices
        )

        semantic_ranking = self.ranked_indices(
            semantic_scores,
            eligible_indices
        )

        fused = reciprocal_rank_fusion(
            [
                bm25_ranking,
                semantic_ranking
            ],
            k=60,
            weights=[0.5, 0.5]
        )

        scores = np.zeros(
            len(self.reviews),
            dtype=np.float64
        )

        for index, score in fused:
            scores[index] = score

        return scores


    def retrieve(
        self,
        query,
        cuisine=None,
        reviews_per_business=8
    ):
        cuisine, preferences = parse_query(
            query,
            cuisine
        )

        # 1. Identify cuisine-eligible reviews
        eligible_indices = [
            i
            for i, row in enumerate(self.reviews)
            if not cuisine
            or self.matches_cuisine(row, cuisine)
        ]

        if not eligible_indices:
            return cuisine, preferences, {}

        # 2. Calculate document relevance
        if self.retrieval in ('bm25', 'tfidf'):

            scores = self.lexical.score(query)

        elif self.retrieval == 'semantic':

            scores = self.semantic_scores(query)

        elif self.retrieval == 'hybrid':

            scores = self.hybrid_scores(
                query,
                eligible_indices
            )

        else:

            raise ValueError(
                f'Unsupported retrieval: {self.retrieval}'
            )

        # 3. Sort eligible reviews
        ranked_indices = self.ranked_indices(
            scores,
            eligible_indices
        )

        # 4. Aggregate reviews by restaurant
        by_business = defaultdict(list)

        for index in ranked_indices:

            row = self.reviews[index]

            group = by_business[
                row['business_id']
            ]

            if len(group) < reviews_per_business:

                group.append(
                    dict(
                        row,
                        similarity=float(scores[index])
                    )
                )

        return cuisine, preferences, dict(by_business)




def score_restaurant(reviews, preferences, weights, cap):
    properties = defaultdict(list)
    review_statements = [
        (review['review_id'], statements(review_text(review)))
        for review in reviews
    ] if preferences else []
    for pref in preferences:
        evidence = {'support': [], 'contradict': []}
        counts = Counter()
        for review_id, excerpts_for_review in review_statements:
            hits = defaultdict(list)
            for statement in excerpts_for_review:
                hits[judge(statement, pref)].append(statement)
            for direction, excerpts in hits.items():
                if direction in evidence and len(evidence[direction]) < cap:
                    evidence[direction].append(dict(review_id=review_id, excerpt=excerpts[0]))
            if not hits['support'] and not hits['contradict']:
                counts['unknown'] += 1
        pos, neg = len(evidence['support']), len(evidence['contradict'])
        status = 'mixed' if pos and neg else 'support' if pos else 'contradict' if neg else 'unknown'
        properties[pref.aspect].append(dict(property=pref.property, direction=pref.direction, status=status,
                                           score=(pos - neg) / (pos + neg + 2),
                                           unknown_reviews=counts['unknown'], **evidence))
    aspect_scores = {aspect: sum(item['score'] for item in items) / len(items)
                     for aspect, items in properties.items()}
    active = {aspect: float(weights.get(aspect, 0)) for aspect in aspect_scores}
    if any(not np.isfinite(value) or value < 0 for value in active.values()):
        raise ValueError('Aspect weights must be finite and nonnegative.')
    total = sum(active.values())
    normalized = {aspect: value / total for aspect, value in active.items()} if total else {}
    score = sum(normalized[aspect] * aspect_scores[aspect] for aspect in normalized)
    return score, dict(properties), aspect_scores, normalized


def rank(candidates, preferences, weights, cap=3, limit=5):
    restaurants = []
    for identifier, reviews in candidates.items():
        similarities = [row['similarity'] for row in reviews[:3]]
        baseline = sum(similarities) / len(similarities)
        score, evidence, aspects, normalized = score_restaurant(reviews, preferences, weights, cap)
        restaurants.append(dict(business_id=identifier, name=reviews[0]['business_name'],
                                baseline_score=baseline, score=score, evidence=evidence,
                                aspect_scores=aspects, normalized_weights=normalized))
    baseline = sorted(restaurants, key=lambda row: (-row['baseline_score'], row['business_id']))
    weighted = sorted(restaurants, key=lambda row: (-row['score'], -row['baseline_score'], row['business_id']))
    return baseline[:limit], weighted[:limit]


def search(engine, query, cuisine=None, weights=None):
    weights = dict.fromkeys(ASPECTS, 1) if weights is None else weights
    if any(not np.isfinite(weights.get(aspect, 0)) or weights.get(aspect, 0) < 0
           for aspect in ASPECTS):
        raise ValueError('Aspect weights must be finite and nonnegative.')
    cuisine, preferences, candidates = engine.retrieve(query, cuisine)
    baseline, weighted = rank(candidates, preferences, weights)
    return dict(cuisine=cuisine, preferences=[asdict(item) for item in preferences],
                candidates=len(candidates), baseline=baseline, weighted=weighted)


def search_options(parser):
    parser.add_argument(
        '--data',
        type=Path,
        default=DEFAULT_DATA
    )

    parser.add_argument(
        '--model',
        default=MODEL
    )

    parser.add_argument(
        '--backend',
        choices=('faiss', 'numpy'),
        default='faiss'
    )

    parser.add_argument(
        '--retrieval',
        choices=('bm25', 'tfidf', 'semantic', 'hybrid'),
        default='semantic'
    )

    parser.add_argument(
        '--local-only',
        action='store_true'
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    search_options(parser)
    parser.add_argument('query', nargs='?')
    parser.add_argument('--cuisine', default='Auto')
    parser.add_argument('--audit', action='store_true')
    for aspect in ASPECTS:
        parser.add_argument(f'--{aspect}', type=float, default=1)
    args = parser.parse_args()
    if args.audit:
        rows = load_reviews(args.data)
        categories = {row['business_id']: row['categories'] for row in rows}
        summary = Counter(label.strip() for labels in categories.values() for label in labels.split(',') if label.strip())
        print(json.dumps(dict(reviews=len(rows), restaurants=len(categories), categories=summary), indent=2))
    else:
        if not args.query:
            parser.error('supply a query or --audit')
        engine = SearchEngine(
            path=args.data,
            model=args.model,
            backend=args.backend,
            local_only=args.local_only,
            retrieval=args.retrieval
        )
        weights = {aspect: getattr(args, aspect) for aspect in ASPECTS}
        print(json.dumps(search(engine, args.query, args.cuisine, weights), indent=2))
