import os
import re
from collections import Counter
from pathlib import Path

import numpy as np
from pydantic import TypeAdapter
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from . import azure
from .models import Job, Match, Query, Ranking

JOBS = TypeAdapter(list[Job]).validate_json(Path(__file__).with_name("jobs.json").read_bytes())
ALIASES = {
    "scikit-learn": ["sklearn", "scikit learn"],
    "nlp": ["natural language processing", "traitement automatique du langage", "TALN"],
    "rag": ["retrieval augmented generation", "retrieval-augmented generation"],
    "kubernetes": ["k8s"], "postgresql": ["postgres"], "power bi": ["powerbi"],
    "azure data factory": ["ADF"], "ci/cd": ["continuous integration and delivery"],
}


def mentioned(text: str, skill: str) -> bool:
    for phrase in [skill, *ALIASES.get(skill.casefold(), [])]:
        pattern = r"\s+".join(map(re.escape, phrase.split()))
        if re.search(r"(?<!\w)" + pattern + r"(?!\w)", text, re.I):
            return True
    return False


def provider() -> str:
    name = os.getenv("MATCH_PROVIDER", "local").strip().lower()
    if name not in ("azure", "local"):
        raise azure.ServiceError(503, "Set MATCH_PROVIDER to local or azure.")
    return name


def rank(query: Query) -> Ranking:
    jobs = query.jobs or JOBS
    mode = provider()
    texts = [query.cv_text] + [f"{j.title}. {j.description} {' '.join(j.skills)}" for j in jobs]
    vectors = (azure.embeddings(texts) if mode == "azure" else
               TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                               strip_accents="unicode").fit_transform(texts))
    sims = np.clip(cosine_similarity(vectors[:1], vectors[1:])[0], 0, 1)
    results = []
    for job, sim in zip(jobs, sims):
        found = [s for s in job.skills if mentioned(query.cv_text, s)]
        gaps = [s for s in job.skills if s not in found]
        coverage = len(found) / len(job.skills)
        advice = (f"Review {gaps[0]}. If you have used it, describe a specific outcome. "
                  "Otherwise, try a small project with it." if gaps else
                  "Add measurable outcomes for the skills you mention.")
        results.append(Match(
            id=job.id, title=job.title, score=round(65 * coverage + 35 * float(sim), 2),
            skill_coverage=round(coverage, 4), text_similarity=round(float(sim), 4),
            matched_skills=found, unmentioned_skills=gaps, next_step=advice,
        ))
    best = sorted(results, key=lambda x: (-x.score, x.id))[:query.top_k]
    counts = Counter(s for item in best for s in item.unmentioned_skills)
    return Ranking(provider=mode, matches=best, jobs_compared=len(jobs),
                   recurring_gaps={s: n for s, n in counts.most_common() if n > 1})
