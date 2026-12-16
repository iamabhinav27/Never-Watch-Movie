"""Stage 5: bounded, expandable HTML graph using validated showcase candidates."""
import argparse
import html
import json
from pathlib import Path
import sys
import webbrowser
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from demo_graph import load_graph
from compare_graph_weights import weighted_scores, NEW
from graph_v3 import collection, boosted, sparse_edges


def build_payload(seed, rank, score, metadata, limit=60):
    initial = [seed] + rank(seed, 19)
    pool = dict.fromkeys(initial)
    # Bounded offline expansion pool; favor neighbors of every initial node.
    queues = [rank(mid, 12) for mid in initial]
    for depth in range(12):
        for q in queues:
            if depth < len(q) and len(pool) < limit:
                pool[q[depth]] = None
    links = {}
    for mid in pool:
        links[mid] = [{'id': b, 'score': score(mid, b)} for b in rank(mid, 20) if b in pool][:5]
    parents = {mid: seed for mid in initial[1:]}
    scores = {a: {b: score(a,b) for b in initial} for a in initial}
    edges = sparse_edges(initial, seed, scores, parents)
    return {'seed': seed, 'initial': initial,
            'nodes': {mid: {'id': mid, 'label': str(metadata[mid].title)} for mid in pool},
            'links': links, 'edges': [{'from': a, 'to': b, 'score': s} for (a,b),s in edges.items()]}


def render(payload, output):
    from pyvis.network import Network
    net = Network(height='780px', width='100%', directed=False, bgcolor='#14181f', font_color='#ffffff', cdn_resources='in_line')
    for mid in payload['initial']:
        label = payload['nodes'][mid]['label']
        net.add_node(mid, label=label, title=html.escape(label), shape='dot', size=28 if mid==payload['seed'] else 19, color='#2563eb' if mid==payload['seed'] else '#0f766e', font={'size':18})
    for edge in payload['edges']:
        a,b,s = edge['from'],edge['to'],edge['score']
        net.add_edge(a,b,id=f'{min(a,b)}:{max(a,b)}',title=f'Experimental similarity: {s:.3f}',width=1+3*s,smooth=False)
    net.barnes_hut(gravity=-9000, central_gravity=.12, spring_length=230, spring_strength=.025, damping=.25)
    encoded = json.dumps(payload, ensure_ascii=True, allow_nan=False).replace('<', r'\u003c').replace('>', r'\u003e').replace('&', r'\u0026')
    script = '''<script>
(function(){
const data = PAYLOAD;
const status = document.createElement('div');
status.style.cssText='background:#14181f;color:white;padding:12px;font:16px Arial';
const reset = document.createElement('button'); reset.textContent='Reset graph';
const message = document.createElement('span'); message.style.marginLeft='14px';
status.append(reset,message); document.getElementById('mynetwork').before(status);
function update(note){message.textContent=`${nodes.length} movies · ${edges.length} connections | ${note}`;}
function addEdge(a,b,s){const id=`${Math.min(a,b)}:${Math.max(a,b)}`;if(a!==b && !edges.get(id)) edges.add({id,from:a,to:b,title:`Experimental similarity: ${s.toFixed(3)}`,width:1+3*s,smooth:false});}
network.on('doubleClick', function(event){
 if(event.nodes.length!==1)return;
 const a=event.nodes[0]; let added=0;
 for(const link of data.links[a]||[]){
  const b=link.id;
  if(!nodes.get(b)){if(nodes.length>=60)continue; const m=data.nodes[b]; nodes.add({id:b,label:m.label,shape:'dot',size:19,color:'#0f766e',font:{size:18}});added++;}
  addEdge(a,b,link.score);
 }
 update(added?`Added ${added} movies`:'No additional movies in this offline neighborhood');
});
reset.onclick=()=>{edges.clear();nodes.clear();for(const id of data.initial){nodes.add({id,label:data.nodes[id].label,shape:'dot',size:id===data.seed?28:19,color:id===data.seed?'#2563eb':'#0f766e',font:{size:18}});}for(const e of data.edges)addEdge(e.from,e.to,e.score);network.fit();update('Double-click a movie to expand');};
update('Double-click a movie to expand');
})();
</script>'''.replace('PAYLOAD',encoded)
    page = net.generate_html(notebook=False)
    if '</body>' not in page: raise ValueError('Unexpected Pyvis template')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page.replace('</body>',script+'\n</body>',1),encoding='utf-8')


def main():
    from recommendation_engine.engine_v2 import V2RecommendationEngine
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--title',default='Spider-Man');p.add_argument('--no-open',action='store_true')
    args=p.parse_args()
    graph, metadata=load_graph(ROOT)
    e=V2RecommendationEngine.from_project(ROOT)
    ids=[int(i) for i in e.ids]
    mask=np.array([i in graph and i in metadata for i in ids],dtype=bool)
    collections=[collection(v) for v in e.movies.collection_id]
    matches=[i for i in graph if i in metadata and str(metadata[i].title).strip().casefold()==args.title.strip().casefold()]
    if len(matches)!=1: raise SystemExit('No unique validated showcase title')
    cache={}
    def scores(mid):
        if mid not in cache:
            i=e.pos[mid]; _,comp,avail=e._components(i)
            same=np.array([collections[i] is not None and c==collections[i] for c in collections])
            cache[mid]=boosted(weighted_scores(comp,avail,NEW),same)
        return cache[mid]
    def rank(mid,n):
        candidates=mask.copy();candidates[e.pos[mid]]=False
        return [ids[j] for j in e._rank(scores(mid),candidates,n,.15)]
    def score(a,b):return float(scores(a)[e.pos[b]])
    payload=build_payload(matches[0],rank,score,metadata)
    out=ROOT/'outputs/graphs'/f'expandable_{matches[0]}.html'
    render(payload,out)
    print(json.dumps({'initial_nodes':len(payload['initial']),'initial_edges':len(payload['edges']),'non_seed_edges':sum(matches[0] not in (x['from'],x['to']) for x in payload['edges']),'offline_pool':len(payload['nodes']),'output':str(out)},indent=2))
    if not args.no_open:webbrowser.open(out.resolve().as_uri())

if __name__=='__main__':main()
