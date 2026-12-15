from IPython.display import display
#!/usr/bin/env python
# coding: utf-8

# In[1]:


import json
from pathlib import Path

import numpy as np
import pandas as pd

pd.set_option("display.max_columns", 60)
pd.set_option("display.max_colwidth", 100)

print("Libraries imported successfully!")


# In[3]:


ROOT = Path(__file__).resolve().parents[1]

MOVIELENS = ROOT / "data/raw/movielens"
TMDB = ROOT / "data/raw/tmdb"
PROCESSED = ROOT / "data/processed"

PROCESSED.mkdir(parents=True, exist_ok=True)

MOVIELENS = ROOT / "data/raw/movielens"
TMDB = ROOT / "data/raw/tmdb"
PROCESSED = ROOT / "data/processed"

PROCESSED.mkdir(parents=True, exist_ok=True)

print("Project root:", ROOT)
print("MovieLens available:", MOVIELENS.exists())
print("TMDB available:", TMDB.exists())
print("Processed folder:", PROCESSED.exists())


# In[5]:


ml_movies = pd.read_csv(
    MOVIELENS / "movies.csv"
)

ml_links = pd.read_csv(
    MOVIELENS / "links.csv",
    dtype={
        "imdbId": "string",
        "tmdbId": "Int64"
    }
)

ml_ratings = pd.read_csv(
    MOVIELENS / "ratings.csv"
)

ml_tags = pd.read_csv(
    MOVIELENS / "tags.csv"
)

tmdb_movies = pd.read_csv(
    TMDB / "tmdb_movies.csv",
    low_memory=False,
    dtype={"tmdb_id": "Int64"}
)

print("MovieLens movies:", len(ml_movies))
print("MovieLens ratings:", len(ml_ratings))
print("MovieLens tags:", len(ml_tags))
print("TMDB movies:", len(tmdb_movies))


# In[6]:


ml_catalog = ml_movies.merge(
    ml_links,
    on="movieId",
    how="inner",
    validate="one_to_one"
)

ml_catalog = ml_catalog.rename(
    columns={
        "movieId": "movie_id",
        "tmdbId": "tmdb_id",
        "imdbId": "movielens_imdb_id",
        "title": "movielens_title",
        "genres": "movielens_genres"
    }
)

ml_catalog = ml_catalog.dropna(
    subset=["tmdb_id"]
)

print("Movies with valid TMDB IDs:", len(ml_catalog))

display(ml_catalog.head())


# In[8]:


merged = ml_catalog.merge(
    tmdb_movies,
    on="tmdb_id",
    how="inner",
    validate="many_to_one"
)

print("Total merged rows:", len(merged))
print("Total attributes:", len(merged.columns))
print("Unique TMDB IDs:", merged["tmdb_id"].nunique())
print("Duplicate TMDB IDs:", merged["tmdb_id"].duplicated().sum())

display(
    merged[
        ["movie_id", "tmdb_id", "title",
         "runtime", "vote_average"]
    ].head(10)
)


# In[10]:


duplicate_mappings = merged[
    merged["tmdb_id"].duplicated(keep=False)
].sort_values("tmdb_id")

print("Rows involved in duplicate mappings:",
      len(duplicate_mappings))

display(
    duplicate_mappings[
        ["movie_id", "tmdb_id", "movielens_title", "title"]
    ]
)


# In[11]:


quality_checks = {
    "Invalid runtime":
        (merged["runtime"] <= 0).sum(),

    "Invalid rating":
        (~merged["vote_average"].between(0, 10)).sum(),

    "Negative vote count":
        (merged["vote_count"] < 0).sum(),

    "Zero vote count":
        (merged["vote_count"] == 0).sum(),

    "Zero budget":
        (merged["budget"] == 0).sum(),

    "Zero revenue":
        (merged["revenue"] == 0).sum(),

    "Invalid release date":
        pd.to_datetime(
            merged["release_date"],
            errors="coerce"
        ).isna().sum()
}

display(
    pd.DataFrame(
        quality_checks.items(),
        columns=["Quality Check", "Affected Records"]
    )
)


# In[12]:


# Create a mapping from duplicate IDs to canonical IDs

canonical_ids = (
    merged.groupby("tmdb_id")["movie_id"]
    .min()
    .to_dict()
)

movie_id_mapping = dict(zip(
    merged["movie_id"],
    merged["tmdb_id"].map(canonical_ids)
))

