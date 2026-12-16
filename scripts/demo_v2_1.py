"""Read-only V2 CLI. Run from project root: python scripts/demo_v2.py."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from recommendation_engine.engine import UserPreferences
from recommendation_engine.engine_v2 import V2RecommendationEngine
from recommendation_engine.eligibility import is_movie_eligible

REGION = 'IN'
DATA = ROOT / 'data' / 'processed' / 'v2'
MENU = '''
1. Search movies
2. Popular movies
3. Genre recommendations
4. Questionnaire (with explanations)
5. Similar movies
6. Historical user hybrid recommendations
7. Graph neighbors
8. Explain similarity
9. Saved evaluation metrics
10. System health
0. Exit'''

def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))

def eligible(e, mid):
    i = e.pos.get(mid)
    return i is not None and is_movie_eligible(e.movies.iloc[i].to_dict(), REGION)

def display(e, rows):
    visible = [r for r in rows if eligible(e, int(r['movie_id']))]
    if not visible:
        print('No suitable matching results.'); return
    for r in visible:
        score = f" | score {r['score']:.3f}" if 'score' in r else ''
        print(f"{r['movie_id']}: {r['title']}{score}")
        if 'contributions' in r:
            print('  Contributions:', ', '.join(f"{k}={v['contribution']:.3f}" for k,v in r['contributions'].items()))

def show_search(e, result):
    if result["status"] == "not_found":
        print("No matching title found. Try another spelling or title.")
    elif result["status"] == "unavailable_under_policy":
        print("Matching results are not currently available for this audience.")
    else:
        display(e, result["results"])

def select_movie(e):
    result = e.search(input('Movie title: ').strip(), region=REGION)
    rows = result['results']; show_search(e, result)
    if not rows: return None
    mid = int(input('Choose a displayed movie ID: '))
    if mid not in {r['movie_id'] for r in rows} or not eligible(e, mid):
        raise ValueError('Select an available movie from the results.')
    return mid

def choices(prompt):
    return [x.strip() for x in input(prompt).split(',') if x.strip()]

def graph_rows(e, source, graph):
    if not eligible(e, source): return []
    out=[]
    for edge in graph.get(str(source), [])[:20]:
        mid=int(edge['target_id']); score=float(edge['score'])
        if mid != source and eligible(e, mid) and .15 <= score <= 1:
            out.append({'movie_id':mid,'title':str(e.movies.iloc[e.pos[mid]].title),'score':score})
    return out

def run(e):
    graph=read_json(DATA/'graph/neighbors_IN.json')
    print('NEVER WATCH MOVIE | V2 terminal demonstration')
    print(f'Internal catalog: {e.n} | Eligible IN: {sum(e._mask(REGION))}')
    print('Scores are ranking scores, not accuracy or probability.')
    while True:
        try:
            print(MENU); c=input('Choice: ').strip()
            if c=='0': return
            if c=='1':
                r=e.search(input('Title: ').strip(),region=REGION); show_search(e,r)
            elif c=='2': display(e,e.popular(region=REGION))
            elif c=='3':
                print('Genres:', ', '.join(sorted(e.options['genres'])))
                display(e,e.by_genre(choices('Genres (comma-separated): '),region=REGION))
            elif c=='4':
                print('Genres:', ', '.join(sorted(e.options['genres'])))
                g=choices('Genres (optional): ')
                print('Moods:', ', '.join(sorted(e.options['moods'])))
                m=choices('Moods (optional): ')
                s=input('Storyline (optional): ').strip() or None
                t=input('Maximum runtime in minutes (optional): ').strip()
                lang=choices('Language codes (optional): ')
                fav=select_movie(e) if input('Add a favorite movie? (y/n): ').lower()=='y' else None
                p=UserPreferences(genres=g,moods=m,storyline=s,max_runtime=int(t) if t else None,languages=lang,favorite_movie_id=fav)
                display(e,e.questionnaire(p,region=REGION))
            elif c=='5':
                mid=select_movie(e)
                if mid is not None:
                    for method in ('tfidf','weighted_tfidf','semantic_only','semantic_weighted'):
                        print('\n'+method); display(e,e.similar(mid,region=REGION,method=method))
            elif c=='6':
                print('Historical MovieLens demonstration ID, not a real application account.')
                uid=int(input('Historical user ID (1–610): ')); r=e.personalized(uid,region=REGION)
                print('Method:',r['method']); display(e,r['results'])
            elif c=='7':
                mid=select_movie(e)
                if mid is not None: display(e,graph_rows(e,mid,graph))
            elif c=='8':
                a=select_movie(e)
                if a is not None:
                    b=select_movie(e)
                    if b is not None: print(json.dumps(e.explain_similarity(a,b,region=REGION),indent=2))
            elif c=='9':
                r=read_json(DATA/'evaluation/v2_regression.json')
                print('Offline regression metrics on reused V1 test split; not user-facing accuracy.')
                print(json.dumps(r['selected_test_metrics'],indent=2))
            elif c=='10':
                r=read_json(DATA/'evaluation/v2_regression.json')
                g=read_json(DATA/'graph/report.json')
                print('Saved regression:',r['status'])
                print('Saved graph:',g['status'], '| eligible edges:',g['eligible_edges'])
                print('Embedding provenance:',e.provenance)
                print('Saved reports are not a fresh security or relevance assessment.')
            else: print('Choose 0–10.')
        except (ValueError, KeyError, OSError, RuntimeError) as exc:
            print('Operation could not complete:',type(exc).__name__, '- check input and local artifacts.')
        except (EOFError, KeyboardInterrupt):
            print('\nExiting.'); return

def main():
    try: run(V2RecommendationEngine.from_project(ROOT))
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print('Startup failed:',type(exc).__name__, '- run check_v2_engine.py and verify graph files.')
        return 1
    return 0

if __name__=='__main__': sys.exit(main())
