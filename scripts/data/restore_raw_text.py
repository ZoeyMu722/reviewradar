
"""Restore original review text without changing the dataset."""

from pathlib import Path
from zipfile import ZipFile

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[2]

SOURCE = BASE_DIR / "data/raw/finaldata.zip"

DATASET = BASE_DIR / "data/processed/philadelphia_reviews.csv"

OUTPUT = BASE_DIR / "data/philadelphia_yelp_enriched.csv"

KEYS = ["review_id", "business_id"]

CHUNK_SIZE = 20000


def main():

    # 1. Load the existing dataset
    df = pd.read_csv(
        DATASET,
        dtype={key: str for key in KEYS}
    )

    if df[KEYS].isna().any().any():
        raise ValueError("Missing review or business IDs.")

    if df["review_id"].duplicated().any():
        raise ValueError("Duplicate review IDs found.")

    target_ids = set(
        df[KEYS].itertuples(index=False, name=None)
    )

    print("Target reviews:", len(df))
    print("Target restaurants:", df["business_id"].nunique())

    matched = {}
    scanned = 0

    # 2. Read original CSV directly from ZIP
    with ZipFile(SOURCE) as archive:

        members = [
            name for name in archive.namelist()
            if Path(name).name == "Philadelphia_data.csv"
        ]

        if len(members) != 1:
            raise ValueError(
                "Expected exactly one Philadelphia_data.csv"
            )

        print("Source CSV:", members[0])

        with archive.open(members[0]) as source:

            chunks = pd.read_csv(
                source,
                usecols=["review_id", "business_id", "text"],
                dtype=str,
                chunksize=CHUNK_SIZE,
                keep_default_na=False
            )

            for chunk in chunks:

                scanned += len(chunk)

                subset = chunk[
                    chunk["review_id"].isin(df["review_id"])
                ]

                for row in subset.itertuples(index=False):

                    key = (row.review_id, row.business_id)

                    if key not in target_ids:
                        continue

                    if not row.text.strip():
                        continue

                    if key in matched and matched[key] != row.text:
                        raise ValueError(
                            f"Conflicting source review: {key}"
                        )

                    matched[key] = row.text

                if scanned % 100000 == 0:
                    print(
                        f"Scanned: {scanned:,} | "
                        f"Matched: {len(matched):,}/{len(df):,}"
                    )

    # 3. Attach raw text using exact IDs
    df["raw_text"] = [
        matched.get(key)
        for key in df[KEYS].itertuples(
            index=False, name=None
        )
    ]

    missing = df["raw_text"].isna().sum()

    print("\n=== RESTORATION SUMMARY ===")
    print("Source reviews scanned:", scanned)
    print("Total target reviews:", len(df))
    print("Matched reviews:", len(matched))
    print("Missing reviews:", missing)
    print("Coverage:", f"{len(matched) / len(df):.2%}")

    # 4. Validate before saving
    if missing:
        missing_path = BASE_DIR / "data/missing_raw_reviews.csv"

        df.loc[
            df["raw_text"].isna(),
            KEYS + ["business_name"]
        ].to_csv(missing_path, index=False)

        print("Missing IDs saved to:", missing_path)

        raise RuntimeError(
            "Incomplete restoration. Original dataset unchanged."
        )

    assert len(df) == len(target_ids)

    # 5. Save a new dataset
    df.to_csv(OUTPUT, index=False)

    print("\nSaved:", OUTPUT)
    print("Shape:", df.shape)
    print("Restaurants:", df["business_id"].nunique())

    # 6. Display examples
    print("\n=== SAMPLE REVIEWS ===")

    for _, row in df.sample(3, random_state=547).iterrows():

        print("\nRestaurant:", row["business_name"])
        print("Review ID:", row["review_id"])

        print("\nClean text:")
        print(row["clean_text"][:500])

        print("\nRaw text:")
        print(row["raw_text"][:500])


if __name__ == "__main__":
    main()
