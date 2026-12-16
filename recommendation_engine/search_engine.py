"""Full internal title index; public search applies regional eligibility."""
import json
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
import pandas as pd
try:
    from .eligibility import is_movie_eligible, ALLOWED_CERTIFICATIONS
except ImportError:
    from eligibility import is_movie_eligible, ALLOWED_CERTIFICATIONS


def normalize_title(value):
    return ' '.join(re.findall(r'[^\W_]+', unicodedata.normalize('NFKC', str(value)).casefold()))


def parse_cert(value):
    if isinstance(value, dict):
        return value
    try:
        obj = json.loads(value)
        return obj if isinstance(obj, dict) else {}
    except (ValueError, TypeError):
        return {}


class MovieSearchEngine:
    def __init__(self, movies):
        required = {'movie_id','tmdb_id','title','adult','certifications','release_year'}
        if not required <= set(movies.columns):
            raise ValueError(f'Missing columns: {required-set(movies.columns)}')
        self.movies = movies.copy().reset_index(drop=True)
        if self.movies.movie_id.isna().any() or not self.movies.movie_id.is_unique or self.movies.tmdb_id.isna().any() or not self.movies.tmdb_id.is_unique:
            raise ValueError('Missing or duplicate identifiers')
        self.movies['certifications'] = self.movies.certifications.map(parse_cert)
        self.movies['release_year'] = pd.to_numeric(self.movies.release_year, errors='coerce')
        self._rows = []
        for row in self.movies.to_dict('records'):
            aliases = {normalize_title(row[k]) for k in ('title','original_title') if k in row and pd.notna(row[k])}
            # Verified title variants tied to the film's stable TMDB identifier.
            variants = {671: ("Harry Potter and the Philosopher's Stone", "Harry Potter and the Sorcerer's Stone"), 20453: ("3 Idiots", "Three Idiots")}
            aliases.update(normalize_title(t) for t in variants.get(int(row['tmdb_id']), ()))
            aliases.discard('')
            self._rows.append((row, aliases))

    @classmethod
    def from_csv(cls, path):
        return cls(pd.read_csv(path, low_memory=False))

    @property
    def indexed_count(self):
        return len(self._rows)

    def search(self, query, year=None, top_k=10, region='IN', fuzzy=True):
        if not isinstance(query,str) or not normalize_title(query):
            raise ValueError('Enter a nonempty movie title')
        if not isinstance(top_k,int) or not 1 <= top_k <= 100:
            raise ValueError('top_k must be 1–100')
        region = region.strip().upper()
        if region not in ALLOWED_CERTIFICATIONS:
            raise ValueError('Unsupported region')
        suffix = re.fullmatch(r'(.*?)\s*\((\d{4})\)\s*',query)
        if suffix:
            parsed_year = int(suffix[2])
            if year is not None and year != parsed_year:
                raise ValueError('Conflicting years')
            query, year = suffix[1], parsed_year
        q = normalize_title(query)
        if not q:
            raise ValueError('Enter a movie title')
        if year is not None and (not isinstance(year,int) or not 1800 <= year <= 2200):
            raise ValueError('Invalid year')
        direct, approximate = [], []
        for row, aliases in self._rows:
            if year is not None and row['release_year'] != year:
                continue
            if q in aliases:
                direct.append((0,1.,row,'exact'))
            elif any(q in a for a in aliases):
                direct.append((1,1.,row,'partial'))
            elif fuzzy and len(q)>=4 and aliases:
                score=max(SequenceMatcher(None,q,a,autojunk=False).ratio() for a in aliases)
                if score>=.80:
                    approximate.append((2,score,row,'fuzzy'))
        exact = [item for item in direct if item[0] == 0]
        matches = exact if exact else (direct if direct else approximate)
        matches.sort(key=lambda x:(x[0],-x[1],str(x[2]['title']).casefold(),int(x[2]['movie_id'])))
        visible=[]
        for _,score,row,kind in matches:
            if not is_movie_eligible(row,region):
                continue
            visible.append({'movie_id':int(row['movie_id']),'title':row['title'],'release_year':int(row['release_year']) if pd.notna(row['release_year']) else None,'match_type':kind,'text_similarity':round(score,4)})
        status = 'ok' if visible else ('unavailable_under_policy' if matches else 'not_found')
        return {'status':status,'results':visible[:top_k]}


def self_test():
    rows=[dict(movie_id=i,tmdb_id=i,title=t,release_year=y,adult=False,certifications=c) for i,t,y,c in [(1,'Sample Adventure',2000,{'IN':['U']}),(2,'Sample Adventure',2010,{'IN':['U']}),(3,'Hidden Example',2000,{}),(4,'Another Story',2001,{'IN':['A']})]]
    engine=MovieSearchEngine(pd.DataFrame(rows))
    assert engine.indexed_count==4
    assert len(engine.search('SAMPLE ADVENTURE')['results'])==2
    assert engine.search('Sample Adventure (2010)')['results'][0]['movie_id']==2
    assert engine.search('sample adventur')['results']
    assert engine.search('sampl adventre')['results'][0]['match_type']=='fuzzy'
    assert engine.search('Hidden Example')=={'status':'unavailable_under_policy','results':[]}
    assert engine.search('Another Story')['results']==[]
    assert engine.search('zzzzzz')['status']=='not_found'
    print('ALL SYNTHETIC SEARCH TESTS PASSED')


if __name__=='__main__':
    self_test()
    root=Path(__file__).resolve().parents[1]
    engine=MovieSearchEngine.from_csv(root/'data/processed/movies_cleaned.csv')
    print('Indexed movies:',engine.indexed_count)
    assert engine.indexed_count==4976
    for query in ['Star Wars','Star Wras','zzzzzzzzzzzz']:
        result=engine.search(query)
        print(query,':',result['status'],'| visible results:',len(result['results']))
    print('LOCAL SEARCH SMOKE TEST PASSED')
