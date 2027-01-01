# 🧠 Matching architecture

[← Overview](../README.md) · [API guide](api.md) · [Azure setup](azure.md)

## Data flow

```mermaid
flowchart TD
    A["CV and optional job list"] --> B["FastAPI and Pydantic"]
    B --> C["Select custom roles or catalog"]
    C --> D["Skill mentions and aliases"]
    C --> E{"Provider"}
    E -->|local| F["Character TF-IDF"]
    E -->|azure| G["Azure OpenAI embeddings"]
    F --> H["Cosine similarity"]
    G --> H
    D --> I["Weighted score"]
    H --> I
    I --> J["Rank roles and summarize gaps"]
```

## 🔬 What each component measures

1. **Skill coverage.** For each required term, search the CV with case-insensitive word boundaries and a small alias table. For example, sklearn maps to scikit-learn. A term counts at most once per requirement. SQL does not match inside NoSQL.
2. **Text similarity.** Concatenate each role's title, description and skills. Local mode fits character TF-IDF with 3–5 character sequences on the CV and the submitted roles together. Azure mode requests vectors for those texts in one batch and restores their order by index. Both modes clip cosine similarity to the interval from zero to one.
3. **Ranking.** Multiply coverage by 65 and similarity by 35. Sum before rounding to two decimals. Sort by descending score and break ties by job ID. Report frequently unmentioned skills among the returned roles only.
4. **Suggestions.** The first unmentioned skill drives a template-based next step. Put the most important skills first in a custom role.

## ⚖️ Interpretation limits

- A phrase such as “no experience with Kubernetes” still counts as a mention. Review the underlying CV.
- The system does not verify experience, assess proficiency or infer qualifications. Use it for personal career exploration.
- Changing the set of roles changes local inverse document frequencies. Compare experiments using the same job list and provider.
- The two providers produce different similarity distributions. The weights are heuristics. Scores across providers are not calibrated.
- All submitted text is processed. Remove identifying and sensitive content before use.

## 📊 Evaluation

[The evaluation script](../evaluate.py) uses eight invented profiles with one expected role each. Hit@1 is the fraction ranked correctly first. Mean reciprocal rank averages one divided by the expected role's rank. The bundled examples are a regression check. An independent evaluation would use unseen, consented, anonymized profiles with multiple relevant jobs and human relevance judgments.

## 🔐 Deployment boundary

The demo stores no CV database and sends a no-store response header. It does not include user authentication. Keep the port local. Before opening network access, add authentication, request body limits, rate limits and log redaction. Avoid storing request bodies in proxy or telemetry logs. Azure mode requires intentional configuration and never retries through another provider.
