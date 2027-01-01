from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


Skill = Annotated[str, Field(min_length=1, max_length=60)]
CV = Annotated[str, Field(min_length=15, max_length=6000)]


class Job(Schema):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,48}$")
    title: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=15, max_length=2000)
    skills: list[Skill] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def unique_skills(self):
        if len(set(s.casefold() for s in self.skills)) != len(self.skills):
            raise ValueError("Duplicate skill")
        return self


class Profile(Schema):
    cv_text: CV


class Query(Profile):
    jobs: list[Job] | None = Field(default=None, min_length=1, max_length=20)
    top_k: int = Field(default=3, ge=1, le=20, strict=True)

    @model_validator(mode="after")
    def unique_jobs(self):
        if self.jobs and len({j.id for j in self.jobs}) != len(self.jobs):
            raise ValueError("Duplicate job ID")
        return self


class Match(Schema):
    id: str
    title: str
    score: float
    skill_coverage: float
    text_similarity: float
    matched_skills: list[str]
    unmentioned_skills: list[str]
    next_step: str


class Ranking(Schema):
    provider: Literal["local", "azure"]
    jobs_compared: int
    matches: list[Match]
    recurring_gaps: dict[str, int]
