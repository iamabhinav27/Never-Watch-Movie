# Never Watch Movie — Data Preprocessing and Feature Engineering

## Overview

The preprocessing pipeline integrates MovieLens historical user interactions with TMDB movie metadata to create a structured dataset for content-based recommendation, semantic similarity, graph exploration and future collaborative filtering.

## Preprocessing Results

| Metric | Result |
|---|---:|
| Raw TMDB movies | 4,976 |
| Cleaned movies | 4,976 |
| Raw TMDB attributes | 27 |
| Final processed attributes | 56 |
| Retained historical ratings | 94,635 |
| Retained user tags | 3,266 |
| Unique genres | 19 |
| Unique languages | 31 |
| Average runtime | 108.59 minutes |
| Average TMDB rating | 6.68 |
| Average Bayesian weighted rating | 6.75 |
| Movies with complete similarity features | 4,928 |
| Movies with derived mood signals | 4,837 |
| Movies with derived storyline signals | 2,141 |

## Preprocessing Methodology

1. Dataset inspection and quality analysis.
2. MovieLens and TMDB integration using unique movie identifiers.
3. Duplicate movie mapping resolution using canonical IDs.
4. Historical rating and tag filtering.
5. Missing-value treatment.
6. Text and structured metadata normalization.
7. Numerical attribute and release date validation.
8. Regional age certification normalization.
9. Feature engineering.
10. Exploratory data analysis.
11. Chronological evaluation dataset splitting.
12. Processed dataset export and integrity validation.

## Engineered Features

- Bayesian weighted rating
- Primary genre
- Genre, keyword, cast and director counts
- Runtime categories
- Metadata completeness score
- Combined content features
- Heuristic mood signals
- Heuristic storyline signals
- Franchise membership
- Poster URLs
- Release year and decade
- Training-only rating statistics

## Evaluation Dataset

A per-user chronological splitting strategy was used to prepare training, validation and testing datasets.

| Dataset | Interactions |
|---|---:|
| Training | 76,229 |
| Validation | 9,203 |
| Testing | 9,203 |
| Total | 94,635 |

Ratings of 4.0 or higher are initially considered positive interactions for recommendation evaluation.

## Generated Files

- movies_cleaned.csv
- ratings_cleaned.csv
- tags_cleaned.csv
- ratings_train.csv
- ratings_validation.csv
- ratings_test.csv
- validation_positive.csv
- test_positive.csv
- preprocessing_report.json

## Known Limitations

- Mood and storyline signals are heuristic classifications and require further evaluation.
- Storyline classification currently covers approximately 43% of the catalog.
- Some movies contain incomplete keywords or cast information.
- Regional age certifications require appropriate filtering before recommendations are displayed.
- Catalog selection used full historical rating counts, limiting the chronological evaluation's ability to represent a fully leakage-free historical simulation.
- Current TMDB metadata is not a historical snapshot.
- Historical ratings are an imperfect proxy for semantic similarity and questionnaire relevance.

## Reproducibility

The preprocessing workflow is maintained in the Jupyter notebooks and a standalone Python preprocessing script.

Raw and processed datasets are excluded from the public repository, subject to applicable data usage and licensing requirements.