movies_cleaned = (
    merged.sort_values("movie_id")
    .drop_duplicates(subset=["tmdb_id"], keep="first")
    .copy()
    .reset_index(drop=True)
)

print("Rows before deduplication:", len(merged))
print("Rows after deduplication:", len(movies_cleaned))

print(
    "Remaining duplicate TMDB IDs:",
    movies_cleaned["tmdb_id"].duplicated().sum()
)

print(
    "Remaining duplicate MovieLens IDs:",
    movies_cleaned["movie_id"].duplicated().sum()
)


# In[13]:


ratings_cleaned = ml_ratings[
    ml_ratings["movieId"].isin(movie_id_mapping)
].copy()

ratings_cleaned["movieId"] = (
    ratings_cleaned["movieId"]
    .map(movie_id_mapping)
    .astype(int)
)

ratings_cleaned = ratings_cleaned.rename(
    columns={
        "movieId": "movie_id",
        "userId": "user_id"
    }
)

# Remove invalid ratings
ratings_cleaned = ratings_cleaned[
    ratings_cleaned["rating"].between(0.5, 5)
]

# Retain the latest rating if a user rated
# the same canonical movie more than once

ratings_cleaned = (
    ratings_cleaned
    .sort_values("timestamp")
    .drop_duplicates(
        subset=["user_id", "movie_id"],
        keep="last"
    )
    .reset_index(drop=True)
)

print("Original ratings:", len(ml_ratings))
print("Retained ratings:", len(ratings_cleaned))
print("Unique users:", ratings_cleaned["user_id"].nunique())

display(ratings_cleaned.head())


# In[14]:


tags_cleaned = ml_tags[
    ml_tags["movieId"].isin(movie_id_mapping)
].copy()

tags_cleaned["movieId"] = (
    tags_cleaned["movieId"]
    .map(movie_id_mapping)
    .astype(int)
)

tags_cleaned = tags_cleaned.rename(
    columns={
        "movieId": "movie_id",
        "userId": "user_id"
    }
)

tags_cleaned["tag"] = (
    tags_cleaned["tag"]
    .astype("string")
    .str.strip()
    .str.lower()
)

tags_cleaned = tags_cleaned.dropna(subset=["tag"])

tags_cleaned = tags_cleaned[
    tags_cleaned["tag"] != ""
]

tags_cleaned = (
    tags_cleaned
    .sort_values("timestamp")
    .drop_duplicates(
        subset=["user_id", "movie_id", "tag"],
        keep="last"
    )
    .reset_index(drop=True)
)

print("Original tags:", len(ml_tags))
print("Retained tags:", len(tags_cleaned))

display(tags_cleaned.head())


# In[15]:


financial_columns = ["budget", "revenue"]

for column in financial_columns:

    movies_cleaned[column] = pd.to_numeric(
        movies_cleaned[column],
        errors="coerce"
    )

    movies_cleaned.loc[
        movies_cleaned[column] <= 0,
        column
    ] = np.nan

print("Missing financial information:")

display(
    movies_cleaned[financial_columns]
    .isna()
    .sum()
    .to_frame("Missing Records")
)


# In[16]:


text_columns = [
    "title",
    "original_title",
    "overview",
    "tagline"
]

