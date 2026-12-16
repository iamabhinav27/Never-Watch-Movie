"""V2 private preprocessing. Run from project scripts folder. No network or V1 writes."""
import json
import re
import sys
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LISTS = ['genres','keywords','cast','directors','spoken_languages','production_countries','production_companies']
INTERACTIONS = ['ratings_cleaned.csv','tags_cleaned.csv','ratings_train.csv','ratings_validation.csv','ratings_test.csv','validation_positive.csv','test_positive.csv']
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

def combine_features(row):

    features = [
        row["overview"],
        " ".join(row["genres"]),
        " ".join(row["keywords"]),
        " ".join(row["cast"]),
        " ".join(row["directors"])
    ]

    return " ".join(features).strip()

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

IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w342"

def generate_poster_url(path):

    if pd.isna(path) or not str(path).strip():
        return None

    return IMAGE_BASE_URL + str(path)

def ids(series, name, nullable=False):
    v = pd.to_numeric(series, errors='raise')
    if (not nullable and v.isna().any()) or (v.dropna() <= 0).any() or (v.dropna() % 1 != 0).any():
        raise ValueError(f'Invalid IDs: {name}')
    return v.astype('Int64' if nullable else 'int64')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build(root, eligibility):
    p = root / 'data/processed'
    out = p / 'v2'
    stage = pd.read_csv(out / 'catalog_staging.csv', low_memory=False)
    base = pd.read_csv(p / 'movies_cleaned.csv', low_memory=False)
    d = stage.copy()
    d['catalog_id'] = ids(d.catalog_id, 'catalog_id')
    d['tmdb_id'] = ids(d.tmdb_id, 'tmdb_id')
    d['movielens_movie_id'] = ids(d.movie_id, 'legacy movie_id', True)
    require(d.catalog_id.equals(d.tmdb_id) and d.catalog_id.is_unique, 'Invalid catalog identity')
    mapped = d.dropna(subset=['movielens_movie_id'])
    require(mapped.movielens_movie_id.is_unique, 'Duplicate legacy IDs')
    expected = dict(zip(ids(base.movie_id,'V1 movie_id'), ids(base.tmdb_id,'V1 tmdb_id')))
    mapping = dict(zip(mapped.movielens_movie_id.astype(int), mapped.catalog_id))
    require(mapping == expected, 'V1 mapping changed')
    # V2 engine-facing movie_id is the catalog ID; historical ID is retained separately.
    d['movie_id'] = d.catalog_id
    for col in ['movielens_title','movielens_genres','movielens_imdb_id']:
        if col in base:
            d[col] = d.catalog_id.map(base.set_index('tmdb_id')[col])
    for col in ['title','original_title','overview','tagline']:
        d[col] = d[col].fillna('').astype(str).str.replace(r'\s+', ' ', regex=True).str.strip()
    require(d.title.ne('').all(), 'Missing titles')
    for col in LISTS:
        d[col] = d[col].map(normalize_list)
    for col in ['genres','keywords','cast','directors']:
        d['has_'+col] = d[col].map(bool)
    d['has_overview'] = d.overview.ne('')
    for col in ['runtime','vote_average','vote_count','popularity','budget','revenue']:
        d[col] = pd.to_numeric(d[col],errors='coerce').replace([np.inf,-np.inf],np.nan)
    for col in ['runtime','budget','revenue']:
        d.loc[d[col]<=0,col] = np.nan
    for col in ['vote_count','popularity']:
        d.loc[d[col]<0,col] = np.nan
    d.loc[~d.vote_average.between(0,10),'vote_average'] = np.nan
    d['release_date'] = pd.to_datetime(d.release_date,errors='coerce')
    d['release_year'] = d.release_date.dt.year.astype('Int64')
    d['release_decade'] = d.release_year//10*10
    # Check original evidence before any normalization; do not turn invalid records into approvals.
    allowed = d.apply(lambda row: bool(eligibility(row,'IN')),axis=1)
    d['certifications'] = d.certifications.map(normalize_certifications)
    d['certification_us'] = d.certifications.map(lambda c:c.get('US',[]))
    d['certification_in'] = d.certifications.map(lambda c:c.get('IN',[]))
    d['has_certification'] = d.certifications.map(bool)
    after = d.apply(lambda row: bool(eligibility(row,'IN')),axis=1)
    require(not (after & ~allowed).any(), 'Normalization would broaden eligibility; inspect evidence')
    d['eligible_IN'] = allowed & after
    C = float(d.vote_average.mean()) if d.vote_average.notna().any() else 0.0
    m = max(1.0,float(d.vote_count.fillna(0).quantile(.75)))
    v = d.vote_count.fillna(0).where(d.vote_average.notna(),0)
    d['weighted_rating'] = ((v*d.vote_average.fillna(C)+m*C)/(v+m)).round(4)
    d['primary_genre'] = d.genres.map(lambda x:x[0] if x else 'Unknown')
    for singular, plural in [('genre','genres'),('keyword','keywords'),('cast','cast'),('director','directors')]:
        d[singular+'_count'] = d[plural].map(len)
    d['franchise_member'] = d.collection_id.notna()
    d['runtime_category'] = d.runtime.map(runtime_category)
    d['metadata_completeness'] = d[['has_overview','has_genres','has_keywords','has_cast','has_directors']].mean(axis=1)*100
    d['combined_features'] = d.apply(combine_features,axis=1)
    d['mood_signals'] = d.apply(detect_moods,axis=1)
    d['storyline_signals'] = d.apply(detect_storylines,axis=1)
    d['poster_url'] = d.poster_path.map(generate_poster_url)
    frames = {}
    for filename in INTERACTIONS:
        f = pd.read_csv(p / filename)
        legacy = ids(f.movie_id,filename)
        require(legacy.isin(mapping).all(),f'Orphan ID in {filename}')
        f['movielens_movie_id'] = legacy
        f['movie_id'] = legacy.map(mapping).astype('int64')
        f['catalog_id'] = f.movie_id
        frames[filename] = f
    train = frames['ratings_train.csv']
    stats = train.groupby('movie_id').rating.agg(['size','mean'])
    d['train_rating_count'] = d.movie_id.map(stats['size']).fillna(0).astype(int)
    d['train_rating_mean'] = d.movie_id.map(stats['mean'])
    d['has_movielens_ratings'] = d.train_rating_count.gt(0)
    require(d.train_rating_count.sum()==len(train),'Training count mismatch')
    splits = [frames[n] for n in ['ratings_train.csv','ratings_validation.csv','ratings_test.csv']]
    combined = pd.concat(splits,ignore_index=True)
    keys=['user_id','movie_id']
    require(not combined.duplicated(keys).any(),'Rating splits overlap')
    original=frames['ratings_cleaned.csv']
    cols=['user_id','movie_id','rating','timestamp']
    require(combined[cols].sort_values(keys).reset_index(drop=True).equals(original[cols].sort_values(keys).reset_index(drop=True)), 'Split reconstruction mismatch')
    for split, pos in [('ratings_validation.csv','validation_positive.csv'),('ratings_test.csv','test_positive.csv')]:
        expected_pos=frames[split].loc[frames[split].rating.ge(4),cols].sort_values(keys).reset_index(drop=True)
        require(expected_pos.equals(frames[pos][cols].sort_values(keys).reset_index(drop=True)),f'Positive split mismatch: {pos}')
    d = d.sort_values('catalog_id').reset_index(drop=True)
    for col in LISTS+['certifications','certification_us','certification_in','mood_signals','storyline_signals']:
        d[col] = d[col].map(lambda v:json.dumps(v,ensure_ascii=False))
    report={'catalog':len(d),'unique_catalog_ids':int(d.catalog_id.nunique()),'legacy_mappings':len(mapping),'eligible_IN':int(d.eligible_IN.sum()),'movies_with_training_ratings':int(d.has_movielens_ratings.sum()),'movies_without_training_ratings':int((~d.has_movielens_ratings).sum()),'ratings':len(original),'split_counts':[len(x) for x in splits],'missing_overviews':int((~d.has_overview).sum()),'columns':len(d.columns),'staging_sha256':hashlib.sha256((out/'catalog_staging.csv').read_bytes()).hexdigest(),'status':'V2 PREPROCESSING PASSED','note':'Private catalog. V2 movie_id equals catalog_id (TMDB ID); movielens_movie_id preserves legacy ID. Existing display policy unchanged; model artifacts not built. Historical test splits preserved, not evaluated.'}
    outputs={'movies_cleaned.csv':d,**frames}
    # Write only after validation, using per-file atomic replacement.
    for filename, frame in outputs.items():
        tmp=out/(filename+'.tmp')
        frame.to_csv(tmp,index=False,encoding='utf-8-sig')
        tmp.replace(out/filename)
    tmp=out/'preprocessing_report.json.tmp'
    tmp.write_text(json.dumps(report,indent=2),encoding='utf-8')
    tmp.replace(out/'preprocessing_report.json')
    return report

if __name__=='__main__':
    sys.path.insert(0,str(ROOT))
    from recommendation_engine.eligibility import is_movie_eligible
    print(json.dumps(build(ROOT,is_movie_eligible),indent=2))
