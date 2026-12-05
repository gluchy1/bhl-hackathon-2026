"""Request, result, and job models for the sample analysis."""

from typing import Literal

from pydantic import BaseModel, Field

from demo_api.models import JobBase

AnalysisMode = Literal["quick", "detailed"]


class SampleRequest(BaseModel):
    text: str = Field(min_length=3, max_length=2000, description="Input text or notes to analyze")
    mode: AnalysisMode = Field("quick", description="Quick summary or detailed breakdown")
    min_word_length: int = Field(
        4, ge=2, le=12, description="Minimum length for terms included in top keywords"
    )


class TermStat(BaseModel):
    term: str
    count: int
    share_pct: float = Field(ge=0, le=100)


class SampleResult(BaseModel):
    readiness_score: float = Field(ge=0, le=100, description="Composite clarity/density score")
    word_count: int = Field(ge=0)
    unique_words: int = Field(ge=0)
    lexical_diversity_pct: float = Field(ge=0, le=100)
    avg_word_length: float = Field(ge=0)
    top_terms: list[TermStat]
    summary: str
    cached: bool = Field(description="True when served from disk cache under data/processed/")


class SampleJob(JobBase):
    request: SampleRequest
    result: SampleResult | None = None