for column in text_columns:

    movies_cleaned[column] = (
        movies_cleaned[column]
        .fillna("")
        .astype(str)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

print("Text attributes cleaned successfully!")

display(
    movies_cleaned[
        ["title", "overview", "tagline"]
    ].head()
)


# In[17]:


def normalize_list(value):

    if isinstance(value, str):

        try:
            value = json.loads(value)

        except (ValueError, TypeError):
            return []

    if not isinstance(value, list):
        return []

    cleaned = []

    for item in value:

        if isinstance(item, dict):
            item = item.get("name", "")

        if isinstance(item, str):

            item = " ".join(item.split())

            if item:
                cleaned.append(item)

    # Remove duplicates while preserving order
    return list(dict.fromkeys(cleaned))


# In[18]:


list_columns = [
    "genres",
    "keywords",
    "cast",
    "directors",
    "spoken_languages",
    "production_countries",
    "production_companies"
]

for column in list_columns:

    movies_cleaned[column] = (
        movies_cleaned[column]
        .apply(normalize_list)
    )

print("Movie metadata normalized successfully!")

display(
    movies_cleaned[
        ["title", "genres", "keywords", "cast", "directors"]
    ].head()
)


# In[19]:


similarity_columns = [
    "genres",
    "keywords",
    "cast",
    "directors"
]

for column in similarity_columns:

    movies_cleaned[f"has_{column}"] = (
        movies_cleaned[column]
        .apply(lambda values: len(values) > 0)
    )

movies_cleaned["has_overview"] = (
    movies_cleaned["overview"].str.len() > 0
)

availability_columns = [
    "has_overview",
    "has_genres",
    "has_keywords",
    "has_cast",
    "has_directors"
]

availability_report = pd.DataFrame({
    "Feature": availability_columns,
    "Available": [
        movies_cleaned[c].sum()
        for c in availability_columns
    ],
    "Missing": [
        (~movies_cleaned[c]).sum()
        for c in availability_columns
    ]
})

display(availability_report)


# In[20]:


numeric_columns = [
    "runtime",
    "vote_average",
    "vote_count",
    "popularity"
]

for column in numeric_columns:

    movies_cleaned[column] = pd.to_numeric(
        movies_cleaned[column],
        errors="coerce"
    )

movies_cleaned.loc[
    movies_cleaned["runtime"] <= 0,
    "runtime"
] = np.nan

movies_cleaned.loc[
    ~movies_cleaned["vote_average"].between(0, 10),
    "vote_average"
] = np.nan

for column in ["vote_count", "popularity"]:

    movies_cleaned.loc[
        movies_cleaned[column] < 0,
        column
    ] = np.nan

print("Numerical attributes cleaned.")

display(movies_cleaned[numeric_columns].describe().T)


# In[21]:


movies_cleaned["release_date"] = pd.to_datetime(
    movies_cleaned["release_date"],
    errors="coerce"
)

movies_cleaned["release_year"] = (
    movies_cleaned["release_date"]
    .dt.year
    .astype("Int64")
)

movies_cleaned["release_decade"] = (
    movies_cleaned["release_year"] // 10 * 10
)

display(
    movies_cleaned[
        ["title", "release_date",
         "release_year", "release_decade"]
    ].head(10)
)


# In[22]:


def normalize_certifications(value):

    if isinstance(value, str):

        try:
            value = json.loads(value)

        except (ValueError, TypeError):
            return {}

    if not isinstance(value, dict):
        return {}

    result = {}

    for country, certificates in value.items():

        if not isinstance(certificates, list):
            continue

        cleaned = [
            str(cert).strip().upper()
            for cert in certificates
            if cert and str(cert).strip()
        ]

        if cleaned:
            result[country.upper()] = list(
                dict.fromkeys(cleaned)
            )

    return result


movies_cleaned["certifications"] = (
    movies_cleaned["certifications"]
    .apply(normalize_certifications)
)

movies_cleaned["certification_us"] = (
    movies_cleaned["certifications"]
    .apply(lambda x: x.get("US", []))
)

movies_cleaned["certification_in"] = (
    movies_cleaned["certifications"]
    .apply(lambda x: x.get("IN", []))
)

movies_cleaned["has_certification"] = (
    movies_cleaned["certifications"]
    .apply(bool)
)

print(
    "Movies with certification:",
    movies_cleaned["has_certification"].sum()
)

print(
    "Movies without certification:",
    (~movies_cleaned["has_certification"]).sum()
)


# In[23]:


valid_movie_ids = set(movies_cleaned["movie_id"])

validation_report = {
    "Total cleaned movies":
        len(movies_cleaned),

    "Total movie attributes":
        len(movies_cleaned.columns),

    "Duplicate MovieLens IDs":
        movies_cleaned["movie_id"].duplicated().sum(),

    "Duplicate TMDB IDs":
        movies_cleaned["tmdb_id"].duplicated().sum(),

    "Missing movie titles":
        movies_cleaned["title"].eq("").sum(),

    "Missing overviews":
        movies_cleaned["overview"].eq("").sum(),

    "Invalid runtime":
        movies_cleaned["runtime"].isna().sum(),

    "Invalid release dates":
        movies_cleaned["release_date"].isna().sum(),

    "Retained ratings":
        len(ratings_cleaned),

    "Retained tags":
        len(tags_cleaned),

    "Orphan rating records":
        (~ratings_cleaned["movie_id"].isin(valid_movie_ids)).sum(),

    "Orphan tag records":
        (~tags_cleaned["movie_id"].isin(valid_movie_ids)).sum(),

    "Duplicate user-movie ratings":
        ratings_cleaned.duplicated(
            ["user_id", "movie_id"]
        ).sum()
}

display(
    pd.DataFrame(
        validation_report.items(),
        columns=["Validation Check", "Result"]
    )
)


# In[24]:


assert movies_cleaned["movie_id"].is_unique
assert movies_cleaned["tmdb_id"].is_unique

assert ratings_cleaned["movie_id"].isin(
    valid_movie_ids
).all()

assert tags_cleaned["movie_id"].isin(
    valid_movie_ids
).all()

assert not ratings_cleaned.duplicated(
    ["user_id", "movie_id"]
).any()

assert movies_cleaned["title"].ne("").all()
assert movies_cleaned["overview"].ne("").all()

print("ALL DATA INTEGRITY CHECKS PASSED!")


# In[25]:


C = movies_cleaned["vote_average"].mean()

m = movies_cleaned["vote_count"].quantile(0.75)

R = movies_cleaned["vote_average"]
v = movies_cleaned["vote_count"]

movies_cleaned["weighted_rating"] = (
    (v / (v + m)) * R
    + (m / (v + m)) * C
).round(4)

print("Catalog average rating:", round(C, 4))
print("Reference vote count:", m)

display(
    movies_cleaned[
        ["title", "vote_average",
         "vote_count", "weighted_rating"]
    ]
    .sort_values("weighted_rating", ascending=False)
    .head(10)
)


# In[26]:


movies_cleaned["primary_genre"] = (
    movies_cleaned["genres"]
    .apply(lambda x: x[0] if x else "Unknown")
)

movies_cleaned["genre_count"] = (
    movies_cleaned["genres"].apply(len)
)

movies_cleaned["keyword_count"] = (
    movies_cleaned["keywords"].apply(len)
)

movies_cleaned["cast_count"] = (
    movies_cleaned["cast"].apply(len)
)

movies_cleaned["director_count"] = (
    movies_cleaned["directors"].apply(len)
)

movies_cleaned["franchise_member"] = (
    movies_cleaned["collection_id"].notna()
)

display(
    movies_cleaned[
        ["title", "primary_genre",
         "genre_count", "keyword_count",
         "cast_count", "franchise_member"]
    ].head(10)
)


# In[27]:


def runtime_category(runtime):

    if pd.isna(runtime):
        return "Unknown"

    if runtime < 90:
        return "Under 90 minutes"

    elif runtime < 120:
        return "90-119 minutes"

    elif runtime < 150:
        return "120-149 minutes"

    elif runtime < 180:
        return "150-179 minutes"

    else:
        return "180+ minutes"


movies_cleaned["runtime_category"] = (
    movies_cleaned["runtime"]
    .apply(runtime_category)
)

display(
    movies_cleaned["runtime_category"]
    .value_counts()
)


# In[28]:


availability_columns = [
    "has_overview",
    "has_genres",
    "has_keywords",
    "has_cast",
    "has_directors"
]

movies_cleaned["metadata_completeness"] = (
    movies_cleaned[availability_columns]
    .mean(axis=1)
    .mul(100)
)

display(
    movies_cleaned[
        "metadata_completeness"
    ].value_counts().sort_index()
)


# In[29]:


def combine_features(row):

    features = [
        row["overview"],
        " ".join(row["genres"]),
        " ".join(row["keywords"]),
        " ".join(row["cast"]),
        " ".join(row["directors"])
    ]

    return " ".join(features).strip()


movies_cleaned["combined_features"] = (
    movies_cleaned.apply(
        combine_features,
        axis=1
    )
)

display(
    movies_cleaned[
        ["title", "combined_features"]
    ].head(5)
)


# In[30]:


MOOD_MAPPING = {
    "Feel-good": [
        "friendship", "hope", "heartwarming",
        "family", "romance", "comedy"
    ],

    "Thought-provoking": [
        "philosophy", "identity", "consciousness",
        "time travel", "existential",
        "artificial intelligence"
    ],

    "Exciting": [
        "action", "adventure", "competition",
        "hero", "survival"
    ],

    "Emotional": [
        "relationships", "family",
        "love", "loss", "drama"
    ],

    "Suspenseful": [
        "mystery", "investigation",
        "detective", "suspense", "thriller"
    ],

    "Inspirational": [
        "achievement", "determination",
        "success", "hope", "perseverance"
    ],

    "Relaxing": [
        "nature", "friendship",
        "slice of life", "lighthearted"
    ]
}


# In[31]:


import re


def detect_moods(row):

    content = " ".join([
        row["overview"],
        " ".join(row["genres"]),
        " ".join(row["keywords"])
    ]).casefold()

    moods = []

    for mood, terms in MOOD_MAPPING.items():

        if any(
            re.search(
                r"\b" + re.escape(term.casefold()) + r"\b",
                content
            )
            for term in terms
        ):
            moods.append(mood)

    return moods


movies_cleaned["mood_signals"] = (
    movies_cleaned.apply(
        detect_moods,
        axis=1
    )
)

display(
    movies_cleaned[
        ["title", "genres", "mood_signals"]
    ].head(10)
)


# In[32]:


STORYLINE_MAPPING = {
    "Space exploration": [
        "space travel", "astronaut",
        "space exploration", "spaceship"
    ],

    "Time travel": [
        "time travel", "time machine",
        "time loop", "time dilation"
    ],

    "Mystery and investigation": [
        "detective", "investigation",
        "mystery", "puzzle"
    ],

    "Love and relationships": [
        "romance", "relationship",
        "love story", "marriage"
    ],

    "Adventure and discovery": [
        "adventure", "exploration",
        "journey", "quest"
    ],

    "Personal growth": [
        "coming of age", "self discovery",
        "friendship", "personal growth"
    ],

    "Technology and future": [
        "artificial intelligence", "robot",
        "technology", "future", "cyberpunk"
    ]
}


def detect_storylines(row):

    content = " ".join([
        row["overview"],
        " ".join(row["keywords"])
    ]).casefold()

    return [
        storyline
        for storyline, terms in STORYLINE_MAPPING.items()
        if any(
            re.search(
                r"\b" + re.escape(term.casefold()) + r"\b",
                content
            )
            for term in terms
        )
    ]


movies_cleaned["storyline_signals"] = (
    movies_cleaned.apply(
        detect_storylines,
        axis=1
    )
)

display(
    movies_cleaned[
        ["title", "storyline_signals"]
    ].head(10)
)


# In[33]:


IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w342"


def generate_poster_url(path):

    if pd.isna(path) or not str(path).strip():
        return None

    return IMAGE_BASE_URL + str(path)


movies_cleaned["poster_url"] = (
    movies_cleaned["poster_path"]
    .apply(generate_poster_url)
)

print(
    "Movies with poster URLs:",
    movies_cleaned["poster_url"].notna().sum()
)


# In[34]:


engineered_features = [
    "weighted_rating",
    "primary_genre",
    "genre_count",
    "keyword_count",
    "cast_count",
    "director_count",
    "franchise_member",
    "runtime_category",
    "metadata_completeness",
    "combined_features",
    "mood_signals",
    "storyline_signals",
    "poster_url"
]

assert all(
    feature in movies_cleaned.columns
    for feature in engineered_features
)

assert movies_cleaned["tmdb_id"].is_unique
assert movies_cleaned["movie_id"].is_unique

assert movies_cleaned[
    "weighted_rating"
].between(0, 10).all()

assert movies_cleaned[
    "metadata_completeness"
].between(0, 100).all()

print("FEATURE ENGINEERING COMPLETED")
print("Total movies:", len(movies_cleaned))
print("Total attributes:", len(movies_cleaned.columns))
print("New engineered features:", len(engineered_features))

display(
    movies_cleaned[
        ["title"] + engineered_features
    ].head(5)
)


# In[35]:


import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")


# In[36]:


genre_distribution = (
    movies_cleaned["genres"]
    .explode()
    .dropna()
    .value_counts()
)

plt.figure(figsize=(12, 7))

genre_distribution.plot(
    kind="barh",
    color="steelblue"
)

plt.title("Movie Distribution by Genre")
plt.xlabel("Number of Movies")
plt.ylabel("Genre")
plt.gca().invert_yaxis()
plt.tight_layout()
plt.close()

display(genre_distribution.to_frame("Movies"))


# In[37]:


plt.figure(figsize=(10, 5))

sns.histplot(
    data=movies_cleaned,
    x="vote_average",
    bins=25,
    kde=True
)

plt.title("Distribution of Movie Ratings")
plt.xlabel("TMDB Rating")
plt.ylabel("Movie Count")
plt.tight_layout()
plt.close()


# In[38]:


plt.figure(figsize=(10, 6))

sns.scatterplot(
    data=movies_cleaned,
    x="vote_average",
    y="weighted_rating",
    alpha=0.5
)

plt.plot(
    [0, 10],
    [0, 10],
    linestyle="--",
    color="gray"
)

plt.title("Original Rating vs Bayesian Weighted Rating")
plt.xlabel("Original Rating")
plt.ylabel("Weighted Rating")
plt.tight_layout()
plt.close()


# In[39]:


plt.figure(figsize=(10, 5))

sns.histplot(
    data=movies_cleaned,
    x="runtime",
    bins=30,
    kde=True
)

plt.title("Movie Runtime Distribution")
plt.xlabel("Runtime (Minutes)")
plt.ylabel("Number of Movies")
plt.tight_layout()
plt.close()


# In[40]:


decade_counts = (
    movies_cleaned["release_decade"]
    .value_counts()
    .sort_index()
)

plt.figure(figsize=(12, 5))

decade_counts.plot(
    kind="bar",
    color="steelblue"
)

plt.title("Movies by Release Decade")
plt.xlabel("Release Decade")
plt.ylabel("Number of Movies")
plt.xticks(rotation=45)
plt.tight_layout()
plt.close()


# In[41]:


language_counts = (
    movies_cleaned["original_language"]
    .value_counts()
    .head(15)
)

plt.figure(figsize=(10, 6))

language_counts.plot(
    kind="barh",
    color="steelblue"
)

plt.title("Top 15 Original Movie Languages")
plt.xlabel("Movie Count")
plt.gca().invert_yaxis()
plt.tight_layout()
plt.close()


# In[42]:


mood_distribution = (
    movies_cleaned["mood_signals"]
    .explode()
    .dropna()
    .value_counts()
)

plt.figure(figsize=(10, 6))

mood_distribution.plot(
    kind="barh",
    color="steelblue"
)

plt.title("Distribution of Derived Mood Signals")
plt.xlabel("Movie Count")
plt.gca().invert_yaxis()
plt.tight_layout()
plt.close()

print(
    "Movies without detected mood:",
    movies_cleaned["mood_signals"]
    .apply(lambda x: len(x) == 0)
    .sum()
)


# In[43]:


correlation_columns = [
    "runtime",
    "vote_average",
    "weighted_rating",
    "vote_count",
    "popularity",
    "budget",
    "revenue",
    "genre_count",
    "keyword_count"
]

correlations = (
    movies_cleaned[correlation_columns]
    .corr()
)

plt.figure(figsize=(12, 9))

sns.heatmap(
    correlations,
    annot=True,
    fmt=".2f",
    cmap="coolwarm",
    center=0
)

plt.title("Movie Attribute Correlation Matrix")
plt.tight_layout()
plt.close()


# In[44]:


eda_summary = {
    "Total movies": len(movies_cleaned),

    "Total attributes":
        len(movies_cleaned.columns),

    "Unique genres":
        movies_cleaned["genres"]
        .explode().nunique(),

    "Unique languages":
        movies_cleaned["original_language"]
        .nunique(),

    "Average runtime":
        round(movies_cleaned["runtime"].mean(), 2),

    "Average rating":
        round(movies_cleaned["vote_average"].mean(), 2),

    "Average weighted rating":
        round(
            movies_cleaned["weighted_rating"].mean(), 2
        ),

    "Movies with mood signals":
        movies_cleaned["mood_signals"]
        .apply(bool).sum(),

    "Movies with storyline signals":
        movies_cleaned["storyline_signals"]
        .apply(bool).sum(),

    "Movies with complete similarity features":
        movies_cleaned["metadata_completeness"]
        .eq(100).sum(),

    "Retained historical ratings":
        len(ratings_cleaned),

    "Retained historical tags":
        len(tags_cleaned)
}

display(
    pd.DataFrame(
        eda_summary.items(),
        columns=["Metric", "Value"]
    )
)

print("EDA COMPLETED SUCCESSFULLY!")


# In[45]:


train_parts = []
validation_parts = []
test_parts = []

for user_id, group in ratings_cleaned.groupby("user_id"):

    group = group.sort_values(
        ["timestamp", "movie_id"]
    )

    n = len(group)

    if n < 5:
        train_parts.append(group)
        continue

    n_test = max(1, int(n * 0.10))
    n_val = max(1, int(n * 0.10))

    train_end = n - n_test - n_val
    val_end = n - n_test

    train_parts.append(group.iloc[:train_end])

    validation_parts.append(
        group.iloc[train_end:val_end]
    )

    test_parts.append(group.iloc[val_end:])

train_ratings = pd.concat(
    train_parts, ignore_index=True
)

validation_ratings = pd.concat(
    validation_parts, ignore_index=True
)

test_ratings = pd.concat(
    test_parts, ignore_index=True
)

split_summary = pd.DataFrame({
    "Dataset": ["Training", "Validation", "Testing"],
    "Ratings": [
        len(train_ratings),
        len(validation_ratings),
        len(test_ratings)
    ]
})

split_summary["Percentage"] = (
    split_summary["Ratings"]
    / len(ratings_cleaned) * 100
).round(2)

display(split_summary)


# In[46]:


def interaction_set(df):

    return set(
        zip(df["user_id"], df["movie_id"])
    )


train_pairs = interaction_set(train_ratings)
val_pairs = interaction_set(validation_ratings)
test_pairs = interaction_set(test_ratings)

assert not train_pairs.intersection(val_pairs)
assert not train_pairs.intersection(test_pairs)
assert not val_pairs.intersection(test_pairs)

assert (
    len(train_ratings)
    + len(validation_ratings)
    + len(test_ratings)
    == len(ratings_cleaned)
)

train_latest = train_ratings.groupby(
    "user_id"
)["timestamp"].max()

val_earliest = validation_ratings.groupby(
    "user_id"
)["timestamp"].min()

val_latest = validation_ratings.groupby(
    "user_id"
)["timestamp"].max()

test_earliest = test_ratings.groupby(
    "user_id"
)["timestamp"].min()

assert (
    train_latest.reindex(val_earliest.index)
    <= val_earliest
).all()

assert (
    val_latest.reindex(test_earliest.index)
    <= test_earliest
).all()

print("No overlapping user-movie interactions.")
print("Chronological order verified.")
print("All historical ratings accounted for.")
print("EVALUATION SPLITS VERIFIED!")


# In[47]:


training_stats = (
    train_ratings
    .groupby("movie_id")
    .agg(
        train_rating_count=("rating", "count"),
        train_rating_mean=("rating", "mean")
    )
    .reset_index()
)

movies_cleaned = movies_cleaned.drop(
    columns=[
        "train_rating_count",
        "train_rating_mean"
    ],
    errors="ignore"
)

movies_cleaned = movies_cleaned.merge(
    training_stats,
    on="movie_id",
    how="left",
    validate="one_to_one"
)

movies_cleaned["train_rating_count"] = (
    movies_cleaned["train_rating_count"]
    .fillna(0)
    .astype(int)
)

display(
    movies_cleaned[
        [
            "title",
            "train_rating_count",
            "train_rating_mean"
        ]
    ]
    .sort_values(
        "train_rating_count",
        ascending=False
    )
    .head(10)
)


# In[48]:


validation_positive = validation_ratings[
    validation_ratings["rating"] >= 4.0
].copy()

test_positive = test_ratings[
    test_ratings["rating"] >= 4.0
].copy()

print(
    "Positive validation interactions:",
    len(validation_positive)
)

print(
    "Positive test interactions:",
    len(test_positive)
)

print(
    "Users with positive test interactions:",
    test_positive["user_id"].nunique()
)

display(test_positive.head())


# In[49]:


movies_export = movies_cleaned.copy()

structured_columns = [
    "genres",
    "keywords",
    "cast",
    "directors",
    "spoken_languages",
    "production_countries",
    "production_companies",
    "certifications",
    "certification_us",
    "certification_in",
    "mood_signals",
    "storyline_signals"
]

for column in structured_columns:

    if column in movies_export.columns:

        movies_export[column] = (
            movies_export[column]
            .apply(
                lambda x: json.dumps(
                    x,
                    ensure_ascii=False
                )
            )
        )

movies_export["release_date"] = (
    movies_export["release_date"]
    .dt.strftime("%Y-%m-%d")
)

print("Movie catalog prepared for CSV export.")


# In[50]:


PROCESSED.mkdir(parents=True, exist_ok=True)

output_datasets = {
    "movies_cleaned.csv": movies_export,
    "ratings_cleaned.csv": ratings_cleaned,
    "tags_cleaned.csv": tags_cleaned,
    "ratings_train.csv": train_ratings,
    "ratings_validation.csv": validation_ratings,
    "ratings_test.csv": test_ratings,
    "validation_positive.csv": validation_positive,
    "test_positive.csv": test_positive
}

for filename, dataset in output_datasets.items():

    output_path = PROCESSED / filename

    dataset.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig"
    )

    print(
        f"SAVED: {filename} | "
        f"Rows: {len(dataset):,} | "
        f"Columns: {len(dataset.columns)}"
    )

