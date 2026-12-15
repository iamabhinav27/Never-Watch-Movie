# Stage 4 integration

Extract the ZIP into the existing Never Watch Movie project root. It adds three Python files and this guide; it does not replace the notebook, search module, eligibility module, data or models.

From the project root in the existing virtual environment:

```powershell
python -m unittest discover -s tests -p test_integrated_engine.py -v
python scripts/check_integrated_engine.py
```

The smoke test loads the original processed catalog, training ratings and existing TF-IDF/semantic artifacts. The query encoder uses the locally cached pretrained model; no download is attempted. If that model is not cached locally, the smoke test reports an error. No test ratings are loaded or model artifacts written.

Example runtime interface (Python, not PowerShell):

```python
from recommendation_engine.engine import RecommendationEngine, UserPreferences
engine = RecommendationEngine.from_project('.')
results = engine.questionnaire(UserPreferences(genres=['Adventure']))
search = engine.search('Star Wars')
```

All 4,976 records are indexed internally. Regional eligibility is enforced at output, including graph similarity sources and targets. The existing Indian catalog limitation remains. The selected hybrid weights reproduce the earlier offline scoring procedure; the user-facing candidate restriction means those validation metrics do not transfer directly. The hybrid interface uses historical MovieLens user IDs for local demonstration, not application account IDs; real user-history integration is future work. Legacy artifacts may lack a plot fingerprint; row alignment, dimensions, model configuration and finite unit vectors are checked, but that cannot establish full provenance. The graph and questionnaire thresholds remain provisional. Synthetic regression tests do not establish real-data relevance or final held-out performance.
