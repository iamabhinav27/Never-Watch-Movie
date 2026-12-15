"""Read-only project audit except for writing a new audit report. No model fitting or test rerun."""
import hashlib, json, subprocess, sys, math
from pathlib import Path
import pandas as pd
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/processed'
sys.path.insert(0, str(ROOT))
checks = []

def check(name, fn):
    try:
        detail = fn()
        checks.append({'check': name, 'status': 'PASS', 'detail': detail})
    except Exception as exc:
        checks.append({'check': name, 'status': 'FAIL', 'detail': type(exc).__name__ + ': ' + str(exc)})
    print(checks[-1]['status'], name, flush=True)

def require(ok, msg):
    if not ok: raise ValueError(msg)

def run(args):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, errors='replace')

def command(args):
    p = run(args)
    require(p.returncode == 0, 'Command failed: ' + ' '.join(args[:3]) + '; inspect separately')
    return p.stdout.strip()

def git_safety():
    tracked = command(['git','ls-files']).splitlines()
    sensitive = [p for p in tracked if (Path(p).name.startswith('.env') and Path(p).name not in {'.env.example','.env.sample','.env.template'}) or Path(p).name == 'neighbors_internal.json' or p.startswith('data/raw/tmdb_expansion/') or p.startswith('.venv/') or Path(p).name.endswith('_backup.ipynb')]
    require(not sensitive, 'Sensitive/private or backup paths tracked: ' + ', '.join(sensitive))
    for p in ['.env','.venv/a','data/processed/graph/neighbors_internal.json']:
        require(run(['git','check-ignore','--no-index',p]).returncode == 0, 'Not ignored: '+p)
    return {'branch':command(['git','branch','--show-current']), 'tracked_sensitive_paths':0,'note':'Path checks only; no secret values or history scanned.'}

def raw():
    counts = {}
    for name,n in [('movies',9742),('ratings',100836),('tags',3683),('links',9742)]:
        df=pd.read_csv(ROOT/f'data/raw/movielens/{name}.csv'); counts[name]=len(df); require(len(df)==n,'Raw count mismatch: '+name)
    tmdb=pd.read_csv(ROOT/'data/raw/tmdb/tmdb_movies.csv'); require(len(tmdb)==4976,'TMDB count mismatch'); require(tmdb.tmdb_id.notna().all() and tmdb.tmdb_id.is_unique,'TMDB IDs invalid')
    counts['tmdb']=len(tmdb); return counts

def processed():
    m=pd.read_csv(DATA/'movies_cleaned.csv'); require(len(m)==4976,'Catalog count mismatch')
    for col in ['movie_id','tmdb_id']: require(m[col].notna().all() and m[col].is_unique,'Invalid '+col)
    r=pd.read_csv(DATA/'ratings_cleaned.csv'); require(len(r)==94635,'Clean rating count mismatch')
    cols=['user_id','movie_id','rating','timestamp']; frames=[]; pairs=[]
    for split,n in [('train',76229),('validation',9203),('test',9203)]:
        a=pd.read_csv(DATA/f'ratings_{split}.csv'); require(len(a)==n,'Split count mismatch: '+split); require(a[cols].notna().all().all() and a.movie_id.isin(m.movie_id).all() and a.rating.between(.5,5).all(),'Invalid split rows'); require(not a.duplicated(['user_id','movie_id']).any(),'Duplicate interaction'); frames.append(a); pairs.append(set(zip(a.user_id,a.movie_id)))
    require(not any(pairs[i]&pairs[j] for i in range(3) for j in range(i+1,3)),'Split overlap')
    for a,b in zip(frames,frames[1:]):
        first=b.groupby('user_id').timestamp.min(); require((a.groupby('user_id').timestamp.max().reindex(first.index)<=first).all(),'Chronology mismatch')
    pd.testing.assert_frame_equal(pd.concat(frames)[cols].sort_values(cols).reset_index(drop=True),r[cols].sort_values(cols).reset_index(drop=True),check_dtype=False)
    for split,a in zip(['validation','test'],frames[1:]):
        p=pd.read_csv(DATA/f'{split}_positive.csv'); require(set(zip(p.user_id,p.movie_id))==set(zip(a.loc[a.rating>=4,'user_id'],a.loc[a.rating>=4,'movie_id'])),'Positive split mismatch')
    return {'movies':len(m),'ratings':len(r),'columns':len(m.columns),'splits':[len(a) for a in frames],'missing_values_by_column':{k:int(v) for k,v in m.isna().sum().items() if v}}

