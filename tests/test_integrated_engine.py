import unittest
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from recommendation_engine.engine import RecommendationEngine, UserPreferences
class Encoder:
    def encode(self,*a,**kw):
        q=np.zeros(384,dtype=np.float32); q[0]=1; return q
class IntegrationTests(unittest.TestCase):
    def setUp(self):
        m=pd.DataFrame([dict(movie_id=i,tmdb_id=i,title=f'Sample {i}',adult=False,certifications={'IN':['U']} if i!=4 else {},release_year=2000,overview='sample',genres=['Adventure'] if i!=3 else ['Comedy'],keywords=['journey'],directors=['Director'],cast=['Actor'],mood_signals=['Feel-good'],weighted_rating=7,vote_count=150,vote_average=7,runtime=100,original_language='en') for i in range(1,6)])
        e=np.zeros((5,384),dtype=np.float32); e[:,0]=1
        train=pd.DataFrame([(1,1,5),(2,1,5),(2,2,5),(2,4,5),(3,3,4),(3,5,4)],columns=['user_id','movie_id','rating'])
        mat=csr_matrix(np.ones((5,1),dtype=np.float32)); self.e=RecommendationEngine(m,e,train,mat,mat,Encoder())
    def test_search(self):
        self.assertEqual(self.e.search_index.indexed_count,5); self.assertEqual(self.e.search('Sample 4')['status'],'unavailable_under_policy')
    def test_similarity(self):
        for method in ['tfidf','weighted_tfidf','semantic_only','semantic_weighted']:
            rows=self.e.similar(1,method=method); self.assertTrue(rows); self.assertFalse({1,4}&{r['movie_id'] for r in rows})
        exp=self.e.explain_similarity(1,2); self.assertAlmostEqual(exp['score'],sum(c['contribution'] for c in exp['components'].values()))
        with self.assertRaises(ValueError): self.e.similar(4)
    def test_questionnaire(self):
        rows=self.e.questionnaire(UserPreferences(genres=['Adventure'],storyline='journey',moods=['Feel-good'],favorite_movie_id=1)); self.assertTrue(rows); self.assertFalse({1,3,4}&{r['movie_id'] for r in rows})
        for r in rows: self.assertAlmostEqual(r['score'],sum(c['contribution'] for c in r['contributions'].values()))
        self.assertEqual(self.e.questionnaire(UserPreferences(min_runtime=5000)),[])
        with self.assertRaises(ValueError): self.e.questionnaire(UserPreferences(min_runtime=200,max_runtime=100))
    def test_hybrid(self):
        r=self.e.personalized(1); self.assertEqual(r['method'],'hybrid_0.25'); self.assertTrue(r['results']); self.assertFalse({1,4}&{x['movie_id'] for x in r['results']}); self.assertEqual(self.e.personalized(999)['method'],'popularity_cold_start')
    def test_genre(self):
        self.assertFalse({3,4}&{r['movie_id'] for r in self.e.by_genre(['Adventure'])})
if __name__=='__main__': unittest.main()
