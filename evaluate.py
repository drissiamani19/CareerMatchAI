"""Small reproducible retrieval smoke test. Never sends requests to Azure."""
import os
from unittest.mock import patch

from app.engine import rank
from app.models import Query

CASES = [
    ("nlp", "Developed natural language processing pipelines using Python, sklearn and Transformers."),
    ("data", "Implemented batch ETL with PySpark on Databricks using ADF and SQL."),
    ("bi", "Created PowerBI dashboards with DAX measures and Excel reports."),
    ("genai", "Built retrieval-augmented generation with Azure OpenAI and Azure AI Search."),
    ("cloud", "Managed Azure DevOps releases with Terraform, PowerShell and k8s."),
    ("science", "Used pandas and statistics for predictive analytics with Python and scikit-learn."),
    ("backend", "Tested PostgreSQL backed REST APIs with pytest, FastAPI and Docker."),
    ("mlops", "Tracked models with MLflow, Docker, Kubernetes and CI/CD."),
]

if __name__ == "__main__":
    with patch.dict(os.environ, MATCH_PROVIDER="local"):
        ranks = []
        for target, cv in CASES:
            ids = [m.id for m in rank(Query(cv_text=cv, top_k=8)).matches]
            ranks.append(ids.index(target) + 1)
            print(target, ranks[-1])
        print(f"n={len(ranks)} Hit@1={ranks.count(1)/len(ranks):.3f} "
              f"MRR={sum(1/r for r in ranks)/len(ranks):.3f}")
