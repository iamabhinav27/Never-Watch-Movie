"""Build private V2 model artifacts; never change V1 or display policy."""
import hashlib
import json
from pathlib import Path
from importlib.metadata import version
import numpy as np
import pandas as pd
import joblib
from scipy.sparse import save_npz
from sklearn.feature_extraction.text import TfidfVectorizer

MODEL = 'sentence-transformers/all-MiniLM-L6-v2'

def build(p, encoder):
    p = Path(p)
    movies = pd.read_csv(p/'movies_cleaned.csv', low_memory=False)
    ids = movies.movie_id.astype('int64')
    if not ids.is_unique or not ids.equals(movies.tmdb_id.astype('int64')):
        raise ValueError('Invalid V2 identifiers')
    plots = movies.overview.fillna('').astype(str).str.strip().tolist()
    if not all(plots):
        raise ValueError('Missing plot text')
    text = movies.combined_features.fillna('').astype(str).tolist()
    train = pd.read_csv(p/'ratings_train.csv')
    if not train.movie_id.isin(ids).all():
        raise ValueError('Orphan training movie IDs')
    vectors = []
    for corpus in (text, plots):
        v = TfidfVectorizer(max_features=30000, ngram_range=(1,2), stop_words='english', min_df=2, max_df=.95, sublinear_tf=True, dtype=np.float32)
        matrix = v.fit_transform(corpus)
        if matrix.shape[0] != len(ids) or not np.isfinite(matrix.data).all():
            raise ValueError('Invalid TF-IDF matrix')
        vectors.append((v,matrix))
    e = np.asarray(encoder.encode(plots,batch_size=32,show_progress_bar=True,normalize_embeddings=True,convert_to_numpy=True),dtype=np.float32)
    if e.shape != (len(ids),384) or not np.isfinite(e).all() or not np.allclose(np.linalg.norm(e,axis=1),1,atol=1e-4):
        raise ValueError('Invalid embeddings')
    m = p/'models'; m.mkdir(exist_ok=True)
    for (v,matrix),name in zip(vectors,('tfidf','plot_tfidf')):
        save_npz(m/(name+'_matrix.npz'),matrix)
        joblib.dump(v,m/('tfidf_vectorizer.joblib' if name=='tfidf' else 'plot_vectorizer.joblib'))
    movies[['movie_id']].to_csv(m/'movie_index.csv',index=False)
    np.save(m/'plot_embeddings.npy',e,allow_pickle=False)
    digest = hashlib.sha256(json.dumps(plots,ensure_ascii=False).encode()).hexdigest()
    config = dict(model_name=MODEL,movie_count=len(ids),embedding_dimension=384,plot_sha256=digest,normalized_embeddings=True)
    (m/'semantic_config.json').write_text(json.dumps(config,indent=2),encoding='utf-8')
    report = dict(catalog=len(ids),tfidf_shape=list(vectors[0][1].shape),plot_tfidf_shape=list(vectors[1][1].shape),embedding_shape=list(e.shape),plot_sha256=digest,training_ratings=len(train),status='V2 ARTIFACTS BUILT',note='Private artifacts only. Display policy unchanged. Runtime integration pending.')
    (m/'build_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report

if __name__=='__main__':
    from sentence_transformers import SentenceTransformer
    import torch
    root=Path(__file__).resolve().parents[1]
    model=SentenceTransformer(MODEL,device='cuda' if torch.cuda.is_available() else 'cpu')
    print(json.dumps(build(root/'data'/'processed'/'v2',model),indent=2))
