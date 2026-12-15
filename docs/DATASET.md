# Never Watch Movie — Dataset Documentation

## Overview

Never Watch Movie uses a combination of MovieLens historical user interaction data and TMDB movie metadata to support content-based recommendations, semantic similarity, interactive graph exploration and future collaborative filtering.

## Dataset 1 — MovieLens Latest Small

Source: https://grouplens.org/datasets/movielens/

- Total movies: 9,742
- Historical ratings: 100,836
- Unique users: 610
- User tags: 3,683

Files:

- movies.csv
- ratings.csv
- links.csv
- tags.csv

## Dataset 2 — TMDB Movie Metadata

Source: https://www.themoviedb.org/

Collection method: Automated Python API collection pipeline.

- Target movies: 5,000
- Collected movies: 4,976
- Collection rate: 99.52%
- Movie attributes: 27
- Matched MovieLens IDs: 4,976
- ID matching rate: 100%
- Missing required columns: 0

## Data Collection Features

- Automated metadata retrieval
- Automatic request retries
- SSL and network error handling
- Rate-limit handling
- Resumable downloads
- Periodic CSV checkpoints
- Failed request tracking
- Duplicate prevention
- Raw JSON preservation

## Dataset Applications

The collected datasets will support:

- Questionnaire-based movie recommendations
- Content-based filtering
- TF-IDF vectorization
- Semantic embeddings
- Weighted movie similarity
- Interactive movie graphs
- Recommendation evaluation
- Future collaborative filtering

## Data Usage and Attribution

MovieLens data is provided by GroupLens Research at the University of Minnesota. Usage is subject to the license included with the dataset.

This product uses the TMDB API but is not endorsed or certified by TMDB.

TMDB metadata and images remain subject to applicable TMDB terms. Required attribution must be included in the deployed application.

Raw datasets and confidential API credentials are excluded from the public GitHub repository.

## Known Limitations

- MovieLens Latest Small contains historical interactions and does not represent the latest movie releases.
- Some movie attributes may contain missing values.
- The catalog prioritizes frequently rated MovieLens movies.
- Regional age certifications require further validation.
- Individual metadata completeness and duplicate ID checks must be reviewed before preprocessing.

## Collection Status

Data collection completed. Final quality inspection and preprocessing are pending.