print("\nALL PROCESSED DATASETS EXPORTED!")


# In[51]:


from datetime import datetime, timezone

preprocessing_report = {
    "project": "Never Watch Movie",

    "generated_at": datetime.now(
        timezone.utc
    ).isoformat(),

    "raw_datasets": {
        "movielens_movies": len(ml_movies),
        "movielens_ratings": len(ml_ratings),
        "movielens_tags": len(ml_tags),
        "tmdb_movies": len(tmdb_movies),
        "tmdb_attributes": len(tmdb_movies.columns)
    },

    "processed_datasets": {
        "movies": len(movies_cleaned),
        "attributes": len(movies_cleaned.columns),
        "ratings": len(ratings_cleaned),
        "tags": len(tags_cleaned)
    },

    "feature_engineering": {
        "catalog_average_rating": float(C),
        "reference_vote_count": float(m),

        "unique_genres": int(
            movies_cleaned["genres"]
            .explode().nunique()
        ),

        "unique_languages": int(
            movies_cleaned[
                "original_language"
            ].nunique()
        ),

        "complete_similarity_features": int(
            movies_cleaned[
                "metadata_completeness"
            ].eq(100).sum()
        ),

        "movies_with_mood_signals": int(
            movies_cleaned[
                "mood_signals"
            ].apply(bool).sum()
        ),

        "movies_with_storyline_signals": int(
            movies_cleaned[
                "storyline_signals"
            ].apply(bool).sum()
        )
    },

    "evaluation": {
        "split_method": "per-user chronological",
        "training_ratings": len(train_ratings),
        "validation_ratings": len(validation_ratings),
        "testing_ratings": len(test_ratings),
        "positive_rating_threshold": 4.0,
        "catalog_selection_used_all_ratings": True
    },

    "quality_checks": {
        "duplicate_movie_ids": int(
            movies_cleaned["movie_id"]
            .duplicated().sum()
        ),

        "duplicate_tmdb_ids": int(
            movies_cleaned["tmdb_id"]
            .duplicated().sum()
        ),

        "missing_overviews": int(
            movies_cleaned["overview"]
            .eq("").sum()
        )
    }
}

