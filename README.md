<div align="center">

# 🎯 CareerMatch AI

**Find roles that fit your experience and see what your CV leaves unclear.**

![Python](https://img.shields.io/badge/Python-3.12-23598A?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-REST_API-00796B?style=flat-square&logo=fastapi&logoColor=white)
![Azure OpenAI](https://img.shields.io/badge/Azure_OpenAI-Embeddings-0067B8?style=flat-square)
![scikit-learn](https://img.shields.io/badge/scikit--learn-TF--IDF-B45309?style=flat-square)

[Quick start](#start) · [Azure setup](docs/azure.md) · [API examples](docs/api.md) · [Architecture](docs/design.md) · [OpenAPI](docs/openapi.json)

</div>

CareerMatch AI helps a job seeker compare one CV with up to 20 job descriptions. It ranks the roles, shows the skills each one mentions and suggests what to review before applying. Run the FastAPI service locally or switch the text comparison to Azure OpenAI embeddings.

## 🔎 One CV, three possible directions

> Built multilingual NLP services in Python with scikit-learn and FastAPI. Deployed text classification models and document clustering using Docker.

Here are the first three results when the [sample CV](examples/profile.json) runs against eight fictional job descriptions in local mode.

| Rank | Role | Score / 100 | Skills mentioned | Worth reviewing |
|:---:|:---|---:|:---:|:---|
| 1 | **NLP Engineer** | **76.79** | 4 of 5 | Transformers |
| 2 | Backend Engineer | 45.86 | 3 of 5 | PostgreSQL, pytest |
| 3 | MLOps Engineer | 33.64 | 2 of 5 | Kubernetes, MLflow, CI/CD |

**What would improve the first application?** The CV already mentions Python, NLP, scikit-learn and FastAPI. If the applicant used Transformers, they could explain which model they used and how it affected classification quality. Otherwise, they could compare a transformer with their existing classifier as a learning project.

[Inspect the full JSON response →](examples/result.json)

> [!NOTE]
> Scores describe alignment between two texts. They cannot establish competence or predict hiring outcomes. A missing term means the matcher did not detect it in the supplied text.

## 🧭 Choose a matching mode

| | 🖥️ Local | ☁️ Azure |
|:---|:---|:---|
| Text comparison | Character TF-IDF | Azure OpenAI embeddings |
| Best starting point | Reproducible baseline | Exploring similarity across different wording |
| CV processing | On the API host | CV and job text sent to your Azure resource |
| Setup | Default, no keys | Endpoint, deployment name and key |
| Skill detection | Local rules | Same local rules |

<a id="start"></a>

## 🚀 Quick start

Extract the repository, open a terminal in its root and use Python 3.12.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

<details>
<summary><strong>macOS or Linux</strong></summary>

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

</details>

<details>
<summary><strong>Docker</strong></summary>

```bash
docker build -t careermatch-ai .
docker run --rm -p 127.0.0.1:8000:8000 careermatch-ai
```

For Azure mode, add `--env-file .env` before the image name in the run command.

</details>

### Try it in Swagger UI

1. Open [Swagger UI](http://127.0.0.1:8000/docs) and expand **POST /v1/match**.
2. Select **Try it out**, choose **Explore eight sample jobs** and click **Execute**.
3. Look for `provider: local` and **NLP Engineer** at the top.
4. Choose **Compare a custom job** to test a role outside the catalog.

### ☁️ Connect Azure OpenAI

Copy the template with `Copy-Item .env.example .env` in PowerShell. Set the following values in the local file, then restart the API.

```dotenv
MATCH_PROVIDER=azure
AZURE_OPENAI_ENDPOINT=https://YOUR-RESOURCE.openai.azure.com
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=YOUR-EMBEDDING-DEPLOYMENT
AZURE_OPENAI_API_KEY=
```

Use the deployment name assigned to your embeddings model, such as a deployment of `text-embedding-3-large`. Enter the key only in your private environment. See the [Azure walkthrough](docs/azure.md) for a live connection check and troubleshooting.

## 🔌 API at a glance

| Method | Route | What it does |
|:---|:---|:---|
| GET | [`/health`](http://127.0.0.1:8000/health) | Reports selected mode and catalog size |
| GET | [`/v1/jobs`](http://127.0.0.1:8000/v1/jobs) | Lists eight synthetic technical roles |
| POST | `/v1/skills` | Finds known skill mentions locally |
| POST | `/v1/match` | Ranks roles and identifies recurring gaps |

[Copyable requests and response fields →](docs/api.md) · [Local ReDoc →](http://127.0.0.1:8000/redoc)

## 🧠 How the score works

**65 points** come from the fraction of listed skills mentioned in the CV. **35 points** come from cosine similarity between the CV and the role text. The weights are design choices. For the demo NLP role, the calculation is approximately `65 × 0.8 + 35 × 0.7083 = 76.79`.

[See the data flow, scoring assumptions and limitations →](docs/design.md)

## 🧪 Reproduce the results

```bash
python -m unittest discover -s tests -v
python evaluate.py
```

| Check | Result |
|:---|:---|
| API, matching and simulated Azure tests | 12 passed |
| Local Hit@1 | 8 of 8 |
| Local mean reciprocal rank | 1.000 |

The eight examples are hand-written smoke tests with explicit skill names. They do not measure performance on independent CVs. Azure requests in the test suite are mocked. Neither command spends Azure credits.

## 🗂️ Repository guide

| File | Purpose |
|:---|:---|
| [app/main.py](app/main.py) | API routes and Swagger examples |
| [app/models.py](app/models.py) | Input validation and response contracts |
| [app/engine.py](app/engine.py) | Skill aliases, retrieval and ranking |
| [app/azure.py](app/azure.py) | Azure OpenAI client and failure handling |
| [app/jobs.json](app/jobs.json) | Editable job catalog |
| [evaluate.py](evaluate.py) | Local retrieval evaluation |
| [tests/test_api.py](tests/test_api.py) | API and Azure adapter checks |

> [!IMPORTANT]
> Use anonymized text. Remove names, contact details, account identifiers and confidential material before submitting a CV. The service accepts plain text and provides no automatic anonymization or authentication. Keep the demo private.
