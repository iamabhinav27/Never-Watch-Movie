import json, sys
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from recommendation_engine.eligibility import is_movie_eligible, get_certificates
from recommendation_engine.search_engine import MovieSearchEngine, normalize_title

def main():
    df=pd.read_csv(ROOT/'data/processed/v2/movies_cleaned.csv',low_memory=False)
    engine=MovieSearchEngine(df)
    titles=['Inception','Interstellar','The Dark Knight','Avatar','Iron Man','The Avengers',"Harry Potter and the Sorcerer's Stone",'Jurassic Park','The Martian','3 Idiots']
    report=[]
    for title in titles:
        matches=[row for row,aliases in engine._rows if normalize_title(title) in aliases]
        result=engine.search(title,fuzzy=False)
        report.append({'query':title,'search_status':result['status'],'exact_records':[{'tmdb_id':int(r['tmdb_id']),'year':int(r['release_year']) if pd.notna(r['release_year']) else None,'adult':str(r['adult']),'certifications':{k:sorted(get_certificates(r['certifications'],k)) for k in ('IN','US','GB','DE','FR','AU','NL','IE')},'eligible':bool(is_movie_eligible(r,'IN'))} for r in matches]})
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()
