"""Stage 4 questionnaire diagnostics; no dataset/model modifications."""
from pathlib import Path
import sys
import json
import math
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from recommendation_engine.engine import RecommendationEngine, UserPreferences, normset


def optimized(rows, top_k=10, relevance_floor=.20):
    """Experimental preference-only gate; quality cannot rescue weak matches."""
    out = []
    for row in rows:
        active = {k:v for k,v in row['contributions'].items() if k != 'quality'}
        weight = sum(v['weight'] for v in active.values())
        relevance = sum(v['contribution'] for v in active.values()) / weight if weight else None
        if relevance is not None and relevance < relevance_floor:
            continue
        if any(active[k]['score'] < .10 for k in ('storyline','favorite_movie') if k in active):
            continue
        out.append(dict(row, preference_relevance=relevance))
    return out[:top_k]


def audit_rows(engine, rows, p, region='IN'):
    ids = [r['movie_id'] for r in rows]
    assert len(ids)==len(set(ids)) and len(ids)<=10
    assert all(a['score']>=b['score'] for a,b in zip(rows,rows[1:]))
    for r in rows:
        i=engine.pos[r['movie_id']]; m=engine.movies.iloc[i]
        assert engine._mask(region)[i]
        assert r['movie_id'] != p.favorite_movie_id
        assert 0<=r['score']<=1
        assert math.isclose(sum(c['contribution'] for c in r['contributions'].values()),r['score'],abs_tol=1e-6)
        assert math.isclose(sum(c['weight'] for c in r['contributions'].values()),1,abs_tol=1e-6)
        if p.genres: assert normset(p.genres)&normset(m.genres)
        if p.languages: assert m.original_language in normset(p.languages)
        for col,lo,hi in [('runtime',p.min_runtime,p.max_runtime),('release_year',p.min_year,p.max_year),('vote_average',p.min_rating,None)]:
            if lo is not None: assert m[col]>=lo
            if hi is not None: assert m[col]<=hi


def main():
    e=RecommendationEngine.from_project(ROOT)
    eligible=e.ids[e._mask('IN')]
    if not len(eligible): raise RuntimeError('No eligible candidates to evaluate')
    cases={
        'science_fiction':UserPreferences(genres=['Science Fiction'],storyline='Space exploration and futuristic technology'),
        'animation':UserPreferences(genres=['Animation'],moods=['Feel-good'],storyline='Friendship and discovery'),
        'comedy':UserPreferences(genres=['Comedy'],moods=['Relaxing']),
        'mystery':UserPreferences(genres=['Mystery'],storyline='Investigation and discovery'),
        'adventure':UserPreferences(genres=['Adventure'],storyline='Exploration and a journey of discovery'),
        'runtime':UserPreferences(max_runtime=90),
        'language':UserPreferences(languages=['en']),
        'no_match':UserPreferences(min_runtime=5000),
        'default':UserPreferences(),
        'favorite':UserPreferences(favorite_movie_id=int(eligible.min())),
    }
    results=[]
    for name,p in cases.items():
        base=e.questionnaire(p,top_k=10,threshold=.25)
        # For this 45-candidate regional pool, top 100 exhausts all positive scores.
        pool=e.questionnaire(p,top_k=100,threshold=.25)
        audit_rows(e,base,p)
        trials={}
        for floor in (.15,.20,.25,.30):
            rows=optimized(pool,relevance_floor=floor)
            audit_rows(e,rows,p)
            rel=[r['preference_relevance'] for r in rows if r['preference_relevance'] is not None]
            trials[str(floor)]={'count':len(rows),'mean_preference_score':sum(rel)/len(rel) if rel else None}
        if name=='no_match': assert not base and all(x['count']==0 for x in trials.values())
        if name=='default': assert base
        results.append({'scenario':name,'baseline_count':len(base),'trials':trials})
        print(name, 'baseline:',len(base),'experimental:',trials['0.2']['count'],flush=True)
    for p in (UserPreferences(min_runtime=200,max_runtime=100),UserPreferences(genres=['invalid genre']),UserPreferences(min_rating=11)):
        try: e.questionnaire(p)
        except ValueError: pass
        else: raise AssertionError('Invalid preferences accepted')
    report={'catalog':e.n,'eligible_IN':len(eligible),'scenarios':results,'status':'QUESTIONNAIRE CHECKS PASSED','note':'Experimental gates only; no ground-truth relevance labels; no model changes. Mean preference score is not accuracy.'}
    path=ROOT/'data/processed/evaluation/questionnaire_validation.json'; path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
