"""Runtime integration. All catalog rows are indexed; public outputs are eligibility-filtered."""
import os
from pathlib import Path
from dataclasses import dataclass, field
from collections import Counter, OrderedDict
from threading import Lock
from time import monotonic
import hashlib
import json
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, load_npz
from sklearn.preprocessing import normalize
from .eligibility import is_movie_eligible, ALLOWED_CERTIFICATIONS
from .search_engine import MovieSearchEngine

SIMILARITY_WEIGHTS = dict(plot=.35, genre=.25, keywords=.20, director=.10, cast=.10)
QUESTIONNAIRE_WEIGHTS = dict(genre=.30, storyline=.25, mood=.20, quality=.15, favorite_movie=.10)
SEMANTIC_MODEL = 'sentence-transformers/all-MiniLM-L6-v2'
HYBRID_ALPHA = .25
QUESTIONNAIRE_RELEVANCE_FLOOR = .15
QUESTIONNAIRE_COMPONENT_FLOOR = .10
MOODS = {'feel-good':'A cheerful uplifting heartwarming story','thought-provoking':'An intellectually stimulating story about complex ideas','exciting':'An energetic adventure and discovery','emotional':'A moving story about relationships','suspenseful':'A mysterious story with unexpected discoveries','inspirational':'A story about perseverance','relaxing':'A gentle lighthearted comforting story'}

def normset(x):
    return {v.strip().casefold() for v in x if isinstance(v,str) and v.strip()}

def jaccard(a,b):
    return len(a&b)/len(a|b) if a and b else 0.

def decode(x, typ):
    if isinstance(x,typ): return x
    if pd.isna(x): return typ()
    result=json.loads(x)
    if not isinstance(result,typ): raise ValueError('Invalid structured metadata')
    return result

@dataclass
class UserPreferences:
    genres:list = field(default_factory=list)
    moods:list = field(default_factory=list)
    storyline:str|None = None
    min_runtime:int|None = None
    max_runtime:int|None = None
    min_year:int|None = None
    max_year:int|None = None
    languages:list = field(default_factory=list)
    min_rating:float|None = None
    favorite_movie_id:int|None = None

