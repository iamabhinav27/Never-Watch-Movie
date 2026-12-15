
import os
import json
import time
import argparse
from pathlib import Path
from datetime import datetime

import pandas as pd
import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

MOVIELENS = ROOT / "data/raw/movielens"
TMDB = ROOT / "data/raw/tmdb"
JSON_DIR = TMDB / "movies"

CSV_PATH = TMDB / "tmdb_movies.csv"
FAILED_PATH = TMDB / "failed_movies.csv"

JSON_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(ROOT / ".env")

TOKEN = os.getenv("TMDB_READ_ACCESS_TOKEN")

if not TOKEN or TOKEN.startswith("YOUR_"):
    raise ValueError(
        "Valid TMDB_READ_ACCESS_TOKEN missing from .env"
    )

BASE_URL = "https://api.themoviedb.org/3"

REQUEST_DELAY = 0.5
CHECKPOINT_INTERVAL = 100


# ==================================================
# 2. API SESSION AND AUTOMATIC RETRIES
# ==================================================

retry_strategy = Retry(
    total=5,
    connect=5,
    read=5,
    status=5,
    other=5,
    backoff_factor=2,
    status_forcelist=[
        429,
        500,
        502,
        503,
        504
    ],
    allowed_methods=["GET"],
    respect_retry_after_header=True,
    raise_on_status=False
)

adapter = HTTPAdapter(
    max_retries=retry_strategy
)

session = requests.Session()

session.mount("https://", adapter)

session.headers.update({
    "Authorization": f"Bearer {TOKEN}",
    "accept": "application/json"
})


# ==================================================
# 3. SELECT MOVIES FROM MOVIELENS
# ==================================================

def select_movies(limit):

    links_path = MOVIELENS / "links.csv"
    ratings_path = MOVIELENS / "ratings.csv"

    if not links_path.exists():
        raise FileNotFoundError(links_path)

    if not ratings_path.exists():
        raise FileNotFoundError(ratings_path)

    links = pd.read_csv(links_path)
    ratings = pd.read_csv(ratings_path)

    counts = ratings.groupby("movieId").size()

    links["rating_count"] = (
        links["movieId"]
        .map(counts)
        .fillna(0)
    )

    links = links.dropna(subset=["tmdbId"])

    links["tmdbId"] = links["tmdbId"].astype(int)

    links = links.sort_values(
        ["rating_count", "movieId"],
        ascending=[False, True]
    )

    links = links.drop_duplicates(
        subset=["tmdbId"]
    )

    return links["tmdbId"].head(limit).tolist()


# ==================================================
# 4. LOAD PREVIOUSLY DOWNLOADED MOVIE
# ==================================================

def load_cached_movie(movie_id):

    path = JSON_DIR / f"{movie_id}.json"

    if not path.exists():
        return None

    try:

        movie = json.loads(
            path.read_text(encoding="utf-8")
        )

        if movie.get("id") == movie_id:
            return movie

        print(f"Invalid cached movie: {movie_id}")

    except (ValueError, OSError, AttributeError):

        print(
            f"Corrupted JSON detected: {movie_id}"
        )

    return None


# ==================================================
# 5. FETCH MOVIE FROM TMDB
# ==================================================

def fetch_movie(movie_id):

    url = f"{BASE_URL}/movie/{movie_id}"

    params = {
        "language": "en-US",
        "append_to_response":
            "credits,keywords,release_dates"
    }

    try:

        response = session.get(
            url,
            params=params,
            timeout=(15, 60)
        )

    except requests.exceptions.SSLError:

        print(f"SSL connection error: {movie_id}")

        return None, "SSL_ERROR"

    except requests.exceptions.Timeout:

        print(f"Request timed out: {movie_id}")

        return None, "TIMEOUT"

    except requests.exceptions.ConnectionError:

        print(f"Network connection failed: {movie_id}")

        return None, "CONNECTION_ERROR"

    except requests.exceptions.RequestException:

        print(f"Request failed: {movie_id}")

        return None, "REQUEST_ERROR"

    status = response.status_code

    if status in (401, 403):

        raise RuntimeError(
            f"Authentication or permission error: HTTP {status}"
        )

    if status == 429:

        raise RuntimeError(
            "TMDB rate limit remains active after retries. "
            "Resume after the permitted waiting period."
        )

    if status == 404:

        return None, "MOVIE_NOT_FOUND"

    if status != 200:

        return None, f"HTTP_{status}"

    try:

        movie = response.json()

    except ValueError:

        return None, "INVALID_JSON"

    if not isinstance(movie, dict):
        return None, "INVALID_RESPONSE"

    if movie.get("id") != movie_id:
        return None, "INVALID_MOVIE_ID"

    return movie, None


