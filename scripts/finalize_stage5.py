"""Export and validate Stage 5 graph data; no changes to models or policy."""
import argparse
import json
import math
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from graph_expand_v2 import build_payload, ROOT
from demo_graph import load_graph
from compare_graph_weights import NEW, weighted_scores
from graph_v3 import collection, boosted


def explain(components, available, same_collection):
    den = sum(NEW[k] for k in NEW if available[k])
    parts = {k: {'similarity': float(components[k]),
                 'effective_weight': .8 * NEW[k] / den if den and available[k] else 0.0}
             for k in NEW}
    for part in parts.values():
        part['contribution'] = part['similarity'] * part['effective_weight']
    parts['collection'] = {'similarity': float(same_collection), 'effective_weight': .2,
                           'contribution': .2 * float(same_collection)}
    return {'score': sum(p['contribution'] for p in parts.values()), 'components': parts}


def validate(payload, approved, explanation):
    initial = payload['initial']; seed = payload['seed']; pool = set(payload['nodes'])
    assert len(initial) == len(set(initial)) and 1 <= len(initial) <= 18
    assert seed in initial and set(initial) <= pool <= approved and len(pool) <= 100
    assert set(payload['links']) == pool
    edges = payload['edges']; seen = set(); connected = {seed}
    assert len(edges) <= len(initial) - 1 + 5
    assert sum(seed in (x['from'], x['to']) for x in edges) <= 6
    for x in edges:
        a,b,s = x['from'],x['to'],x['score']; key = tuple(sorted((a,b)))
        assert a != b and {a,b} <= set(initial) and key not in seen
        seen.add(key)
        assert math.isfinite(s) and .15 <= s <= 1
        assert math.isclose(explanation(a,b)['score'], s, abs_tol=1e-6)
    for _ in initial:
        for x in edges:
            a,b=x['from'],x['to']
            if a in connected or b in connected: connected.update((a,b))
    assert connected == set(initial)
    checked=0
    for a, links in payload['links'].items():
        assert len(links)<=10 and len({x['id'] for x in links})==len(links)
        for x in links:
            b,s=x['id'],x['score']
            assert a!=b and b in pool and math.isfinite(s) and .15<=s<=1
            assert math.isclose(explanation(a,b)['score'],s,abs_tol=1e-6)
            checked+=1
    return checked


def snapshot(payload, explanation):
    return {'schema_version':1,'seed_id':payload['seed'],
            'nodes':[dict(payload['nodes'][i], depth=payload['levels'][i]) for i in payload['initial']],
            'edges':[dict(x, explanation=explanation(x['from'],x['to'])) for x in payload['edges']],
            'scoring':{'base_weights':NEW,'base_weight':.8,'collection_weight':.2,
                       'note':'Experimental similarity, not prediction accuracy'}}


def expand(payload, visible, source, explanation):
    pool=set(payload['nodes']); visible=set(visible)
    if not visible <= pool or source not in visible or len(visible)>100:
        raise ValueError('Invalid visible movie IDs')
    added=[]; edges=[]
    for x in payload['links'][source]:
        b=x['id']
        if b in visible or len(visible)>=100: continue
        visible.add(b); added.append(payload['nodes'][b])
        edges.append({'from':source,'to':b,'score':x['score'],'explanation':explanation(source,b)})
    return {'source_id':source,'nodes':added,'edges':edges}