class RecommendationEngine:
    def __init__(self, movies, embeddings, train, tfidf=None, plot_tfidf=None, encoder=None):
        self.movies=movies.copy().reset_index(drop=True)
        for col in ('genres','keywords','directors','cast','mood_signals'):
            self.movies[col]=self.movies[col].map(lambda x:decode(x,list))
        self.movies['certifications']=self.movies.certifications.map(lambda x:decode(x,dict))
        self.search_index=MovieSearchEngine(self.movies)
        self.ids=self.movies.movie_id.to_numpy(dtype=int)
        self.pos={int(v):i for i,v in enumerate(self.ids)}
        self.n=len(self.ids)
        e=np.asarray(embeddings,dtype=np.float32)
        if e.shape!=(self.n,384) or not np.isfinite(e).all() or not np.allclose(np.linalg.norm(e,axis=1),1,atol=1e-4): raise ValueError('Invalid embedding matrix')
        self.e=normalize(e)
        self.plot_available=self.movies.overview.fillna('').astype(str).str.strip().ne('').to_numpy()
        self.sets={k:[normset(x) for x in self.movies[c]] for k,c in [('genre','genres'),('keywords','keywords'),('director','directors'),('cast','cast')]}
        counts=Counter(k for row in self.sets['keywords'] for k in row)
        self.idf={k:float(np.log((self.n+1)/(v+1))+1) for k,v in counts.items()}
        self.quality=self.movies.weighted_rating.fillna(0).clip(0,10).to_numpy()/10
        self.train=train.copy()
        if not self.train.movie_id.isin(self.ids).all() or self.train.duplicated(['user_id','movie_id']).any() or not self.train.rating.between(.5,5).all(): raise ValueError('Invalid training interactions')
        users={u:i for i,u in enumerate(sorted(self.train.user_id.unique()))}
        positive=self.train[self.train.rating>=4]
        x=csr_matrix((np.ones(len(positive),dtype=np.float32),(positive.user_id.map(users),positive.movie_id.map(self.pos))),shape=(len(users),self.n))
        self.item=normalize(x.T.tocsr(),norm='l2')
        self.pop=np.asarray(x.sum(axis=0)).ravel()
        self.histories={u:g for u,g in self.train.groupby('user_id')}
        self.tfidf=tfidf; self.plot_tfidf=plot_tfidf
        for matrix in (tfidf,plot_tfidf):
            if matrix is not None and (matrix.shape[0]!=self.n or not np.isfinite(matrix.data).all()): raise ValueError('Invalid TF-IDF matrix')
        self.encoder=encoder
        # Keep only bounded, short-lived vectors, never full recommendation results.
        self._query_cache = OrderedDict()
        self._query_lock = Lock()
        self._query_hits = 0
        self._query_misses = 0
        self._eligible={r:np.array([is_movie_eligible(row,r) for row in self.movies.to_dict('records')],dtype=bool) for r in ALLOWED_CERTIFICATIONS}
        self.options={k:normset(self.movies[c].explode().dropna().tolist()) for k,c in [('genres','genres'),('moods','mood_signals'),('languages','original_language')]}
        self.provenance='in-memory inputs; not verified against source files'

    @classmethod
    def from_project(cls, root):
        p=Path(root)/'data'/'processed'; m=p/'models'
        movies=pd.read_csv(p/'movies_cleaned.csv',low_memory=False)
        index=pd.read_csv(m/'movie_index.csv')
        if movies.movie_id.tolist()!=index.movie_id.tolist(): raise ValueError('Movie index mismatch')
        cfg=json.loads((m/'semantic_config.json').read_text(encoding='utf-8'))
        if cfg.get('model_name')!=SEMANTIC_MODEL or cfg.get('movie_count')!=len(movies) or cfg.get('embedding_dimension')!=384: raise ValueError('Semantic configuration mismatch')
        plots=movies.overview.fillna('').astype(str).str.strip().tolist()
        digest=hashlib.sha256(json.dumps(plots,ensure_ascii=False).encode()).hexdigest()
        recorded=cfg.get('plot_sha256')
        if recorded and recorded!=digest: raise ValueError('Plot fingerprint mismatch; do not use stale embeddings')
        obj=cls(movies,np.load(m/'plot_embeddings.npy',allow_pickle=False),pd.read_csv(p/'ratings_train.csv'),load_npz(m/'tfidf_matrix.npz'),load_npz(m/'plot_tfidf_matrix.npz'))
        obj.provenance='plot fingerprint matches' if recorded else 'legacy artifacts: IDs, shape and model checked; plot fingerprint unavailable'
        return obj

    def _mask(self,region):
        region=region.strip().upper()
        if region not in self._eligible: raise ValueError('Unsupported region')
        return self._eligible[region].copy()

    def _source(self,mid,region):
        if mid not in self.pos or not self._mask(region)[self.pos[mid]]: raise ValueError('Movie unavailable under policy')
        return self.pos[mid]

    def search(self,query,year=None,top_k=10,region='IN'):
        return self.search_index.search(query,year=year,top_k=top_k,region=region)

    def _rank(self,score,mask,k,threshold=0.,tie=None):
        if type(k) is not int or not 1<=k<=100 or not 0<=threshold<=1: raise ValueError('Invalid ranking parameters')
        score=np.asarray(score); idx=np.flatnonzero(mask & np.isfinite(score) & (score>0) & (score>=threshold))
        tie=self.quality if tie is None else tie
        return idx[np.lexsort((self.ids[idx],-tie[idx],-score[idx]))[:k]]

    def _records(self,idx,score):
        return [{'movie_id':int(self.ids[i]),'title':str(self.movies.iloc[i].title),'score':float(score[i])} for i in idx]

    def popular(self,top_k=10,region='IN',min_votes=100):
        mask=self._mask(region)&(self.movies.vote_count.to_numpy()>=min_votes)
        return self._records(self._rank(self.quality,mask,top_k,tie=self.movies.vote_count.fillna(0).to_numpy()),self.quality)

    def by_genre(self,genres,top_k=10,region='IN'):
        if not isinstance(genres,list) or not genres or not normset(genres)<=self.options['genres']: raise ValueError('Invalid genres')
        g=np.array([jaccard(normset(genres),x) for x in self.sets['genre']])
        score=.7*g+.3*self.quality
        return self._records(self._rank(score,self._mask(region)&(g>0),top_k),score)

    def _components(self,i,semantic=True):
        matrix=self.plot_tfidf
        if not semantic and matrix is None: raise ValueError('Plot TF-IDF unavailable')
        plot=np.clip(self.e@self.e[i],0,1) if semantic else np.clip((matrix@matrix[i].T).toarray().ravel(),0,1)
        available=self.plot_available if semantic else matrix.getnnz(axis=1)>0
        comps={'plot':np.where(available & available[i],plot,0.)}; av={'plot':available & available[i]}
        for k,sets in self.sets.items():
            a=sets[i]; av[k]=np.array([bool(a and b) for b in sets]); vals=[]
            for b in sets:
                if k=='keywords': vals.append(sum(self.idf[x] for x in a&b)/sum(self.idf[x] for x in a|b) if a and b else 0.)
                elif k=='director': vals.append(float(bool(a&b)))
                else: vals.append(jaccard(a,b))
            comps[k]=np.array(vals)
        den=sum(SIMILARITY_WEIGHTS[k]*av[k] for k in comps)
        num=sum(SIMILARITY_WEIGHTS[k]*comps[k]*av[k] for k in comps)
        score=np.divide(num,den,out=np.zeros(self.n),where=den>0)
        return np.clip(score,0,1),comps,av

    def similar(self,movie_id,top_k=10,region='IN',threshold=.15,method='semantic_weighted'):
        i=self._source(movie_id,region); mask=self._mask(region); mask[i]=False
        if method=='semantic_weighted': score,_,_=self._components(i)
        elif method=='weighted_tfidf': score,_,_=self._components(i,False)
        elif method=='semantic_only': score=np.where(self.plot_available & self.plot_available[i],np.clip(self.e@self.e[i],0,1),0.)
        elif method=='tfidf' and self.tfidf is not None: score=np.clip((self.tfidf@self.tfidf[i].T).toarray().ravel(),0,1)
        else: raise ValueError('Unknown or unavailable similarity method')
        return self._records(self._rank(score,mask,top_k,threshold),score)

    def explain_similarity(self,source_id,target_id,region='IN'):
        i=self._source(source_id,region); j=self._source(target_id,region)
        if i==j: raise ValueError('Identical movies')
        score,comp,av=self._components(i)
        den=sum(w*av[k][j] for k,w in SIMILARITY_WEIGHTS.items())
        return {'source_id':int(source_id),'target_id':int(target_id),'score':float(score[j]),'components':{k:{'score':float(comp[k][j]),'weight':float(w*av[k][j]/den) if den else 0.,'contribution':float(w*av[k][j]*comp[k][j]/den) if den else 0.} for k,w in SIMILARITY_WEIGHTS.items()},'shared':{k:sorted(s[i]&s[j]) for k,s in self.sets.items()}}

    def personalized(self,user_id,top_k=10,region='IN'):
        mask=self._mask(region); history=self.histories.get(user_id)
        if history is None: return {'method':'popularity_cold_start','results':self.popular(top_k,region)}
        seen=history.movie_id.map(self.pos).to_numpy(dtype=int); mask[seen]=False
        liked=history.loc[history.rating>=4,'movie_id'].map(self.pos).to_numpy(dtype=int)
        if not len(liked): return {'method':'popularity_no_positive_history','results':self._records(self._rank(self.quality,mask,top_k),self.quality)}
        # Identical scoring to evaluate_hybrid.py, with eligibility applied at output.
        profile=self.e[liked].mean(axis=0)
        semantic=np.maximum(self.e@profile/max(float(np.linalg.norm(profile)),1e-12),0)
        collaborative=np.asarray((self.item@self.item[liked].T).mean(axis=1)).ravel()
        unseen=np.ones(self.n,dtype=bool); unseen[seen]=False
        def scale(s):
            maximum=s[unseen].max() if unseen.any() else 0
            return s/maximum if maximum>0 else s
        score=HYBRID_ALPHA*scale(semantic)+(1-HYBRID_ALPHA)*scale(collaborative)
        return {'method':'hybrid_0.25','results':self._records(self._rank(score,mask,top_k,tie=self.pop),score)}

    def semantic_cache_info(self):
        with self._query_lock:
            return {"hits": self._query_hits, "misses": self._query_misses,
                    "entries": len(self._query_cache), "capacity": 128}

    def query_embedding(self, text):
        key = hashlib.sha256(text.encode("utf-8")).digest()

        with self._query_lock:
            now = monotonic()

            for old_key, (expires, _) in list(self._query_cache.items()):
                if expires <= now:
                    del self._query_cache[old_key]

            cached = self._query_cache.get(key)

            if cached is not None:
                self._query_hits += 1
                self._query_cache.move_to_end(key)
                q = cached[1]

            else:
                self._query_misses += 1

                if self.encoder is None:

                    backend = os.getenv(
                        "NVM_EMBEDDING_BACKEND", "torch"
                    ).strip().lower()

                    if backend == "onnx":
                        from .onnx_encoder import ONNXEncoder

                        self.encoder = ONNXEncoder()

                    elif backend == "torch":
                        from sentence_transformers import SentenceTransformer

                        self.encoder = SentenceTransformer(
                            SEMANTIC_MODEL,
                            device="cpu",
                            local_files_only=True
                        )

                    else:
                        raise ValueError(
                            f"Unsupported embedding backend: {backend}"
                        )

                q = np.asarray(
                    self.encoder.encode(
                        text,
                        normalize_embeddings=True,
                        convert_to_numpy=True
                    ),
                    dtype=np.float32
                )

                if (
                    q.shape != (384,)
                    or not np.isfinite(q).all()
                    or not np.isclose(
                        np.linalg.norm(q), 1, atol=1e-4
                    )
                ):
                    raise ValueError("Invalid query embedding")

                q = q.copy()
                q.setflags(write=False)

                self._query_cache[key] = (
                    monotonic() + 900,
                    q
                )

                while len(self._query_cache) > 128:
                    self._query_cache.popitem(last=False)

        return q

    def _query(self, text):
        q = self.query_embedding(text)

        # Ranking and eligibility are recomputed on every request.
        return np.where(
            self.plot_available,
            np.clip(self.e @ q, 0, 1),
            0.0
        )

    def questionnaire(self,p,top_k=10,region='IN',threshold=.25,*,relevance_floor=QUESTIONNAIRE_RELEVANCE_FLOOR):
        if not isinstance(relevance_floor,(int,float)) or not 0<=relevance_floor<=1: raise ValueError('Invalid preference relevance floor')
        for name in ('genres','moods','languages'):
            values=getattr(p,name)
            if not isinstance(values,list) or any(not isinstance(x,str) or not x.strip() for x in values) or not normset(values)<=self.options[name]: raise ValueError('Invalid '+name)
        if p.storyline is not None and (not isinstance(p.storyline,str) or len(p.storyline)>1000): raise ValueError('Invalid storyline')
        mask=self._mask(region)
        for col,lo,hi in [('runtime',p.min_runtime,p.max_runtime),('release_year',p.min_year,p.max_year),('vote_average',p.min_rating,None)]:
            if any(v is not None and (not isinstance(v,(float,int)) or not np.isfinite(v) or v<0) for v in (lo,hi)) or (lo is not None and hi is not None and lo>hi): raise ValueError('Invalid range')
            if lo is not None: mask &= self.movies[col].to_numpy()>=lo
            if hi is not None: mask &= self.movies[col].to_numpy()<=hi
        if p.min_rating is not None and p.min_rating>10: raise ValueError('Invalid rating')
        if p.languages: mask &= self.movies.original_language.isin(normset(p.languages)).to_numpy()
        favorite=self._source(p.favorite_movie_id,region) if p.favorite_movie_id is not None else None
        if favorite is not None: mask[favorite]=False
        comps={'quality':self.quality}
        if p.genres:
            comps['genre']=np.array([jaccard(normset(p.genres),g) for g in self.sets['genre']]); mask &= comps['genre']>0
        if not mask.any():
            self._rank(self.quality,mask,top_k,threshold); return []
        if p.storyline and p.storyline.strip(): comps['storyline']=self._query(p.storyline.strip())
        if p.moods:
            labels=np.array([jaccard(normset(p.moods),normset(x)) for x in self.movies.mood_signals])
            sem=np.mean([self._query(MOODS.get(x.casefold(),x)) for x in p.moods],axis=0)
            comps['mood']=.6*labels+.4*sem
        if favorite is not None: comps['favorite_movie']=self._components(favorite)[0]
        den=sum(QUESTIONNAIRE_WEIGHTS[k] for k in comps); w={k:QUESTIONNAIRE_WEIGHTS[k]/den for k in comps}
        score=sum(w[k]*v for k,v in comps.items())
        active=[k for k in comps if k!='quality']
        relevance=None
        if active:
            relevance=sum(w[k]*comps[k] for k in active)/sum(w[k] for k in active)
            mask &= relevance>=relevance_floor
            for k in ('storyline','favorite_movie'):
                if k in comps: mask &= comps[k]>=QUESTIONNAIRE_COMPONENT_FLOOR
        idx=self._rank(score,mask,top_k,threshold)
        out=self._records(idx,score)
        for row,i in zip(out,idx):
            row['preference_relevance']=float(relevance[i]) if relevance is not None else None
            row['contributions']={k:{'score':float(v[i]),'weight':w[k],'contribution':float(w[k]*v[i])} for k,v in comps.items()}
        return out