def graph():
    from recommendation_engine.eligibility import eligible_movies
    from recommendation_engine.engine import decode
    m=pd.read_csv(DATA/'movies_cleaned.csv'); m['certifications']=m.certifications.map(lambda x:decode(x,dict)); ids=set(map(int,m.movie_id)); eligible=set(map(int,eligible_movies(m,'IN').movie_id))
    folder=DATA/'graph'; report=json.loads((folder/'report.json').read_text(encoding='utf-8'))
    require(report['top_k']==20 and report['threshold']==.15 and report['weights']=={'plot':.35,'genre':.25,'keywords':.2,'director':.1,'cast':.1},'Graph config changed')
    for name,digest in report['input_fingerprints'].items(): require(hashlib.sha256((DATA/name.replace('\\','/')).read_bytes()).hexdigest()==digest,'Fingerprint mismatch: '+name)
    for file,allowed,key in [('neighbors_internal.json',ids,'internal'),('neighbors_IN.json',eligible,'eligible')]:
        g=json.loads((folder/file).read_text(encoding='utf-8')); require(set(map(int,g))==allowed,'Graph node mismatch')
        for source,edges in g.items():
            targets=[int(e['target_id']) for e in edges]; scores=[float(e['score']) for e in edges]
            require(len(targets)<=20 and len(targets)==len(set(targets)) and int(source) not in targets and set(targets)<=allowed,'Invalid graph edges'); require(all(math.isfinite(s) and .15<=s<=1 for s in scores) and scores==sorted(scores,reverse=True),'Invalid graph scores')
        require(sum(map(len,g.values()))==report[key+'_edges'],'Graph edge count mismatch')
    return {'nodes':len(ids),'eligible_nodes':len(eligible),'internal_edges':report['internal_edges'],'eligible_edges':report['eligible_edges']}

def reports():
    folder=DATA/'evaluation'; reports={n:json.loads((folder/(n+'.json')).read_text(encoding='utf-8')) for n in ['similarity_validation','hybrid_validation','questionnaire_validation','final_stage4_test']}; f=reports['final_stage4_test']; v=reports['hybrid_validation']
    require(f['status']=='FINAL EVALUATION AND EXPLANATION CHECKS PASSED' and reports['questionnaire_validation']['status']=='QUESTIONNAIRE CHECKS PASSED','Report status mismatch'); require(f['frozen_model']==v['best_validation']['model']=='hybrid_0.25' and f['validation_selected_metrics']==v['best_validation'],'Frozen model mismatch'); require(f['graph_explanations_checked']>0 and f['questionnaire_explanations_checked']>0,'Missing explanation checks'); require(f['training_ratings']==76229 and f['validation_ratings']==f['test_ratings']==9203,'Report split counts mismatch')
    return {'frozen_model':f['frozen_model'],'test_metrics':f['selected_test_metrics'],'limitations':f['limitations'],'note':'Existing reports checked; test predictions not recomputed.'}

def main():
    check('Stage 1 dependency consistency',lambda:command([sys.executable,'-m','pip','check']))
    check('Stage 1 Git path safety',git_safety)
    check('Stage 2 raw datasets',raw)
    check('Stage 3 processed datasets and splits',processed)
    check('Stage 4 automated regression tests',lambda:command([sys.executable,'-m','unittest','discover','-s','tests','-p','test_integrated_engine.py','-v']))
    check('Stage 4 runtime smoke test',lambda:command([sys.executable,'scripts/check_integrated_engine.py']))
    check('Stage 4 graph and artifact integrity',graph)
    check('Stage 4 saved evaluation reports',reports)
    result={'checks':checks,'passed':sum(x['status']=='PASS' for x in checks),'failed':sum(x['status']=='FAIL' for x in checks),'limitations':['Local audit only; no independent relevance labels, full Git history secret scan or deployment security audit.','Legacy embedding provenance incomplete.','Full internal catalog evaluation is not user-facing quality.','Manual demonstration and documentation remain separate.']}
    result['status']='AUDIT CHECKS PASSED' if not result['failed'] else 'AUDIT REQUIRES FIXES'
    out=DATA/'evaluation/stages_1_4_audit.json'; out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8'); print(json.dumps(result,indent=2)); return int(bool(result['failed']))

if __name__=='__main__': sys.exit(main())
