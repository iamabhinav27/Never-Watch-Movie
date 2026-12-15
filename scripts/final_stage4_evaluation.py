"""Frozen held-out evaluation and explanation checks. No model or dataset writes."""
import hashlib
import json
import math
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from recommendation_engine.engine import RecommendationEngine, UserPreferences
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
    data=ROOT/'data/processed'
    output=data/'evaluation/final_stage4_test.json'
    if output.exists():
        raise FileExistsError('Final test report already exists. Preserve it; do not retune on test results.')
    validation_report=json.loads((data/'evaluation/hybrid_validation.json').read_text(encoding='utf-8'))
    require(validation_report['best_validation']['model']=='hybrid_0.25','Unexpected validation selection')
    e=RecommendationEngine.from_project(ROOT)
    require(e.n==4976,'Unexpected catalog size')
    graph_report=json.loads((data/'graph/report.json').read_text(encoding='utf-8'))
    for filename, digest in graph_report['input_fingerprints'].items():
        path=data/filename.replace('\\','/')
        require(hashlib.sha256(path.read_bytes()).hexdigest()==digest,'Graph input changed: '+filename)
    graph=json.loads((data/'graph/neighbors_IN.json').read_text(encoding='utf-8'))
    eligible=set(map(int,e.ids[e._mask('IN')]))
    require(set(map(int,graph))==eligible,'Graph eligibility mismatch')
    checked=0
    # Check up to three edges per eligible source, using the runtime scorer.
    for source,edges in graph.items():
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
    print('Explanation and graph checks passed; starting frozen held-out evaluation.',flush=True)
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
    # Same training-only history and candidate protocol as validation; no test tuning.
    result=evaluate(e.ids,e.e,train,test)
    selected=next(r for r in result['results'] if r['model']=='hybrid_0.25')
    report={'catalog':e.n,'eligible_IN':len(eligible),'training_ratings':len(train),'validation_ratings':len(val),'test_ratings':len(test),'users_evaluated':result['users_evaluated'],'users_skipped':result['users_skipped'],'frozen_model':'hybrid_0.25','selected_test_metrics':selected,'comparison_test_metrics':result['results'],'validation_selected_metrics':validation_report['best_validation'],'graph_explanations_checked':checked,'questionnaire_explanations_checked':qcount,'provenance':e.provenance,'status':'FINAL EVALUATION AND EXPLANATION CHECKS PASSED','limitations':['Full internal catalog offline evaluation, not user-facing performance.','No independent human relevance labels for graph or questionnaire.','Current metadata and catalog selection using all ratings can introduce temporal bias.','Legacy embedding provenance remains incomplete.','Test results are reporting only; no model selection or tuning from test.']}
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8') as f: json.dump(report,f,indent=2,allow_nan=False)
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
