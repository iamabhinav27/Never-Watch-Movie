"""Offline validation of semantic movie similarity; aggregate metrics only.
Run from the project root: python scripts/validate_similarity.py
Does not read the test split or modify existing models.
"""
import json
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/processed'
CONFIGS = {
    'original': [.35,.25,.20,.10,.10],
    'semantic_focused': [.50,.20,.15,.075,.075],
    'genre_focused': [.30,.35,.20,.075,.075],
    'balanced': [.40,.25,.20,.075,.075],
}
THRESHOLDS = [.15,.20,.25,.30]
K = 10

def parse(value):
    items = json.loads(value) if isinstance(value,str) else []
    if not isinstance(items,list): raise ValueError('Expected JSON list')
    return sorted({x.strip().casefold() for x in items if isinstance(x,str) and x.strip()})

def metadata_matrix(rows, weighted=False):
    mat = MultiLabelBinarizer(sparse_output=True).fit_transform(rows).astype(np.float32).tocsr()
    if weighted:
        freq = np.asarray(mat.sum(axis=0)).ravel()
        weights = np.log((len(rows)+1)/(freq+1))+1
    else: weights = np.ones(mat.shape[1],dtype=np.float32)
    weighted_mat = mat.multiply(weights).tocsr()
    return mat, weighted_mat, np.asarray(weighted_mat.sum(axis=1)).ravel()

def component(meta, i, binary=False):
    mat, weighted, sizes = meta
    inter = (weighted @ mat[i].T).toarray().ravel()
    available = (sizes > 0) & (sizes[i] > 0)
    if binary: return (inter > 0).astype(np.float32), available
    union = sizes + sizes[i] - inter
    return np.divide(inter,union,out=np.zeros_like(inter),where=union>0), available

def metrics(ranked, relevant):
    hits = np.isin(ranked, list(relevant)).astype(float)
    n = len(relevant)
    ideal = (1/np.log2(np.arange(min(K,n))+2)).sum()
    return np.array([hits.sum()/K,hits.sum()/n,(hits/np.log2(np.arange(len(hits))+2)).sum()/ideal,float(hits.any()),len(ranked)],dtype=float)

def main():
    movies = pd.read_csv(DATA/'movies_cleaned.csv',low_memory=False)
    index = pd.read_csv(DATA/'models/movie_index.csv')
    ids = movies.movie_id.to_numpy(dtype=np.int64)
    if len(ids)!=4976 or len(set(ids))!=len(ids) or not movies.tmdb_id.is_unique: raise ValueError('Unexpected catalog or duplicate IDs')
    if not np.array_equal(ids,index.movie_id.to_numpy()): raise ValueError('Movie index mismatch')
    emb = np.load(DATA/'models/plot_embeddings.npy',allow_pickle=False)
    if emb.shape!=(len(ids),384) or not np.isfinite(emb).all() or not np.allclose(np.linalg.norm(emb,axis=1),1,atol=1e-4): raise ValueError('Invalid embeddings')
    pos = {int(mid):i for i,mid in enumerate(ids)}
    train = pd.read_csv(DATA/'ratings_train.csv')
    val = pd.read_csv(DATA/'ratings_validation.csv')
    for frame in (train,val):
        if not frame.movie_id.isin(ids).all() or frame.duplicated(['user_id','movie_id']).any(): raise ValueError('Invalid interactions')
    if set(zip(train.user_id,train.movie_id)) & set(zip(val.user_id,val.movie_id)): raise ValueError('Split overlap')
    if not (train.groupby('user_id').timestamp.max().reindex(val.user_id.unique()) <= val.groupby('user_id').timestamp.min().reindex(val.user_id.unique())).all(): raise ValueError('Chronology mismatch')
    plots = movies.overview.fillna('').astype(str).str.strip().ne('').to_numpy()
    meta = [metadata_matrix(movies[c].map(parse).tolist(),weighted=c=='keywords') for c in ['genres','keywords','directors','cast']]
    # All catalog items are scored internally; this is not a display/recommendation API.
    configs = [(name,t,gate) for name in CONFIGS for t in THRESHOLDS for gate in (False,True)]
    sums = {c:np.zeros(5) for c in configs}
    users=0; skipped=0
    histories = {uid:g for uid,g in train.groupby('user_id')}
    for uid, group in val.groupby('user_id'):
        hist=histories.get(uid)
        relevant=set(group.loc[group.rating>=4,'movie_id'].map(pos).astype(int))
        if hist is None or not relevant:
            skipped+=1; continue
        liked=hist[hist.rating>=4].sort_values(['timestamp','movie_id'])
        if liked.empty: skipped+=1; continue
        i=pos[int(liked.iloc[-1].movie_id)]
        plot=np.clip(emb@emb[i],0,1)
        pav=plots & plots[i]
        cols=[np.where(pav,plot,0)]; av=[pav]
        for j,m in enumerate(meta):
            score,available=component(m,i,binary=j==2)
            cols.append(score); av.append(available)
        scores=np.column_stack(cols); availability=np.column_stack(av)
        unseen=np.ones(len(ids),dtype=bool)
        unseen[hist.movie_id.map(pos).to_numpy(dtype=int)]=False
        # Experimental gate: shared genre or meaningful plot similarity.
        gate_mask=(scores[:,1]>0)|(scores[:,0]>=.40)
        for name, weights in CONFIGS.items():
            w=np.asarray(weights)
            den=availability@w
            s=np.divide((scores*availability)@w,den,out=np.zeros(len(ids)),where=den>0)
            order=np.lexsort((ids,-s))
            for threshold in THRESHOLDS:
                for gate in (False,True):
                    mask=unseen & (s>=threshold)
                    if gate: mask &= gate_mask
                    ranked=order[mask[order]][:K]
                    sums[(name,threshold,gate)]+=metrics(ranked,relevant)
        users+=1
        if users%100==0: print(f'Validated {users} users',flush=True)
    if not users: raise ValueError('No evaluable users')
    results=[]
    for (name,t,gate),v in sums.items():
        p,r,ndcg,hit,fill=(v/users).tolist()
        results.append(dict(configuration=name,threshold=t,relevance_gate=gate,precision_at_10=p,recall_at_10=r,ndcg_at_10=ndcg,hit_rate_at_10=hit,mean_results=fill))
    results.sort(key=lambda x:(-x['ndcg_at_10'],-x['recall_at_10'],-x['mean_results'],x['configuration'],x['threshold'],x['relevance_gate']))
    baseline=next(x for x in results if x['configuration']=='original' and x['threshold']==.15 and not x['relevance_gate'])
    report=dict(catalog_size=len(ids),users_evaluated=users,users_skipped=skipped,configurations_tested=len(results),baseline=baseline,best_validation=results[0],all_results=results,limitations=['Latest positive training movie as single anchor; historical likes are a proxy for similarity, not human relevance labels.','Full internal catalog evaluation, not eligible-only serving metrics.','Catalog selection used all historical ratings; current metadata is not a historical snapshot.','Test split untouched; selection is provisional.','Index and norms checked; embedding text/model provenance not established by these checks.'])
    out=DATA/'evaluation'; out.mkdir(exist_ok=True)
    path=out/'similarity_validation.json'; path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('all_results','limitations')},indent=2))
    print('Report:',path)

if __name__=='__main__': main()