def self_test():
    ids=list(range(1,41)); meta={i:SimpleNamespace(title=f'Movie {i}',primary_genre='Adventure') for i in ids}
    def score(a,b): return .4 if a!=b else 1.
    def rank(a,n): return [i for i in ids if i!=a][:n]
    def ex(a,b): return explain(dict.fromkeys(NEW,.5),dict.fromkeys(NEW,True),False)
    p=build_payload(1,rank,score,meta)
    validate(p,set(ids),ex)
    s=snapshot(p,ex); assert len(s['nodes'])==18
    visible=set(p['initial']); source=p['initial'][1]
    delta=expand(p,visible,source,ex); new={x['id'] for x in delta['nodes']}
    assert not new & visible and len(new)<=10
    assert not expand(p,visible|new,source,ex)['nodes']
    assert math.isclose(explain(dict.fromkeys(NEW,1.),dict.fromkeys(NEW,True),True)['score'],1.)
    assert explain(dict.fromkeys(NEW,1.),dict.fromkeys(NEW,False),False)['score']==0
    try: expand(p,visible|{9999},source,ex)
    except ValueError: pass
    else: raise AssertionError('Invalid ID accepted')
    json.dumps(s,allow_nan=False)
    print('SYNTHETIC STAGE 5 CHECKS PASSED')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--title',action='append')
    parser.add_argument('--self-test',action='store_true')
    args=parser.parse_args()
    if args.self_test: self_test(); return
    from recommendation_engine.engine_v2 import V2RecommendationEngine
    graph,metadata=load_graph(ROOT)
    e=V2RecommendationEngine.from_project(ROOT)
    ids=[int(i) for i in e.ids]
    approved=set(graph)&set(metadata)&set(ids)
    mask=np.array([i in approved for i in ids],dtype=bool)
    collections=[collection(v) for v in e.movies.collection_id]
    cache={}
    def arrays(mid):
        if mid not in approved: raise ValueError('Movie outside validated showcase')
        if mid not in cache:
            i=e.pos[mid]; _,comp,av=e._components(i)
            same=np.array([collections[i] is not None and c==collections[i] for c in collections])
            cache[mid]=(boosted(weighted_scores(comp,av,NEW),same),comp,av,same)
        return cache[mid]
    def rank(mid,n):
        candidates=mask.copy(); candidates[e.pos[mid]]=False
        return [ids[j] for j in e._rank(arrays(mid)[0],candidates,n,.15)]
    def score(a,b): return float(arrays(a)[0][e.pos[b]])
    def explanation(a,b):
        if b not in approved: raise ValueError('Movie outside validated showcase')
        _,comp,av,same=arrays(a); j=e.pos[b]
        return explain({k:comp[k][j] for k in NEW},{k:av[k][j] for k in NEW},same[j])
    out=ROOT/'outputs/graphs';out.mkdir(parents=True,exist_ok=True)
    results=[]
    for title in args.title or ['Spider-Man','Toy Story','Finding Nemo']:
        matches=[i for i in approved if str(metadata[i].title).strip().casefold()==title.strip().casefold()]
        if len(matches)!=1:
            results.append({'query':title,'status':'SKIPPED: no unique validated match'});continue
        seed=matches[0];p=build_payload(seed,rank,score,metadata)
        checked=validate(p,approved,explanation)
        visible=set(p['initial']); expansions=0
        for source in p['initial'][1:]:
            delta=expand(p,visible,source,explanation);new={x['id'] for x in delta['nodes']}
            assert not new & visible and len(new)<=10
            assert all(x['from']==source and x['to'] in new for x in delta['edges'])
            visible.update(new);assert len(visible)<=100
            assert not expand(p,visible,source,explanation)['nodes']
            expansions+=len(new)
        file=out/f'graph_data_{seed}.json'
        file.write_text(json.dumps(snapshot(p,explanation),indent=2,allow_nan=False),encoding='utf-8')
        results.append({'query':title,'initial_nodes':len(p['initial']),'initial_edges':len(p['edges']),
                        'expansion_links_checked':checked,'new_nodes_in_test':expansions,'output':str(file),'status':'PASSED'})
    passed=bool(results) and all(r['status']=='PASSED' for r in results)
    report={'validated_candidates':len(approved),'results':results,'status':'STAGE 5 DATA CHECKS PASSED' if passed else 'STAGE 5 CHECKS INCOMPLETE',
            'limitations':['Browser expansion needs separate manual verification','Ranking relevance not independently validated','Stage 4 eligibility regression remains unresolved','No public API or frontend implemented']}
    (out/'stage5_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2)); return 0 if passed else 1

if __name__=='__main__':
    raise SystemExit(main())
