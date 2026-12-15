"""Read-only local integration smoke test. No test split or model writes."""
from pathlib import Path
import sys
import json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from recommendation_engine.engine import RecommendationEngine, UserPreferences

def main():
    e=RecommendationEngine.from_project(ROOT)
    assert e.n==4976 and e.search_index.indexed_count==4976
    eligible=set(e.ids[e._mask('IN')]); assert eligible
    source=int(min(eligible))
    def check(rows):
        ids=[r['movie_id'] for r in rows]
        assert len(ids)==len(set(ids)) and set(ids)<=eligible and len(ids)<=10
        assert all(0<=r['score']<=1 for r in rows)
        assert all(a['score']>=b['score'] for a,b in zip(rows,rows[1:]))
    counts={}
    for method in ['tfidf','weighted_tfidf','semantic_only','semantic_weighted']:
        rows=e.similar(source,method=method); check(rows); assert source not in [r['movie_id'] for r in rows]; counts[method]=len(rows)
    for row in e.similar(source):
        exp=e.explain_similarity(source,row['movie_id']); assert np.isclose(exp['score'],row['score']); assert np.isclose(sum(c['contribution'] for c in exp['components'].values()),exp['score'])
    check(e.popular()); check(e.questionnaire(UserPreferences())); assert not e.questionnaire(UserPreferences(min_runtime=5000))
    q=e.questionnaire(UserPreferences(genres=['Adventure'],storyline='A journey of discovery',moods=['Feel-good'])); check(q)
    for row in q: assert np.isclose(sum(c['contribution'] for c in row['contributions'].values()),row['score'])
    users=list(e.histories)[:20]; personalized=[]
    for u in users:
        rows=e.personalized(u)['results']; check(rows); assert not set(r['movie_id'] for r in rows)&set(e.histories[u].movie_id); personalized.append(len(rows))
    check(e.personalized(-1)['results'])
    title=e.movies.iloc[e.pos[source]].title; result=e.search(title); assert result['status']=='ok'
    assert e.search('zzzzzzzzzzzzzz')['status']=='not_found'
    print(json.dumps({'catalog':e.n,'eligible_IN':len(eligible),'embedding_shape':list(e.e.shape),'provenance':e.provenance,'similarity_counts':counts,'questionnaire_count':len(q),'personalized_users_checked':len(users),'mean_personalized_results':float(np.mean(personalized)),'hybrid_semantic_weight':.25,'hybrid_collaborative_weight':.75,'status':'INTEGRATION SMOKE TEST PASSED'},indent=2))
if __name__=='__main__': main()
