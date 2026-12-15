"""Refresh missing Indian certifications without changing datasets or model artifacts."""
import argparse
import json
import os
import sys
import time
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from recommendation_engine.eligibility import eligible_movies, get_certificates, normalize_certificate


def read_certs(value):
    obj = json.loads(value) if isinstance(value, str) else value
    if not isinstance(obj, dict):
        raise ValueError('Invalid certification JSON')
    return obj


def extract(payload, movie_id):
    if payload.get('id') != movie_id or not isinstance(payload.get('results'), list):
        raise ValueError('Invalid response or ID mismatch')
    return sorted({normalize_certificate(entry.get('certification'))
                   for region in payload['results'] if region.get('iso_3166_1') == 'IN'
                   for entry in region.get('release_dates', [])
                   if normalize_certificate(entry.get('certification'))})


def atomic_json(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2), encoding='utf-8')
    tmp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=int, default=100, help='Maximum new API lookups per run')
    args = parser.parse_args()
    if args.limit < 1:
        parser.error('--limit must be positive')
    processed = ROOT / 'data' / 'processed'
    df = pd.read_csv(processed / 'movies_cleaned.csv')
    df['certifications'] = df['certifications'].map(read_certs)
    assert df.movie_id.is_unique and df.tmdb_id.is_unique
    baseline = set(eligible_movies(df, 'IN').movie_id)
    # Prioritize existing G/PG records as a search queue only, not as Indian certification evidence.
    missing = df[df.certifications.map(lambda c: not c.get('IN')) & df.adult.astype(str).str.strip().str.lower().eq('false')].copy()
    missing['priority'] = missing.certifications.map(lambda c: bool(get_certificates(c, 'US')) and get_certificates(c, 'US') <= {'G', 'PG'})
    missing = missing.sort_values(['priority', 'vote_count', 'movie_id'], ascending=[False, False, True])
    folder = processed / 'certification_audit'
    folder.mkdir(parents=True, exist_ok=True)
    cache_path = folder / 'in_release_date_cache.json'
    cache = json.loads(cache_path.read_text(encoding='utf-8')) if cache_path.exists() else {}
    queue = [int(x) for x in missing.tmdb_id if str(int(x)) not in cache][:args.limit]
    load_dotenv(ROOT / '.env')
    token = os.getenv('TMDB_READ_ACCESS_TOKEN') or os.getenv('TMDB_ACCESS_TOKEN') or os.getenv('TMDB_API_READ_ACCESS_TOKEN') or os.getenv('TMDB_BEARER_TOKEN')
    key = os.getenv('TMDB_API_KEY')
    if queue and not (token or key):
        raise SystemExit('No TMDB credential found in .env. Check variable names; do not share credential values.')
    session = requests.Session()
    if token:
        session.headers['Authorization'] = 'Bearer ' + token
    elif key:
        session.params = {'api_key': key}
    failures = 0
    for i, mid in enumerate(queue, 1):
        try:
            for attempt in range(4):
                response = session.get(f'https://api.themoviedb.org/3/movie/{mid}/release_dates', timeout=20)
                if response.status_code in (401, 403):
                    raise SystemExit('TMDB authentication failed. Check your local .env credentials.')
                if response.status_code == 429 or response.status_code >= 500:
                    time.sleep(min(30, 2 ** (attempt + 1)))
                    continue
                break
            if response.status_code != 200:
                print(f'Lookup failed: ID {mid}, HTTP {response.status_code}')
                failures += 1
                continue
            certs = extract(response.json(), mid)
            cache[str(mid)] = {'certifications': certs, 'source': 'TMDB movie release_dates', 'retrieved_utc': datetime.now(timezone.utc).isoformat()}
            atomic_json(cache_path, cache)
        except (requests.RequestException, ValueError, TypeError, KeyError):
            failures += 1
            print(f'Lookup failed: ID {mid}; not cached')
        if i % 20 == 0:
            print(f'Processed {i}/{len(queue)}', flush=True)
        time.sleep(.25)
    # Only supplement absent Indian records. Never overwrite an existing classification.
    updated = df.copy()
    overlay = []
    for idx, row in missing.iterrows():
        record = cache.get(str(int(row.tmdb_id)))
        if record and record['certifications']:
            certs = dict(row.certifications)
            certs['IN'] = record['certifications']
            updated.at[idx, 'certifications'] = certs
            overlay.append({'movie_id': int(row.movie_id), 'tmdb_id': int(row.tmdb_id), **record})
    after = set(eligible_movies(updated, 'IN').movie_id)
    assert baseline <= after
    assert updated.movie_id.equals(df.movie_id)
    atomic_json(folder / 'in_certification_overlay.json', overlay)
    report = {'total_movies': len(df), 'missing_IN_records_targeted': len(missing), 'cached_successful_lookups': sum(str(int(x)) in cache for x in missing.tmdb_id), 'new_lookups_attempted': len(queue), 'failed_lookups_this_run': failures, 'new_nonempty_IN_records': len(overlay), 'eligible_before': len(baseline), 'eligible_after_preview': len(after), 'additional_eligible': len(after-baseline)}
    atomic_json(folder / 'report.json', report)
    print(json.dumps(report, indent=2))
    print('Preview only: original CSV, notebook and model files unchanged.')


if __name__ == '__main__':
    main()
