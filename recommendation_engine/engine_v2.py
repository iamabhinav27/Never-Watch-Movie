"""V2 loader; inherits all existing output suitability controls."""
from pathlib import Path
import hashlib, json
import numpy as np
import pandas as pd
from scipy.sparse import load_npz
from .engine import RecommendationEngine, SEMANTIC_MODEL

class V2RecommendationEngine(RecommendationEngine):
    @classmethod
    def from_project(cls, root):
        p=Path(root)/'data'/'processed'/'v2'; m=p/'models'
        movies=pd.read_csv(p/'movies_cleaned.csv',low_memory=False)
        if not movies.movie_id.is_unique or not movies.movie_id.equals(movies.tmdb_id): raise ValueError('Invalid V2 identifiers')
        index=pd.read_csv(m/'movie_index.csv')
        if movies.movie_id.tolist()!=index.movie_id.tolist(): raise ValueError('Movie index mismatch')
        cfg=json.loads((m/'semantic_config.json').read_text(encoding='utf-8'))
        if cfg.get('model_name')!=SEMANTIC_MODEL or cfg.get('movie_count')!=len(movies) or cfg.get('embedding_dimension')!=384: raise ValueError('Semantic configuration mismatch')
        plots=movies.overview.fillna('').astype(str).str.strip().tolist()
        digest=hashlib.sha256(json.dumps(plots,ensure_ascii=False).encode()).hexdigest()
        recorded=cfg.get('plot_sha256')
        if recorded!=digest: raise ValueError('Plot fingerprint mismatch; do not use stale embeddings')
        obj=cls(movies,np.load(m/'plot_embeddings.npy',allow_pickle=False),pd.read_csv(p/'ratings_train.csv'),load_npz(m/'tfidf_matrix.npz'),load_npz(m/'plot_tfidf_matrix.npz'))
        obj.provenance='V2 plot fingerprint matches'
        return obj

