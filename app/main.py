"""CareerMatch HTTP API."""
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Body, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .azure import ServiceError
from .engine import JOBS, mentioned, provider, rank
from .models import Job, Profile, Query, Ranking

load_dotenv(".env", override=False)
app = FastAPI(
    title="CareerMatch AI", version="1.0.0",
    description="Compare one anonymized CV with job descriptions. Scores describe text "
                "alignment only. In Azure mode matching sends text to Azure OpenAI.",
)
DEMO = {
    "cv_text": "Built multilingual NLP services in Python with scikit-learn and FastAPI. "
               "Deployed text classification models and document clustering using Docker.",
    "top_k": 3,
}
CUSTOM = {
    "cv_text": DEMO["cv_text"],
    "jobs": [{"id": "role-1", "title": "Search Engineer",
              "description": "Build semantic search APIs for technical documents.",
              "skills": ["Python", "FastAPI", "Azure AI Search"]}],
}


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # FastAPI's default validation response may echo submitted fields.
    return JSONResponse(status_code=422, content={"detail": [
        {"loc": e["loc"], "type": e["type"], "msg": e["msg"]} for e in exc.errors()
    ]})


@app.exception_handler(ServiceError)
async def service_error(request: Request, exc: ServiceError):
    return JSONResponse(status_code=exc.status, content={"detail": str(exc)})


@app.middleware("http")
async def prevent_caching(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health", tags=["Operations"])
def health() -> dict:
    """Check local service status without sending requests to Azure."""
    return {"status": "ok", "provider": provider(), "catalog_size": len(JOBS)}


@app.get("/v1/jobs", tags=["Catalog"])
def jobs() -> list[Job]:
    """Browse the synthetic job catalog."""
    return JOBS


@app.post("/v1/skills", tags=["Career planning"])
def skills(profile: Profile) -> list[str]:
    """Find mentions from the built-in skill vocabulary locally."""
    vocabulary = {s for j in JOBS for s in j.skills}
    return sorted(s for s in vocabulary if mentioned(profile.cv_text, s))


@app.post("/v1/match", tags=["Career planning"], responses={
    502: {"description": "Invalid Azure response or request rejected"},
    503: {"description": "Configuration or rate limit issue"},
    504: {"description": "Azure timeout"},
})
def match(query: Annotated[Query, Body(openapi_examples={
    "catalog": {"summary": "Explore eight sample jobs", "value": DEMO},
    "custom": {"summary": "Compare a custom job", "value": CUSTOM},
})]) -> Ranking:
    """Rank jobs for one CV. Custom jobs replace the built-in catalog."""
    return rank(query)