report_path = (
    PROCESSED / "preprocessing_report.json"
)

with open(report_path, "w", encoding="utf-8") as file:

    json.dump(
        preprocessing_report,
        file,
        indent=4
    )

print("Preprocessing report saved!")


# In[52]:


reloaded_movies = pd.read_csv(
    PROCESSED / "movies_cleaned.csv"
)

reloaded_ratings = pd.read_csv(
    PROCESSED / "ratings_cleaned.csv"
)

reloaded_tags = pd.read_csv(
    PROCESSED / "tags_cleaned.csv"
)

assert len(reloaded_movies) == len(movies_cleaned)
assert len(reloaded_ratings) == len(ratings_cleaned)
assert len(reloaded_tags) == len(tags_cleaned)

assert reloaded_movies["movie_id"].is_unique
assert reloaded_movies["tmdb_id"].is_unique

assert reloaded_ratings["movie_id"].isin(
    reloaded_movies["movie_id"]
).all()

assert reloaded_tags["movie_id"].isin(
    reloaded_movies["movie_id"]
).all()

for column in structured_columns:

    if column in reloaded_movies.columns:

        reloaded_movies[column].apply(json.loads)

print("CSV export verified.")
print("JSON features verified.")
print("Movie identifiers verified.")
print("Rating and tag relationships verified.")

print("\nALL FINAL DATASET CHECKS PASSED!")


# In[53]:


print("=" * 65)
print("NEVER WATCH MOVIE")
print("DATA PREPROCESSING SUMMARY")
print("=" * 65)

print(f"Cleaned movies: {len(movies_cleaned):,}")
print(f"Movie attributes: {len(movies_cleaned.columns)}")
print(f"Historical ratings: {len(ratings_cleaned):,}")
print(f"Historical tags: {len(tags_cleaned):,}")

print(f"Training ratings: {len(train_ratings):,}")
print(f"Validation ratings: {len(validation_ratings):,}")
print(f"Testing ratings: {len(test_ratings):,}")

print("\nGenerated files:")

for path in sorted(PROCESSED.iterdir()):

    if path.is_file() and path.name != ".gitkeep":

        size = path.stat().st_size / (1024 ** 2)

        print(f"{path.name:35} {size:.3f} MB")

print("\nPREPROCESSING COMPLETED!")
print("=" * 65)