# ==================================================
# 6. SAVE RAW JSON SAFELY
# ==================================================

def save_movie(movie_id, movie):

    output = JSON_DIR / f"{movie_id}.json"

    temporary = output.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            movie,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    temporary.replace(output)


# ==================================================
# 7. EXTRACT REQUIRED MOVIE ATTRIBUTES
# ==================================================

def extract_movie_data(movie):

    credits = movie.get("credits") or {}

    cast = [
        person["name"]
        for person in credits.get("cast", [])[:5]
        if person.get("name")
    ]

    directors = [
        person["name"]
        for person in credits.get("crew", [])
        if person.get("job") == "Director"
        and person.get("name")
    ]

    genres = [
        genre["name"]
        for genre in movie.get("genres", [])
        if genre.get("name")
    ]

    keywords = [
        keyword["name"]
        for keyword in (
            movie.get("keywords") or {}
        ).get("keywords", [])
        if keyword.get("name")
    ]

    spoken_languages = [
        language.get("english_name")
        for language in movie.get(
            "spoken_languages", []
        )
        if language.get("english_name")
    ]

    production_countries = [
        country.get("name")
        for country in movie.get(
            "production_countries", []
        )
        if country.get("name")
    ]

    production_companies = [
        company.get("name")
        for company in movie.get(
            "production_companies", []
        )
        if company.get("name")
    ]

    certifications = {}

    release_information = (
        movie.get("release_dates") or {}
    ).get("results", [])

    for region in release_information:

        country = region.get("iso_3166_1")

        values = [
            item.get("certification")
            for item in region.get("release_dates", [])
            if item.get("certification")
        ]

        if country and values:

            certifications[country] = sorted(
                set(values)
            )

    return {
        "tmdb_id": movie.get("id"),
        "imdb_id": movie.get("imdb_id"),
        "title": movie.get("title"),
        "original_title": movie.get("original_title"),

        "overview": movie.get("overview"),

        "genres": json.dumps(
            genres, ensure_ascii=False
        ),

        "keywords": json.dumps(
            keywords, ensure_ascii=False
        ),

        "cast": json.dumps(
            cast, ensure_ascii=False
        ),

        "directors": json.dumps(
            directors, ensure_ascii=False
        ),

        "runtime": movie.get("runtime"),
        "release_date": movie.get("release_date"),

        "original_language":
            movie.get("original_language"),

        "spoken_languages": json.dumps(
            spoken_languages, ensure_ascii=False
        ),

        "production_countries": json.dumps(
            production_countries, ensure_ascii=False
        ),

        "vote_average": movie.get("vote_average"),
        "vote_count": movie.get("vote_count"),
        "popularity": movie.get("popularity"),

        "poster_path": movie.get("poster_path"),
        "backdrop_path": movie.get("backdrop_path"),

        "adult": movie.get("adult"),

        "collection_id": (
            movie.get("belongs_to_collection") or {}
        ).get("id"),

        "certifications": json.dumps(
            certifications, ensure_ascii=False
        ),

        "production_companies": json.dumps(
            production_companies, ensure_ascii=False
        ),

        "budget": movie.get("budget"),
        "revenue": movie.get("revenue"),
        "tagline": movie.get("tagline"),
        "status": movie.get("status")
    }


# ==================================================
# 8. EXPORT CSV DATASET
# ==================================================

def export_dataset():

    records = []

    for path in sorted(JSON_DIR.glob("*.json")):

        try:

            movie = json.loads(
                path.read_text(encoding="utf-8")
            )

            if not isinstance(movie, dict):
                continue

            if movie.get("adult", False):
                continue

            if not movie.get("id"):
                continue

            records.append(
                extract_movie_data(movie)
            )

        except (ValueError, OSError, TypeError):

            print(f"Invalid JSON skipped: {path.name}")

    if not records:

        print("No valid movie records available.")

        return 0, 0

    df = pd.DataFrame(records)

    df = df.drop_duplicates(
        subset=["tmdb_id"]
    )

    df = df.sort_values("tmdb_id")

    temporary = CSV_PATH.with_suffix(".tmp")

    df.to_csv(
        temporary,
        index=False,
        encoding="utf-8-sig"
    )

    temporary.replace(CSV_PATH)

    print(
        f"CSV checkpoint saved: {len(df):,} movies"
    )

    return len(df), len(df.columns)


