"""Build a private V2 staging catalog; never overwrite V1 or relax eligibility."""
import json
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def read_ids(path, column='tmdb_id'):
    frame = pd.read_csv(path, low_memory=False)
    ids = pd.to_numeric(frame[column], errors='raise')
    if ids.isna().any() or (ids <= 0).any() or (ids % 1 != 0).any():
        raise ValueError(f'Invalid {column} in {path.name}')
    frame[column] = ids.astype('int64')
    if not frame[column].is_unique:
        raise ValueError(f'Duplicate {column} in {path.name}; inspect before merging')
    return frame


def decode_cert(value):
    try:
        obj = json.loads(value) if isinstance(value, str) else value
        if isinstance(obj, dict) and all(isinstance(k, str) and isinstance(v, list)
            and all(isinstance(c, str) for c in v) for k, v in obj.items()):
            return obj
    except (ValueError, TypeError):
        pass
    return {}


def build(root, eligibility):
    base = read_ids(root / 'data/processed/movies_cleaned.csv')
    raw = read_ids(root / 'data/raw/tmdb/tmdb_movies.csv')
    extra = read_ids(root / 'data/raw/tmdb_expansion/tmdb_movies.csv')
    if set(raw.columns) != set(extra.columns):
        raise ValueError('Original and expansion raw schemas differ; inspect before merging')
    if not set(base.tmdb_id).issubset(set(raw.tmdb_id)):
        raise ValueError('V1 IDs missing from original raw dataset')
    if base.movie_id.isna().any() or not base.movie_id.is_unique:
        raise ValueError('Invalid V1 MovieLens mapping')
    ratings = pd.read_csv(root / 'data/processed/ratings_train.csv', usecols=['movie_id'])
    if not set(ratings.movie_id).issubset(set(base.movie_id)):
        raise ValueError('Training ratings contain unknown V1 MovieLens IDs')
    # Use consistent raw metadata schema, but preserve V1 canonical ID mapping.
    original = raw.loc[raw.tmdb_id.isin(base.tmdb_id)].copy()
    overlap = extra.tmdb_id.isin(raw.tmdb_id)
    additions = extra.loc[~overlap].copy()
    original['data_source'] = 'v1_tmdb'
    additions['data_source'] = 'tmdb_expansion'
    catalog = pd.concat([original, additions], ignore_index=True)
    catalog['catalog_id'] = catalog.tmdb_id
    mapping = base.set_index('tmdb_id').movie_id
    catalog['movie_id'] = catalog.tmdb_id.map(mapping).astype('Int64')
    catalog['has_movielens_ratings'] = catalog.movie_id.isin(set(ratings.movie_id))
    # No eligibility changes; unknown or malformed certification is not accepted.
    catalog['certifications'] = catalog.certifications.map(decode_cert)
    catalog['eligible_IN'] = catalog.apply(lambda row: bool(eligibility(row, 'IN')), axis=1)
    assert catalog.catalog_id.is_unique
    assert len(catalog) == len(base) + len(additions)
    assert catalog.movie_id.notna().sum() == len(base)
    assert catalog.has_movielens_ratings.sum() == ratings.movie_id.nunique()
    report = {
        'v1_movies': len(base), 'staged_expansion_rows': len(extra),
        'overlap_with_original_raw': int(overlap.sum()), 'new_unique_movies': len(additions),
        'total_internal_movies': len(catalog),
        'movies_with_training_ratings': int(catalog.has_movielens_ratings.sum()),
        'movies_without_training_ratings': int((~catalog.has_movielens_ratings).sum()),
        'eligible_IN_v1_raw': int(catalog.loc[catalog.data_source.eq('v1_tmdb'), 'eligible_IN'].sum()),
        'eligible_IN_expansion': int(catalog.loc[catalog.data_source.eq('tmdb_expansion'), 'eligible_IN'].sum()),
        'eligible_IN_total': int(catalog.eligible_IN.sum()),
        'searchable_target': 10000,
        'note': 'Private raw-schema staging only; existing policy unchanged. Eligibility based on recorded metadata, not independently verified certification. No new MovieLens links inferred; V1 models unchanged.'
    }
    report['remaining_to_target'] = max(0, 10000 - report['eligible_IN_total'])
    out = root / 'data/processed/v2'
    out.mkdir(parents=True, exist_ok=True)
    catalog['certifications'] = catalog.certifications.map(lambda x: json.dumps(x, ensure_ascii=False))
    tmp = out / 'catalog_staging.csv.tmp'
    catalog.to_csv(tmp, index=False, encoding='utf-8-sig')
    tmp.replace(out / 'catalog_staging.csv')
    tmp = out / 'catalog_report.json.tmp'
    tmp.write_text(json.dumps(report, indent=2), encoding='utf-8')
    tmp.replace(out / 'catalog_report.json')
    return report


if __name__ == '__main__':
    from recommendation_engine.eligibility import is_movie_eligible
    print(json.dumps(build(ROOT, is_movie_eligible), indent=2))
