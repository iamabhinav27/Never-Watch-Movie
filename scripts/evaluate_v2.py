"""V2 regression benchmark and integrity checks; no model or dataset writes."""
import hashlib
import json
import math
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from recommendation_engine.engine import UserPreferences
from recommendation_engine.engine_v2 import V2RecommendationEngine
from evaluate_hybrid import evaluate
from validate_questionnaire import audit_rows


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_contributions(parts, score):
    require(all(0 <= v['score'] <= 1 and 0 <= v['weight'] <= 1 for v in parts.values()), 'Invalid component')
    require(math.isclose(sum(v['weight'] for v in parts.values()), 1, abs_tol=1e-6), 'Weight mismatch')
    for v in parts.values():
        require(math.isclose(v['score']*v['weight'],v['contribution'],abs_tol=1e-6), 'Contribution mismatch')
    require(math.isclose(sum(v['contribution'] for v in parts.values()),score,abs_tol=1e-6), 'Score mismatch')


def main():
    v1=ROOT/'data/processed'
    data=v1/'v2'
    output=data/'evaluation/v2_regression.json'
    if output.exists():
        raise FileExistsError('Final test report already exists. Preserve it; do not retune on test results.')
    validation_report=json.loads((v1/'evaluation/hybrid_validation.json').read_text(encoding='utf-8'))
    require(validation_report['best_validation']['model']=='hybrid_0.25','Unexpected validation selection')
    e=V2RecommendationEngine.from_project(ROOT)
    require(e.n==7219,'Unexpected catalog size')
    require(e.search_index.indexed_count==e.n,'Search index mismatch')
    graph_report=json.loads((data/'graph/report.json').read_text(encoding='utf-8'))
    for filename, digest in graph_report['input_fingerprints'].items():
        path=data/filename.replace('\\','/')
        require(hashlib.sha256(path.read_bytes()).hexdigest()==digest,'Graph input changed: '+filename)
    graph=json.loads((data/'graph/neighbors_IN.json').read_text(encoding='utf-8'))
    eligible=set(map(int,e.ids[e._mask('IN')]))
    require(set(map(int,graph))==eligible,'Graph eligibility mismatch')
    checked=0
    # Check up to three edges per eligible source, using the runtime scorer.
    for source in sorted(graph, key=int)[::max(1,len(graph)//50)][:50]:
        edges=graph[source]
        for edge in edges[:3]:
            target=int(edge['target_id'])
            require(target in eligible and target!=int(source),'Invalid graph endpoint')
            ex=e.explain_similarity(int(source),target)
            check_contributions(ex['components'],ex['score'])
            require(math.isclose(ex['score'],edge['score'],abs_tol=2e-6),'Graph score mismatch')
            checked+=1
    require(checked>0,'No graph explanations checked')
    cases=[UserPreferences(),UserPreferences(genres=['Science Fiction'],storyline='Space exploration'),UserPreferences(genres=['Animation'],moods=['Feel-good']),UserPreferences(max_runtime=90),UserPreferences(min_runtime=5000)]
    if eligible: cases.append(UserPreferences(favorite_movie_id=min(eligible)))
    qcount=0
    for p in cases:
        rows=e.questionnaire(p)
        audit_rows(e,rows,p)
        for row in rows:
            check_contributions(row['contributions'],row['score'])
            rel=row['preference_relevance']
            if rel is not None:
                require(rel>=.15-1e-7,'Preference floor violated')
                for name in ('storyline','favorite_movie'):
                    if name in row['contributions']:
                        require(row['contributions'][name]['score']>=.10-1e-7,'Component floor violated')
            qcount+=1
        if p.min_runtime==5000: require(not rows,'No-match case failed')
    require(qcount>0,'No questionnaire explanations checked')
    print('Explanation and graph checks passed; starting V2 regression evaluation.',flush=True)
    train=pd.read_csv(data/'ratings_train.csv'); val=pd.read_csv(data/'ratings_validation.csv'); test=pd.read_csv(data/'ratings_test.csv')
    frames=[train,val,test]
    pairs=[]
    for frame in frames:
        require(frame.movie_id.isin(e.ids).all() and not frame.duplicated(['user_id','movie_id']).any(),'Invalid interactions')
        require(frame.rating.between(.5,5).all(),'Invalid ratings')
        pairs.append(set(zip(frame.user_id,frame.movie_id)))
    require(not any(pairs[i]&pairs[j] for i in range(3) for j in range(i+1,3)),'Split overlap')
    for a,b in [(train,val),(train,test),(val,test)]:
        first=b.groupby('user_id').timestamp.min(); last=a.groupby('user_id').timestamp.max().reindex(first.index)
        require((last<=first).all(),'Chronology mismatch')
    mapping=e.movies.dropna(subset=['movielens_movie_id']).set_index('movielens_movie_id').movie_id
    require(mapping.index.is_unique and len(mapping)==4976,'Legacy mapping mismatch')
    for name,frame in zip(('train','validation','test'),frames):
        old=pd.read_csv(v1/f'ratings_{name}.csv')
        old['movie_id']=old.movie_id.map(mapping).astype('int64')
        cols=['user_id','movie_id','rating','timestamp']
        pd.testing.assert_frame_equal(old[cols].sort_values(cols).reset_index(drop=True),frame[cols].sort_values(cols).reset_index(drop=True),check_dtype=False)
    private=json.loads((data/'graph/neighbors_internal.json').read_text(encoding='utf-8'))
    for g,allowed,count in [(private,set(map(int,e.ids)),graph_report['internal_edges']),(graph,eligible,graph_report['eligible_edges'])]:
        require(set(map(int,g))==allowed,'Graph node mismatch')
        require(sum(map(len,g.values()))==count,'Graph edge count mismatch')
        for src,edges in g.items():
            targets=[int(x['target_id']) for x in edges]; scores=[x['score'] for x in edges]
            require(len(targets)<=20 and len(set(targets))==len(targets) and int(src) not in targets and set(targets)<=allowed,'Graph endpoint mismatch')
            require(all(.15<=s<=1 for s in scores) and scores==sorted(scores,reverse=True),'Graph score/order mismatch')
    cold=set(map(int,e.ids))-set(map(int,train.movie_id))
    cold_eligible=sorted(cold&eligible)
    require(len(cold)==2289 and cold_eligible,'Cold start coverage mismatch')
    timings=[]
    for mid in cold_eligible[:20]:
        start=time.perf_counter(); rows=e.similar(mid); timings.append((time.perf_counter()-start)*1000)
        require(all(r['movie_id'] in eligible and r['movie_id']!=mid for r in rows),'Cold start output invalid')
    for u in list(e.histories)[:20]:
        rows=e.personalized(u)['results']; require(all(r['movie_id'] in eligible for r in rows),'Personalized output invalid')
        require(not set(r['movie_id'] for r in rows)&set(e.histories[u].movie_id),'Seen movie returned')
    # Same training-only history and candidate protocol as validation; no test tuning.
    result=evaluate(e.ids,e.e,train,test)
    selected=next(r for r in result['results'] if r['model']=='hybrid_0.25')
    report={'catalog':e.n,'eligible_IN':len(eligible),'training_ratings':len(train),'validation_ratings':len(val),'test_ratings':len(test),'users_evaluated':result['users_evaluated'],'users_skipped':result['users_skipped'],'frozen_model':'hybrid_0.25','selected_test_metrics':selected,'comparison_test_metrics':result['results'],'validation_selected_metrics':validation_report['best_validation'],'graph_explanations_checked':checked,'questionnaire_explanations_checked':qcount,'provenance':e.provenance,'cold_start_movies':len(cold),'eligible_cold_start_movies':len(cold_eligible),'cold_start_sources_checked':len(timings),'mean_similarity_ms':float(np.mean(timings)),'v1_test_metrics':json.loads((v1/'evaluation/final_stage4_test.json').read_text(encoding='utf-8'))['selected_test_metrics'],'status':'V2 REGRESSION CHECKS PASSED','limitations':['Full internal catalog offline evaluation, not user-facing performance.','No independent human relevance labels for graph or questionnaire.','Current metadata and catalog selection using all ratings can introduce temporal bias.','V2 plot fingerprint checked; no independent semantic relevance assessment.','Previously used V1 test split reused for regression only, not independent testing. No tuning from these results.']}
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8') as f: json.dump(report,f,indent=2,allow_nan=False)
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
