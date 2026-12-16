"""Collect additional India-certified movies into a separate staging folder.
Run from project: python scripts/expand_catalog_v2.py --limit 100
No existing catalog, interaction, or model file is modified.
"""
import argparse
from datetime import date
import json
import re
import time
from collections import Counter
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {'U', 'UA7+', 'UA13+'}

def normalize(value):
    return re.sub(r'[\s/\-]', '', value.strip().upper()) if isinstance(value, str) else ''

def valid_record(movie, movie_id):
    if not isinstance(movie, dict) or movie.get('id') != movie_id or movie.get('adult') is not False:
        return False
    ratings = set()
    for region in (movie.get('release_dates') or {}).get('results', []):
        if region.get('iso_3166_1') == 'IN':
            for release in region.get('release_dates', []):
                value = release.get('certification')
                if value is not None and not isinstance(value, str):
                    return False
                if isinstance(value, str) and value.strip():
                    ratings.add(normalize(value))
    return bool(ratings) and ratings.issubset(ALLOWED)

def atomic_json(path, data):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--limit', type=int, default=100, help='Maximum new accepted records this run')
    p.add_argument('--start-year', type=int, default=1900)
    p.add_argument('--end-year', type=int, default=date.today().year)
    p.add_argument('--max-pages', type=int, default=10, help='Maximum discovery pages per certification')
    args = p.parse_args()
    if not 1 <= args.limit <= 2000 or not 1 <= args.max_pages <= 500:
        p.error('Invalid limit or page count')
    if not 1870 <= args.start_year <= args.end_year <= date.today().year:
        p.error('Invalid year range')
    import download_tmdb as source
    base = pd.read_csv(ROOT / 'data/processed/movies_cleaned.csv', low_memory=False)
    raw = pd.read_csv(source.CSV_PATH, low_memory=False)
    existing = set(base.tmdb_id.dropna().astype(int)) | set(raw.tmdb_id.dropna().astype(int))
    out = ROOT / 'data/raw/tmdb_expansion'
    cache = out / 'movies'
    cache.mkdir(parents=True, exist_ok=True)
    records = {}
    for path in cache.glob('*.json'):
        movie = json.loads(path.read_text(encoding='utf-8'))
        mid = int(path.stem)
        if mid not in existing and valid_record(movie, mid):
            records[mid] = source.extract_movie_data(movie)
    csv_path = out / 'tmdb_movies.csv'
    if csv_path.exists():
        prior = pd.read_csv(csv_path, low_memory=False)
        if not prior.tmdb_id.is_unique or not set(prior.tmdb_id.astype(int)).issubset(records):
            raise RuntimeError('Existing staging CSV is not fully represented in validated cache; stopping to preserve it.')
    before = len(records)
    seen = set(existing) | set(records)
    counts = Counter()
    checkpoint = out / 'discovery_v2_checkpoint.json'
    state = json.loads(checkpoint.read_text(encoding='utf-8')) if checkpoint.exists() else {}
    try:
        for year in range(args.end_year, args.start_year - 1, -1):
            for cert in ['U', 'UA 7+', 'UA 13+']:
                key = f'{year}:{cert}'
                start = int(state.get(key, 1))
                for page in range(start, args.max_pages + 1):
                    if len(records)-before >= args.limit:
                        break
                    response = source.session.get(f'{source.BASE_URL}/discover/movie', params={
                        'region':'IN','certification_country':'IN','certification':cert,
                        'include_adult':'false','include_video':'false','language':'en-US',
                        'sort_by':'popularity.desc','vote_count.gte':5,'page':page,
                        'primary_release_year':year}, timeout=(15,60))
                    response.raise_for_status()
                    result = response.json()
                    counts['discovery_requests'] += 1
                    time.sleep(source.REQUEST_DELAY)
                    if not result.get('results'):
                        state[key] = 501
                        atomic_json(checkpoint, state)
                        break
                    for item in result['results']:
                        if len(records)-before >= args.limit:
                            break
                        mid = item.get('id')
                        if not isinstance(mid,int) or mid <= 0 or mid in seen or item.get('adult') is not False:
                            continue
                        movie, error = source.fetch_movie(mid)
                        counts['detail_requests'] += 1
                        time.sleep(source.REQUEST_DELAY)
                        if error:
                            counts['detail_failures'] += 1
                            raise RuntimeError(f'Detail request failed: {error}; rerun to resume this page')
                        seen.add(mid)
                        if not valid_record(movie, mid):
                            counts['certification_rejections'] += 1
                            continue
                        row = source.extract_movie_data(movie)
                        if not str(row.get('title') or '').strip() or not str(row.get('overview') or '').strip() or not json.loads(row['genres']):
                            counts['metadata_rejections'] += 1
                            continue
                        atomic_json(cache / f'{mid}.json', movie)
                        records[mid] = row
                        print(f'Accepted {len(records)-before}/{args.limit}', flush=True)
                    if len(records)-before >= args.limit:
                        break  # revisit partial page on next run; cached IDs are skipped
                    last = page >= min(500, int(result.get('total_pages', 500)))
                    state[key] = 501 if last else page + 1
                    atomic_json(checkpoint, state)
                    if last:
                        break
                if len(records)-before >= args.limit:
                    break
            if len(records)-before >= args.limit:
                break
    finally:
        source.session.close()
        frame = pd.DataFrame(list(records.values()), columns=raw.columns)
        if not frame.empty:
            assert frame.tmdb_id.is_unique and not frame.tmdb_id.isin(existing).any()
        temp = out / 'tmdb_movies.tmp'
        frame.to_csv(temp, index=False, encoding='utf-8-sig')
        temp.replace(out / 'tmdb_movies.csv')
        report = {'existing_processed_movies':len(base),'previous_staged_movies':before,
                  'new_accepted_movies':len(records)-before,'total_staged_movies':len(records),
                  'target_reached':len(records)-before>=args.limit, **dict(counts),
                  'year_range':[args.start_year,args.end_year], 'note':'Staging only; original data and models unchanged. TMDB recorded classifications are not independent CBFC verification.'}
        atomic_json(out / 'report.json', report)
        print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
