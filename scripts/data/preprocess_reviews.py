import pandas as pd
from pathlib import Path

# Project root: ReviewRadar/
BASE_DIR = Path(__file__).resolve().parents[2]

# CSV file path
DATA_PATH = BASE_DIR / "data" / "raw" / "all_reviews_dataset.csv"

print("Looking for CSV at:", DATA_PATH)
print("File exists:", DATA_PATH.exists())

if not DATA_PATH.exists():
    raise FileNotFoundError(f"CSV file not found: {DATA_PATH}")

df = pd.read_csv(DATA_PATH)

print("Successfully loaded dataset!")
print("Dataset shape:", df.shape)
print("Columns:", df.columns.tolist())

# Identify restaurants using exact category labels
def is_restaurant(categories):
    labels = {
        x.strip().lower()
        for x in str(categories).split(",")
    }
    return "restaurants" in labels


restaurants = df[df["categories"].apply(is_restaurant)].copy()

print("\nRestaurant reviews:", len(restaurants))
print("Unique restaurants:", restaurants["business_id"].nunique())

print("\nTop cities:")
print(restaurants["city"].value_counts().head(10))

print("\nReviews per restaurant:")
print(
    restaurants.groupby("business_id")
    .size()
    .describe()
)

print("\nReview star distribution:")
print(restaurants["review_stars"].value_counts().sort_index())

# Save processed restaurant reviews
OUTPUT_DIR = BASE_DIR / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

restaurants.to_csv(
    OUTPUT_DIR / "restaurant_reviews.csv",
    index=False
)

print("\nRestaurant dataset saved successfully!")


# ==================================================
# ReviewRadar - Dataset Profiling Part 2
# ==================================================

# 1. Restaurant coverage by city
city_stats = (
    restaurants.groupby("city")
    .agg(
        reviews=("review_id", "count"),
        businesses=("business_id", "nunique")
    )
    .sort_values("reviews", ascending=False)
)

city_stats["reviews_per_business"] = (
    city_stats["reviews"] / city_stats["businesses"]
)

print("\n========== CITY STATISTICS ==========")
print(city_stats.head(15).to_string())


# 2. Review coverage thresholds
review_counts = restaurants.groupby("business_id").size()

print("\n========== REVIEW COVERAGE ==========")

for threshold in [5, 10, 15, 20, 30]:
    eligible = review_counts[review_counts >= threshold]

    print(
        f">= {threshold} reviews: "
        f"{len(eligible)} restaurants"
    )


# 3. Cuisine category statistics
cuisines = [
    "Italian",
    "Chinese",
    "Mexican",
    "Japanese",
    "Thai",
    "Indian",
    "American (Traditional)",
    "American (New)",
    "Vietnamese",
    "Mediterranean"
]

print("\n========== CUISINE STATISTICS ==========")

for cuisine in cuisines:

    matches = restaurants[
        restaurants["categories"].fillna("").apply(
            lambda value: cuisine.lower() in {
                x.strip().lower()
                for x in value.split(",")
            }
        )
    ]

    print(
        f"{cuisine:25s} "
        f"Restaurants: {matches['business_id'].nunique():5d} "
        f"Reviews: {len(matches):6d}"
    )


# 4. Philadelphia restaurant coverage
philly = restaurants[
    restaurants["city"].str.strip().str.lower()
    == "philadelphia"
]

philly_counts = philly.groupby("business_id").size()

print("\n========== PHILADELPHIA ==========")
print("Restaurants:", philly["business_id"].nunique())
print("Reviews:", len(philly))

for threshold in [5, 10, 15, 20]:
    print(
        f"Restaurants with >= {threshold} reviews:",
        (philly_counts >= threshold).sum()
    )


# ==================================================
# ReviewRadar - Step 3: Philadelphia Dataset
# ==================================================

philadelphia = restaurants[
    restaurants["city"].fillna("")
    .str.strip()
    .str.casefold()
    .eq("philadelphia")
].copy()

# Remove rows without essential identifiers or text
philadelphia = philadelphia.dropna(
    subset=["business_id", "review_id", "clean_text"]
)

# Remove blank reviews
philadelphia = philadelphia[
    philadelphia["clean_text"].astype(str).str.strip().ne("")
]

# Remove duplicate review IDs
philadelphia = philadelphia.drop_duplicates(
    subset=["review_id"]
)

# Save the dataset
OUTPUT_PATH = OUTPUT_DIR / "philadelphia_reviews.csv"

philadelphia.to_csv(
    OUTPUT_PATH,
    index=False,
    encoding="utf-8"
)

print("\n========== FINAL DATASET ==========")
print("Restaurants:", philadelphia["business_id"].nunique())
print("Reviews:", len(philadelphia))
print("Saved to:", OUTPUT_PATH)

# Verify uniqueness
assert philadelphia["review_id"].is_unique
assert philadelphia["clean_text"].notna().all()
