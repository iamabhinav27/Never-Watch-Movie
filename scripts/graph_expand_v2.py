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
from graph_v3 import collection, boosted


COLORS = {'action':'#ef4444','adventure':'#14b8a6','science fiction':'#8b5cf6',
          'comedy':'#eab308','drama':'#f97316','animation':'#ec4899',
          'fantasy':'#06b6d4','mystery':'#64748b','family':'#22c55e',
          'romance':'#db2777','thriller':'#a855f7'}


def build_payload(seed, rank, score, metadata, limit=100):
    # A breadth-first branching backbone, with only six seed edges.
    initial = [seed]
    parents = {}
    levels = {seed: 0}
    frontier = [seed]
    for depth in range(1, 4):
        following = []
        for parent in frontier:
            added = 0
            for child in rank(parent, 30):
                if len(initial) >= 18 or added >= (6 if depth == 1 else 2):
                    break
                if child in levels or child not in metadata:
                    continue
                if score(parent, child) < .15 or score(seed, child) < .15:
                    continue
                initial.append(child)
                parents[child] = parent
                levels[child] = depth
                following.append(child)
                added += 1
        frontier = following
        if not frontier or len(initial) >= 18:
            break
    edges = {}
    def add(a, b):
        edges[tuple(sorted((a,b)))] = score(a,b)
    for child, parent in parents.items():
        add(parent, child)
    # Strong cross-links only, never extra links to the seed.
    extras = sorted(((score(a,b), a,b) for i,a in enumerate(initial[1:])
                     for b in initial[i+2:] if tuple(sorted((a,b))) not in edges), reverse=True)
    extra_degree = dict.fromkeys(initial, 0)
    for value,a,b in extras:
        if value < .25 or len(edges) >= len(initial)-1+5:
            break
        if extra_degree[a] < 2 and extra_degree[b] < 2:
            add(a,b); extra_degree[a]+=1; extra_degree[b]+=1
    # Bounded offline pool, expanded fairly across initial branches.
    pool = dict.fromkeys(initial)
    queues = [rank(mid, 30) for mid in initial]
    for depth in range(30):
        for q in queues:
            if depth < len(q) and len(pool) < limit and q[depth] in metadata:
                pool[q[depth]] = None
    links = {mid: [{'id': b, 'score': score(mid,b)} for b in rank(mid,30)
                   if b in pool and b != seed and mid != seed][:10] for mid in pool}
    nodes = {}
    for mid in pool:
        genre = str(getattr(metadata[mid], 'primary_genre', 'Unknown'))
        nodes[mid] = {'id':mid, 'label':str(metadata[mid].title), 'genre':genre,
                      'color':'#2563eb' if mid == seed else COLORS.get(genre.casefold(), '#94a3b8')}
    return {'seed':seed, 'initial':initial, 'nodes':nodes, 'links':links,
            'levels':levels, 'edges':[{'from':a,'to':b,'score':v} for (a,b),v in edges.items()]}


def render(payload, output):
    from pyvis.network import Network
    net = Network(height='780px', width='100%', directed=False, bgcolor='#14181f', font_color='#ffffff', cdn_resources='in_line')
    for mid in payload['initial']:
        label = payload['nodes'][mid]['label']
        net.add_node(mid, label=label, title=html.escape(label), shape='dot', size=28 if mid==payload['seed'] else 19, color=payload['nodes'][mid]['color'], font={'size':18})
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
status.append(reset,message); const legend=document.createElement('div'); legend.style.marginTop='8px'; for(const [genre,color] of Object.entries({Action:'#ef4444',Adventure:'#14b8a6','Science Fiction':'#8b5cf6',Comedy:'#eab308',Drama:'#f97316',Animation:'#ec4899',Fantasy:'#06b6d4',Mystery:'#64748b',Family:'#22c55e',Romance:'#db2777',Thriller:'#a855f7',Other:'#94a3b8'})){const item=document.createElement('span');item.style.cssText='margin-right:12px;color:'+color;item.textContent='● '+genre;legend.append(item);}status.append(legend); document.getElementById('mynetwork').before(status);
function update(note){message.textContent=`${nodes.length} movies · ${edges.length} connections | ${note}`;}
function addEdge(a,b,s){const id=`${Math.min(a,b)}:${Math.max(a,b)}`;if(a!==b && !edges.get(id)) edges.add({id,from:a,to:b,title:`Experimental similarity: ${s.toFixed(3)}`,width:1+3*s,smooth:false});}
network.on('doubleClick', function(event){
 if(event.nodes.length!==1)return;
 const a=event.nodes[0]; let added=0; if(a===data.seed){update('Expand a branch movie to keep the seed uncluttered');return;}
 for(const link of data.links[a]||[]){
  const b=link.id;
  if(!nodes.get(b)){if(nodes.length>=100)continue; const m=data.nodes[b]; nodes.add({id:b,label:m.label,shape:'dot',size:19,color:m.color,font:{size:18}});added++;addEdge(a,b,link.score);}
 }
 update(added?`Added ${added} movies`:'No additional movies in this offline neighborhood');
});
reset.onclick=()=>{edges.clear();nodes.clear();for(const id of data.initial){nodes.add({id,label:data.nodes[id].label,shape:'dot',size:id===data.seed?28:19,color:data.nodes[id].color,font:{size:18}});}for(const e of data.edges)addEdge(e.from,e.to,e.score);network.fit();update('Double-click a movie to expand');};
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
    out=ROOT/'outputs/graphs'/f'multilevel_{matches[0]}.html'
    render(payload,out)
    print(json.dumps({'initial_nodes':len(payload['initial']),'initial_edges':len(payload['edges']),'non_seed_edges':sum(matches[0] not in (x['from'],x['to']) for x in payload['edges']),'seed_degree':sum(matches[0] in (x['from'],x['to']) for x in payload['edges']),'levels':{d:sum(v==d for v in payload['levels'].values()) for d in range(4)},'offline_pool':len(payload['nodes']),'output':str(out)},indent=2))
    if not args.no_open:webbrowser.open(out.resolve().as_uri())

if __name__=='__main__':main()
