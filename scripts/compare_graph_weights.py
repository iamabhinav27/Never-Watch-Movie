"""Stage 5 relevance experiment; read-only, validated showcase titles only."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OLD = dict(plot=.35, genre=.25, keywords=.20, director=.10, cast=.10)
NEW = dict(plot=.25, genre=.20, keywords=.20, director=.20, cast=.15)


def weighted_scores(components, available, weights):
    den = sum(weights[k] * available[k] for k in weights)
    num = sum(weights[k] * components[k] * available[k] for k in weights)
    return np.clip(np.divide(num, den, out=np.zeros_like(num, dtype=float), where=den > 0), 0, 1)


def main():
    from demo_graph import load_graph
    from recommendation_engine.engine_v2 import V2RecommendationEngine
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--title', action='append', help='Repeat to compare multiple titles')
    args = p.parse_args()
    graph, metadata = load_graph(ROOT)
    e = V2RecommendationEngine.from_project(ROOT)
    mask = np.array([int(mid) in graph and int(mid) in metadata for mid in e.ids], dtype=bool)
    titles = args.title or ['Spider-Man', 'Toy Story', 'Finding Nemo', 'Inside Out', 'Dangal']
    results = []
    for title in titles:
        matches = [mid for mid in graph if str(metadata[mid].title).strip().casefold() == title.strip().casefold()]
        if len(matches) != 1:
            results.append({'query':title,'status':'no unique validated showcase match'})
            continue
        mid = matches[0]
        i = e.pos[mid]
        _, components, available = e._components(i)
        candidates = mask.copy(); candidates[i] = False
        row = {'query':title,'movie_id':mid}
        for name, weights in [('old', OLD), ('new', NEW)]:
            scores = weighted_scores(components, available, weights)
            idx = e._rank(scores, candidates, 10, .15)
            row[name] = [{'title':str(metadata[int(e.ids[j])].title), 'movie_id':int(e.ids[j]), 'score':round(float(scores[j]), 4), 'components':{k:round(float(components[k][j]),4) for k in weights}, 'shared_director':bool(components['director'][j]), 'shared_cast':sorted(e.sets['cast'][i] & e.sets['cast'][j])} for j in idx]
        row['top10_overlap'] = len({r['movie_id'] for r in row['old']} & {r['movie_id'] for r in row['new']})
        results.append(row)
    print(json.dumps({'old_weights':OLD,'new_weights':NEW,'validated_showcase_candidates':int(mask.sum()),'results':results,'note':'Exploratory ranking comparison only; no human relevance labels, model writes or graph changes.'},indent=2,ensure_ascii=True))


if __name__ == '__main__':
    main()
