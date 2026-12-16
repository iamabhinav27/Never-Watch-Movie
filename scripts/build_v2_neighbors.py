"""Build private full-catalog neighbors and a separate eligibility-filtered graph.
Run from project root: python scripts/build_v2_neighbors.py
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy.sparse import csr_matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from recommendation_engine.engine import SIMILARITY_WEIGHTS
from recommendation_engine.engine_v2 import V2RecommendationEngine


def prepare(engine):
    matrices = {}
    for name, sets in engine.sets.items():
        vocab = {v: i for i, v in enumerate(sorted(set().union(*sets)))}
        rows, cols, data = [], [], []
        for i, values in enumerate(sets):
            for v in sorted(values):
                rows.append(i); cols.append(vocab[v])
                data.append(np.sqrt(engine.idf[v]) if name == 'keywords' else 1.)
        mat = csr_matrix((np.asarray(data, dtype=np.float64), (rows, cols)), shape=(engine.n, len(vocab)))
        mass = np.asarray(mat.multiply(mat).sum(axis=1)).ravel()
        matrices[name] = (mat, mass)
    return matrices


def block_scores(e, matrices, start, end):
    avail = e.plot_available[start:end, None] & e.plot_available[None, :]
    plot = np.clip(e.e[start:end] @ e.e.T, 0, 1)
    num = SIMILARITY_WEIGHTS['plot'] * np.where(avail, plot, 0.).astype(np.float64)
    den = SIMILARITY_WEIGHTS['plot'] * avail.astype(np.float64)
    for name, (mat, mass) in matrices.items():
        inter = (mat[start:end] @ mat.T).toarray()
        av = (mass[start:end,None] > 0) & (mass[None,:] > 0)
        if name == 'director':
            sim = (inter > 0).astype(float)
        else:
            union = mass[start:end,None] + mass[None,:] - inter
            sim = np.divide(inter, union, out=np.zeros_like(inter), where=union>0)
        num += SIMILARITY_WEIGHTS[name] * sim * av
        den += SIMILARITY_WEIGHTS[name] * av
    return np.clip(np.divide(num, den, out=np.zeros_like(num), where=den>0),0,1)


def build(e, k=20, threshold=.15, region='IN', block=64):
    if not 1 <= k <= 20 or not 0 <= threshold <= 1 or block < 1:
        raise ValueError('Invalid graph parameters')
    mats = prepare(e)
    eligible = np.asarray(e._mask(region))
    if eligible.shape != (e.n,) or eligible.dtype != np.bool_:
        raise ValueError("Invalid eligibility mask")
    private, public = {}, {}
    for start in range(0,e.n,block):
        end = min(start+block,e.n)
        scores = block_scores(e,mats,start,end)
        for off, i in enumerate(range(start,end)):
            score = scores[off]
            # Reference check against runtime scorer for representative rows.
            if i in {0,e.n//2,e.n-1}:
                np.testing.assert_allclose(score,e._components(i)[0],atol=2e-6,rtol=1e-5)
            mask = np.ones(e.n,dtype=bool); mask[i]=False
            def edges(candidate_mask):
                idx=e._rank(score,candidate_mask,k,threshold)
                return [{'target_id':int(e.ids[j]),'score':float(score[j])} for j in idx]
            private[str(e.ids[i])] = edges(mask)
            if eligible[i]:
                # Rank within eligible candidates directly, not after global top-k truncation.
                public[str(e.ids[i])] = edges(mask & eligible)
        if end % (block*10)==0 or end==e.n:
            print(f'Processed {end}/{e.n} movies',flush=True)
    for graph, allowed in [(private,set(map(int,e.ids))),(public,set(map(int,e.ids[eligible])))]:
        assert set(map(int,graph))==allowed
        for source, edges in graph.items():
            targets=[x['target_id'] for x in edges]
            assert len(targets)<=k and len(targets)==len(set(targets))
            assert int(source) not in targets and set(targets)<=allowed
            assert all(threshold<=x['score']<=1 and x['score']>0 for x in edges)
            assert all(a['score']>=b['score'] for a,b in zip(edges,edges[1:]))
    return private,public


def atomic_json(path,value):
    tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(value,allow_nan=False,indent=2),encoding='utf-8'); tmp.replace(path)


def main():
    p=argparse.ArgumentParser(); p.add_argument('--threshold',type=float,default=.15); p.add_argument('--top-k',type=int,default=20); args=p.parse_args()
    e=V2RecommendationEngine.from_project(ROOT)
    private,public=build(e,args.top_k,args.threshold)
    path=ROOT/'data/processed/v2/graph'; path.mkdir(parents=True,exist_ok=True)
    source=ROOT/'data/processed/v2'
    fingerprints={str(f.relative_to(source)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [source/'movies_cleaned.csv',source/'models/movie_index.csv',source/'models/plot_embeddings.npy']}
    report={'catalog':e.n,'eligible_IN':len(public),'top_k':args.top_k,'threshold':args.threshold,'weights':SIMILARITY_WEIGHTS,'internal_edges':sum(map(len,private.values())),'eligible_edges':sum(map(len,public.values())),'internal_isolated_nodes':sum(not x for x in private.values()),'eligible_isolated_nodes':sum(not x for x in public.values()),'provenance':e.provenance,'input_fingerprints':fingerprints,'status':'V2 GRAPH NEIGHBOR CHECKS PASSED','note':'Directed top-k graph; internal file is private and must never be served to clients. Public graph must be rechecked against current eligibility at serving time. Threshold is provisional; scores are not relevance accuracy.'}
    atomic_json(path/'neighbors_internal.json',private)
    atomic_json(path/'neighbors_IN.json',public)
    atomic_json(path/'report.json',report)
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
