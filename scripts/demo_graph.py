"""Stage 5 prototype: an induced, directed neighborhood of the validated showcase graph."""
import argparse
import hashlib
import heapq
import html
import json
import math
from pathlib import Path
import re
import webbrowser

ROOT = Path(__file__).resolve().parents[1]


def load_graph(root):
    import pandas as pd
    base = root / 'data/processed/v2'
    report = json.loads((base / 'graph/report.json').read_text(encoding='utf-8'))
    graph = json.loads((base / 'graph/neighbors_IN.json').read_text(encoding='utf-8'))
    if report.get('eligible_IN') != len(graph):
        raise ValueError('Showcase graph count differs from its report')
    if report.get('status') != 'V2 GRAPH NEIGHBOR CHECKS PASSED':
        raise ValueError('Graph validation report missing')
    csv = base / 'movies_cleaned.csv'
    expected = report.get('input_fingerprints', {}).get('movies_cleaned.csv')
    if not expected or hashlib.sha256(csv.read_bytes()).hexdigest() != expected:
        raise ValueError('Catalog fingerprint mismatch; verify showcase artifacts')
    df = pd.read_csv(csv, low_memory=False)
    if not df.movie_id.is_unique:
        raise ValueError('Duplicate catalog IDs')
    # Independently retain the previously validated conservative display policy.
    # Do not rely on a mutable runtime mask that might approve all records.
    def allowed(row):
        if str(row.adult).strip().lower() != 'false':
            return False
        try:
            cert = json.loads(row.certifications)
            if not isinstance(cert, dict) or any(not isinstance(v,list) or any(not isinstance(c,str) for c in v) for v in cert.values()):
                return False
            def ratings(country):
                return {re.sub(r'[\s/\-]', '', c.strip().upper()) for c in cert.get(country, []) if c.strip()}
            local = ratings('IN')
            if local:
                return local <= {'U','UA7+','UA13+'}
            us = ratings('US')
            checks = {'GB':{'U','PG'},'DE':{'0','6'},'FR':{'U','TP'},'AU':{'G','PG'},'NL':{'AL','6'},'IE':{'G','PG'}}
            return bool(us) and us <= {'G','PG'} and all(ratings(k) <= v for k,v in checks.items())
        except (ValueError, TypeError, AttributeError):
            return False
    metadata = {int(r.movie_id): r for r in df.itertuples(index=False) if str(r.movie_id) in graph and allowed(r)}
    clean = {}
    for key, rows in graph.items():
        src = int(key)
        if src not in metadata:
            continue
        clean[src] = []
        seen = set()
        for row in rows:
            dst, score = int(row['target_id']), float(row['score'])
            if dst == src or dst in seen or not math.isfinite(score) or not 0 < score <= 1:
                raise ValueError('Invalid graph edge')
            seen.add(dst)
            if dst in metadata:
                clean[src].append((dst, score))
    return clean, metadata


def neighborhood(graph, seed, limit=20):
    if seed not in graph or not 1 <= limit <= 20:
        raise ValueError('Invalid seed or node limit')
    selected = {seed}
    queue = []
    def push(source):
        for dst, score in graph[source]:
            if dst in graph and dst not in selected:
                heapq.heappush(queue, (-score, source, dst))
    push(seed)
    while queue and len(selected) < limit:
        _, _, dst = heapq.heappop(queue)
        if dst in selected:
            continue
        selected.add(dst)
        push(dst)
    edges = [(src, dst, score) for src in sorted(selected) for dst, score in graph[src] if dst in selected]
    return sorted(selected), edges


def render(nodes, edges, metadata, seed, output):
    from pyvis.network import Network

    net = Network(
        height='780px',
        width='100%',
        directed=True,
        bgcolor='#14181f',
        font_color='#ffffff',
        cdn_resources='in_line'
    )

    for mid in nodes:
        row = metadata[mid]
        label = str(row.title)

        net.add_node(
            mid,
            label=label,
            title=html.escape(label),
            color='#2563eb' if mid == seed else '#0f766e',
            size=30 if mid == seed else 19,
            shape='dot'
        )

    for src, dst, score in edges:
        net.add_edge(
            src,
            dst,
            title=f'Similarity: {score:.3f}',
            width=1 + 4 * score,
            arrows='to',
            color='#718096'
        )

    net.barnes_hut(
        gravity=-6500,
        central_gravity=0.2,
        spring_length=180,
        spring_strength=0.035,
        damping=0.15
    )

    output.parent.mkdir(parents=True, exist_ok=True)

    html_content = net.generate_html(notebook=False)

    Path(output).write_text(
        html_content,
        encoding="utf-8"
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--title', default='')
    p.add_argument('--id', type=int)
    p.add_argument('--no-open', action='store_true')
    args = p.parse_args()
    graph, metadata = load_graph(ROOT)
    if not graph:
        raise SystemExit('No validated showcase nodes available')
    if args.id is not None:
        seed = args.id
    else:
        title = args.title or input('Movie title: ').strip()
        if not title.strip():
            raise SystemExit('Enter a movie title')
        matches = [i for i in graph if str(metadata[i].title).casefold() == title.strip().casefold()]
        if not matches:
            raise SystemExit('No exact matching title in the validated showcase graph.')
        if len(matches) > 1:
            print('Multiple matches:', [(i, str(getattr(metadata[i], 'release_year', ''))) for i in matches])
            raise SystemExit('Run again with --id and the desired movie ID.')
        seed = matches[0]
    nodes, edges = neighborhood(graph, seed)
    output = ROOT / 'outputs/graphs/movie_network.html'
    render(nodes, edges, metadata, seed, output)
    print(json.dumps({'showcase_nodes':len(graph),'displayed_nodes':len(nodes),'directed_edges':len(edges),'non_seed_edges':sum(a != seed and b != seed for a,b,_ in edges),'output':str(output)}, indent=2))
    if not args.no_open:
        webbrowser.open(output.resolve().as_uri())


if __name__ == '__main__':
    main()
