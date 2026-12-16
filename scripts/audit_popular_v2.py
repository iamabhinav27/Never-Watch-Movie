"""Read-only catalog audit; run from project root. No model loading."""
import sys,json
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from recommendation_engine.search_engine import MovieSearchEngine, normalize_title
from recommendation_engine.eligibility import is_movie_eligible
TITLES=['Inception','Interstellar','The Dark Knight','Avatar','Iron Man','The Avengers','Harry Potter and the Sorcerer\'s Stone','Spider-Man','Jurassic Park','The Martian','Finding Nemo','Toy Story','Cars','Inside Out','3 Idiots','Dangal']
def audit(df):
    engine=MovieSearchEngine(df)
    aliases=[{normalize_title(r[k]) for k in ('title','original_title') if k in r and pd.notna(r[k])} for r in df.to_dict('records')]
    results=[]
    for title in TITLES:
        matches=df.loc[[normalize_title(title) in a for a in aliases]]
        eligible=matches[matches.apply(lambda r:is_movie_eligible(r,'IN'),axis=1).astype(bool)] if len(matches) else matches
        search=engine.search(title,region='IN',fuzzy=False)
        found=bool(set(eligible.movie_id)&{r['movie_id'] for r in search['results']})
        status='missing_exact_title' if matches.empty else 'classification_review_needed' if eligible.empty else 'pass' if found else 'search_error'
        results.append(dict(query=title,exact_records=len(matches),eligible_records=len(eligible),search_status=search['status'],audit_status=status))
    return dict(catalog=len(df),benchmark_size=len(TITLES),passed=sum(r['audit_status']=='pass' for r in results),results=results)
if __name__=='__main__':
    report=audit(pd.read_csv(ROOT/'data/processed/v2/movies_cleaned.csv',low_memory=False))
    print(json.dumps(report,indent=2))
