"""Offline validation only. Never emits movie titles or recommendations."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.preprocessing import normalize


def evaluate(ids, embeddings, train, validation):
    ids = np.asarray(ids)
    assert len(set(ids)) == len(ids)
    pos = {int(v): i for i, v in enumerate(ids)}
    assert embeddings.shape[0] == len(ids) and np.isfinite(embeddings).all()
    assert train.movie_id.isin(ids).all() and validation.movie_id.isin(ids).all()
    assert not set(zip(train.user_id, train.movie_id)) & set(zip(validation.user_id, validation.movie_id))
    users = {u: i for i, u in enumerate(sorted(train.user_id.unique()))}
    positive = train[train.rating >= 4]
    x = csr_matrix((np.ones(len(positive), dtype=np.float32), (positive.user_id.map(users), positive.movie_id.map(pos))), shape=(len(users), len(ids)))
    item = normalize(x.T.tocsr(), norm='l2')
    pop = np.asarray(x.sum(axis=0)).ravel()
    e = normalize(embeddings.astype(np.float32))
    names = ['popularity', 'semantic_profile', 'collaborative'] + [f'hybrid_{a:.2f}' for a in (.25,.5,.75)]
    stats = {n: [] for n in names}
    skipped = 0
    for u, held in validation.groupby('user_id'):
        history = train[train.user_id == u]
        liked = history[history.rating >= 4]
        truth = set(held.loc[held.rating >= 4, 'movie_id'].map(pos))
        if liked.empty or not truth:
            skipped += 1
            continue
        seen = history.movie_id.map(pos).to_numpy(dtype=int)
        liked_idx = liked.movie_id.map(pos).to_numpy(dtype=int)
        profile = e[liked_idx].mean(axis=0)
        semantic = np.maximum(e @ profile / max(float(np.linalg.norm(profile)), 1e-12), 0)
        collaborative = np.asarray((item @ item[liked_idx].T).mean(axis=1)).ravel()
        mask = np.ones(len(ids), dtype=bool); mask[seen] = False
        def scale(s):
            s = s.copy(); maximum = s[mask].max() if mask.any() else 0
            return s / maximum if maximum > 0 else s
        scores = {'popularity':pop, 'semantic_profile':semantic, 'collaborative':collaborative}
        for a in (.25,.5,.75):
            scores[f'hybrid_{a:.2f}'] = a*scale(semantic)+(1-a)*scale(collaborative)
        for name, score in scores.items():
            candidates = np.flatnonzero(mask & (score > 0))
            order = np.lexsort((ids[candidates], -pop[candidates], -score[candidates]))
            ranked = candidates[order[:10]]
            hit = np.array([int(i in truth) for i in ranked])
            discount = 1/np.log2(np.arange(2, len(hit)+2))
            ideal = (1/np.log2(np.arange(2,min(10,len(truth))+2))).sum()
            stats[name].append([hit.sum()/10, hit.sum()/len(truth), float(hit @ discount)/ideal, float(hit.any()), len(ranked)])
    if not stats[names[0]]: raise ValueError('No evaluable users')
    keys = ['precision_at_10','recall_at_10','ndcg_at_10','hit_rate_at_10','mean_results']
    results = [{'model':n, **dict(zip(keys, map(float,np.mean(stats[n],axis=0))))} for n in names]
    return {'users_evaluated':len(stats[names[0]]), 'users_skipped':skipped, 'results':results, 'best_validation':max(results,key=lambda r:r['ndcg_at_10']), 'note':'Full-catalog offline benchmark only; not user-facing eligibility or graph relevance. Hybrid suffix is semantic weight. Current metadata and catalog selection can contain temporal bias.'}


def main():
    root = Path(__file__).resolve().parents[1]/'data'/'processed'
    movies = pd.read_csv(root/'movies_cleaned.csv')
    index = pd.read_csv(root/'models'/'movie_index.csv')
    assert movies.movie_id.tolist() == index.movie_id.tolist(), 'Index mismatch'
    e = np.load(root/'models'/'plot_embeddings.npy',allow_pickle=False)
    train = pd.read_csv(root/'ratings_train.csv')
    val = pd.read_csv(root/'ratings_validation.csv')
    report = evaluate(movies.movie_id.to_numpy(),e,train,val)
    out = root/'evaluation'/'hybrid_validation.json'; out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__ == '__main__': main()
