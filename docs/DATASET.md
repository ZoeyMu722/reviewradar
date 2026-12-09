# Dataset and preprocessing

## Sources

- [Yelp Open Dataset](https://www.yelp.com/dataset)
- [Yelp dataset on Kaggle](https://www.kaggle.com/datasets/yelp-dataset/yelp-dataset)
- [Philadelphia review archive](https://www.kaggle.com/datasets/reisdrj/finaldata)

Review the applicable source terms before downloading or redistributing data. The exact project CSVs are not committed to Git. Contact the team for authorized access to the existing subset.

## Verified dataset statistics

| File | Reviews | Businesses | Columns |
|---|---:|---:|---:|
| `data/raw/all_reviews_dataset.csv` | 71,587 | 9,108 | 10 |
| `data/processed/restaurant_reviews.csv` | 51,308 | 3,920 | 10 |
| `data/processed/philadelphia_reviews.csv` | 9,130 | 466 | 10 |
| `data/philadelphia_yelp_enriched.csv` | 9,130 | 466 | 11 |

All four files have unique review IDs. The enriched file has zero missing raw-text values. The existing `data/philadelphia_yelp.csv` is byte-identical to the processed Philadelphia CSV (SHA-256: `c8bd69dcc16c0584f02e3d56faad3b7002b6a8f6a28d78d1ee1f854a0ea2a4a8`).

## Original pipeline

From the repository root, install `requirements-local.txt` in a Python 3.12 environment. Place `yelp_academic_dataset_review.json`, `yelp_academic_dataset_business.json`, and `finaldata.zip` in `data/raw/`. The ZIP must contain `Philadelphia_data.csv` with review_id, business_id and text columns.

**Warning:** these scripts write to the standard dataset paths. Back up existing CSVs or use a separate checkout before rebuilding.

```bash
python scripts/data/build_dataset.py
python scripts/data/preprocess_reviews.py
python scripts/data/restore_raw_text.py
```

1. Build: read up to the first 80,000 review records, lowercase and remove non-alphanumeric characters except whitespace, normalize whitespace, inner join business metadata, calculate review length, drop missing values and reviews at or below the tenth length percentile.
2. Filter: require the exact Restaurants category label, filter city to Philadelphia, remove missing identifiers/text, blank reviews and duplicate review IDs.
3. Restore: match original text by review_id and business_id, reject conflicting or missing matches, write the enriched CSV.

The final schema is business_id, business_name, city, state, categories, review_id, clean_text, date, review_stars, review_length, raw_text. Lexical retrieval uses clean_text; semantic retrieval and evidence extraction use original text when available.

## Alternative sampling

`python scripts/data/prepare_data.py --help` describes an alternative deterministic sampling procedure using SHA-256 business ordering and seeded reservoir sampling. Its default output is `data/processed/alternative_sample.csv`. It is not the original dataset pipeline and is not expected to reproduce identical review IDs. Archive mode requires both `data_philadelphia.csv` and `Philadelphia_data.csv`.

## Reproducibility limits

The existing CSV counts and duplicate-file checksum have been verified. End-to-end regeneration after script relocation has not yet been verified; source release and input ordering matter. The exact source release and redistribution permissions have not been confirmed. Historical reviews may describe restaurants that have since closed or changed.
