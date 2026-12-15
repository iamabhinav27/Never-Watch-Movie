
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

MOVIELENS = ROOT / "data/raw/movielens"
TMDB = ROOT / "data/raw/tmdb"

# Load datasets
movies = pd.read_csv(MOVIELENS / "movies.csv")
ratings = pd.read_csv(MOVIELENS / "ratings.csv")
links = pd.read_csv(MOVIELENS / "links.csv")
tags = pd.read_csv(MOVIELENS / "tags.csv")

tmdb = pd.read_csv(
    TMDB / "tmdb_movies.csv",
    low_memory=False
)

datasets = {
    "MovieLens Movies": movies,
    "MovieLens Ratings": ratings,
    "MovieLens Links": links,
    "MovieLens Tags": tags,
    "TMDB Movies": tmdb
}

# Dataset overview
print("=" * 70)
print("NEVER WATCH MOVIE")
print("DATASET VALIDATION REPORT")
print("=" * 70)

for name, df in datasets.items():
    print(f"\n{name}")
    print("-" * 50)
    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")
    print(f"Duplicate rows: {df.duplicated().sum()}")
    print(f"Missing values: {df.isna().sum().sum()}")

# Metadata completeness
print("\n" + "=" * 70)
print("TMDB METADATA COMPLETENESS")
print("=" * 70)

json_columns = {
    "genres",
    "keywords",
    "cast",
    "directors",
    "spoken_languages",
    "production_countries",
    "production_companies",
    "certifications"
}


def is_missing(value, column):

    if pd.isna(value):
        return True

    if not str(value).strip():
        return True

    if column in json_columns:
        try:
            return not bool(json.loads(value))
        except (ValueError, TypeError):
            return True

    if column == "runtime":
        return value <= 0

    return False


for column in tmdb.columns:

    missing = tmdb[column].apply(
        lambda value: is_missing(value, column)
    ).sum()

    available = len(tmdb) - missing
    percentage = available / len(tmdb) * 100 if len(tmdb) else 0

    print(
        f"{column:25} | "
        f"Available: {available:5} | "
        f"Missing: {missing:5} | "
        f"{percentage:6.2f}%"
    )

# Validate movie identifiers
print("\n" + "=" * 70)
print("MOVIE ID VALIDATION")
print("=" * 70)

ml_ids = set(
    links["tmdbId"].dropna().astype(int)
)

tmdb_ids = set(
    tmdb["tmdb_id"].dropna().astype(int)
)

matched_ids = ml_ids.intersection(tmdb_ids)

print("MovieLens duplicate IDs:",
      movies["movieId"].duplicated().sum())

print("TMDB duplicate IDs:",
      tmdb["tmdb_id"].duplicated().sum())

print("Missing MovieLens TMDB IDs:",
      links["tmdbId"].isna().sum())

print("Matched movie IDs:", len(matched_ids))
print("Unmatched TMDB IDs:", len(tmdb_ids - ml_ids))

match_rate = (
    len(matched_ids) / len(tmdb_ids) * 100
    if tmdb_ids else 0
)

print(f"Matching rate: {match_rate:.2f}%")

# Required columns
print("\n" + "=" * 70)
print("ESSENTIAL ATTRIBUTE VALIDATION")
print("=" * 70)

required_columns = [
    "tmdb_id",
    "title",
    "overview",
    "genres",
    "keywords",
    "cast",
    "directors",
    "runtime",
    "release_date",
    "original_language",
    "vote_average",
    "vote_count",
    "poster_path",
    "certifications"
]

missing_columns = []

for column in required_columns:

    if column in tmdb.columns:
        print(f"[PASS] {column}")
    else:
        print(f"[FAIL] {column}")
        missing_columns.append(column)

# Content classification
print("\n" + "=" * 70)
print("CONTENT CLASSIFICATION")
print("=" * 70)

if "adult" in tmdb.columns:
    print(
        "Adult-designated records:",
        tmdb["adult"].astype(str).str.lower().eq("true").sum()
    )

print("Regional age certifications require further validation.")

# Final summary
print("\n" + "=" * 70)
print("FINAL DATASET SUMMARY")
print("=" * 70)

print(f"MovieLens movies   : {len(movies):,}")
print(f"Historical ratings : {len(ratings):,}")
print(f"Unique users       : {ratings['userId'].nunique():,}")
print(f"User tags          : {len(tags):,}")
print(f"TMDB movies        : {len(tmdb):,}")
print(f"TMDB attributes    : {len(tmdb.columns)}")
print(f"Matched movies     : {len(matched_ids):,}")
print(f"Matching rate      : {match_rate:.2f}%")
print(f"Missing columns    : {missing_columns}")

print("\nDATASET INSPECTION COMPLETED")
print("=" * 70)