# ==================================================
# 9. SAVE FAILED MOVIES
# ==================================================

def save_failed_movies(failed_movies):

    df = pd.DataFrame(
        failed_movies,
        columns=["tmdb_id", "reason"]
    )

    df.to_csv(
        FAILED_PATH,
        index=False,
        encoding="utf-8-sig"
    )


# ==================================================
# 10. MAIN DOWNLOAD FUNCTION
# ==================================================

def download_movies(movie_ids):

    total = len(movie_ids)

    downloaded = 0
    cached = 0
    excluded = 0
    failed_movies = []
    consecutive_failures = 0

    start_time = time.time()

    print("\n" + "=" * 65)
    print("NEVER WATCH MOVIE")
    print("TMDB DATASET COLLECTION PIPELINE")
    print("=" * 65)

    print(f"Target movies: {total:,}")
    print(f"Request delay: {REQUEST_DELAY}s")
    print(f"Started: {datetime.now()}")
    print("=" * 65 + "\n")

    try:

        for index, movie_id in enumerate(movie_ids, 1):

            progress = index / total * 100

            # Reuse existing JSON files
            movie = load_cached_movie(movie_id)

            if movie is not None:

                cached += 1

                print(
                    f"[{index}/{total}] "
                    f"({progress:.1f}%) "
                    f"CACHED: {movie.get('title')}"
                )

            else:

                movie, error = fetch_movie(movie_id)

                time.sleep(REQUEST_DELAY)

                if movie is None:

                    failed_movies.append({
                        "tmdb_id": movie_id,
                        "reason": error
                    })

                    print(
                        f"[{index}/{total}] "
                        f"FAILED: {movie_id} - {error}"
                    )

                    if error in (
                        "SSL_ERROR",
                        "TIMEOUT",
                        "CONNECTION_ERROR",
                        "REQUEST_ERROR"
                    ):

                        consecutive_failures += 1

                        if consecutive_failures >= 3:

                            print(
                                "Multiple network failures. "
                                "Stopping safely."
                            )

                            break

                    else:

                        consecutive_failures = 0

                    continue

                consecutive_failures = 0

                if movie.get("adult", False):

                    excluded += 1
                    continue

                save_movie(movie_id, movie)

                downloaded += 1

                print(
                    f"[{index}/{total}] "
                    f"({progress:.1f}%) "
                    f"DOWNLOADED: {movie.get('title')}"
                )

            # Periodic CSV checkpoint
            if index % CHECKPOINT_INTERVAL == 0:

                print("\nSaving checkpoint...")

                export_dataset()

                save_failed_movies(failed_movies)

                print()

    except KeyboardInterrupt:

        print("\nDownload interrupted by user.")
        print("Saving existing progress...")

    except RuntimeError as error:

        print(f"\nDownload stopped: {error}")

    finally:

        total_movies, total_attributes = export_dataset()

        save_failed_movies(failed_movies)

        elapsed = time.time() - start_time

        print("\n" + "=" * 65)
        print("DATASET COLLECTION SUMMARY")
        print("=" * 65)

        print(f"Target movies       : {total:,}")
        print(f"New downloads       : {downloaded:,}")
        print(f"Cached movies       : {cached:,}")
        print(f"Excluded movies     : {excluded:,}")
        print(f"Failed this run     : {len(failed_movies):,}")
        print(f"Total saved movies  : {total_movies:,}")
        print(f"Total attributes    : {total_attributes}")
        print(f"Elapsed time        : {elapsed / 60:.2f} minutes")

        print(f"\nDataset saved to: {CSV_PATH}")
        print(f"Failed IDs saved to: {FAILED_PATH}")

        print("=" * 65)


# ==================================================
# 11. PROGRAM ENTRY POINT
# ==================================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Never Watch Movie TMDB Downloader"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Number of MovieLens movies to process"
    )

    args = parser.parse_args()

    if args.limit < 1:

        parser.error("--limit must be greater than zero")

    movie_ids = select_movies(args.limit)

    if not movie_ids:

        raise RuntimeError("No valid movie IDs found.")

    try:

        download_movies(movie_ids)

    finally:

        session.close()
