"""Read-only graph ranking experiment and sparse interactive preview."""
import argparse
import html
import json
from pathlib import Path
import sys
import webbrowser
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from demo_graph import load_graph
from compare_graph_weights import weighted_scores, OLD, NEW


def collection(value):
    try:
        number = float(value)
        return int(number) if np.isfinite(number) and number > 0 and number.is_integer() else None
    except (TypeError, ValueError, OverflowError):
        return None


def boosted(base, same):
    return np.clip(.8 * base + .2 * same, 0, 1)


def sparse_edges(nodes, seed, scores, parents):
    edges = {}
    def add(a, b):
        key = tuple(sorted((a, b)))
        if a != b:
            edges[key] = max(float(scores[a][b]), float(scores[b][a]))
    for child, parent in parents.items():
        add(parent, child)
    for a in nodes:
        candidates = sorted((b for b in nodes if b != a), key=lambda b: (-scores[a][b], b))
        for b in candidates[:2]:
            if scores[a][b] >= .20:
                add(a, b)
    return edges


def main():
    from recommendation_engine.engine_v2 import V2RecommendationEngine
    from pyvis.network import Network
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--title', action='append')
    p.add_argument('--no-open', action='store_true')
    args = p.parse_args()
    graph, metadata = load_graph(ROOT)
    e = V2RecommendationEngine.from_project(ROOT)
    if 'collection_id' not in e.movies.columns:
        raise ValueError('collection_id missing; cannot test collection bonus')
    ids = [int(i) for i in e.ids]
    mask = np.array([i in graph and i in metadata for i in ids])
    collections = [collection(v) for v in e.movies.collection_id]
    cache = {}
    def ranking(mid):
        if mid not in cache:
            i = e.pos[mid]
            _, comp, avail = e._components(i)
            old = weighted_scores(comp, avail, OLD)
            new = weighted_scores(comp, avail, NEW)
            same = np.array([collections[i] is not None and c == collections[i] for c in collections])
            cache[mid] = (old, new, boosted(new, same), same)
        return cache[mid]
    def top(mid, scores, n=10):
        candidates = mask.copy(); candidates[e.pos[mid]] = False
        return [ids[j] for j in e._rank(scores, candidates, n, .15)]
    results = []
    for title in args.title or ['Spider-Man', 'Toy Story', 'Finding Nemo', 'Inside Out', 'Dangal']:
        matches = [i for i in graph if str(metadata[i].title).casefold().strip() == title.casefold().strip()]
        if len(matches) != 1:
            results.append({'query': title, 'status': 'no unique validated showcase match'}); continue
        seed = matches[0]
        old, new, combined, same = ranking(seed)
        def rows(scores):
            return [{'title': str(metadata[mid].title), 'score': round(float(scores[e.pos[mid]]), 4), 'same_collection': bool(same[e.pos[mid]])} for mid in top(seed, scores)]
        nodes = [seed]; parents = {}
        # Anchor all selected nodes to the seed; allow multi-hop only with seed relevance.
        for mid in top(seed, combined, 10):
            nodes.append(mid); parents[mid] = seed
        while len(nodes) < 20:
            choices = []
            for a in nodes:
                values = ranking(a)[2]
                for b in top(a, values, 20):
                    if b not in nodes and combined[e.pos[b]] >= .15:
                        choices.append((.65 * combined[e.pos[b]] + .35 * values[e.pos[b]], a, b))
            if not choices: break
            _, a, b = max(choices); nodes.append(b); parents[b] = a
        scores = {a: {b: float(ranking(a)[2][e.pos[b]]) for b in nodes} for a in nodes}
        edges = sparse_edges(nodes, seed, scores, parents)
        net = Network(height='800px', width='100%', directed=False, bgcolor='#14181f', font_color='#ffffff', cdn_resources='in_line')
        for mid in nodes:
            row = metadata[mid]; label = str(row.title)
            net.add_node(mid, label=label, title=html.escape(label), shape='dot', size=30 if mid==seed else 22, color='#2563eb' if mid==seed else '#0f766e', font={'size':18, 'face':'Arial'})
        for (a,b), score in edges.items():
            net.add_edge(a,b, title=f'Experimental similarity: {score:.3f}', width=1+3*score, color='#718096', smooth=False)
        net.barnes_hut(gravity=-9000, central_gravity=.12, spring_length=230, spring_strength=.025, damping=.25)
        out = ROOT / 'outputs/graphs' / f'experimental_{seed}.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(net.generate_html(notebook=False), encoding='utf-8')
        results.append({'query':title,'old':rows(old),'new':rows(new),'collection_aware':rows(combined),'nodes':len(nodes),'edges':len(edges),'non_seed_edges':sum(seed not in pair for pair in edges),'output':str(out)})
        if not args.no_open: webbrowser.open(out.resolve().as_uri())
    print(json.dumps({'collection_bonus_weight':.2,'validated_candidates':int(mask.sum()),'results':results,'note':'Experimental scores, not accuracy; no model or original graph writes.'},indent=2,ensure_ascii=True))

if __name__ == '__main__':
    main()
