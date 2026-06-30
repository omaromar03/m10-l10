"""Pydantic request/response models for the recipe service."""
from typing import Any, List, Literal

from pydantic import BaseModel, ConfigDict, Field


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ExtractRequest(APIModel):
    text: str = Field(..., min_length=1, max_length=5000)


class Entity(APIModel):
    text: str
    label: str
    start: int
    end: int


class ExtractResponse(APIModel):
    entities: List[Entity]


class KGRequest(APIModel):
    question: str = Field(..., min_length=1, max_length=500)


class KGResponse(APIModel):
    cypher: str
    rows: List[dict[str, Any]]
    count: int


class UnsupportedQueryDetail(APIModel):
    reason: Literal["unsupported_question"]
    supported_patterns: List[str]


class RAGRequest(APIModel):
    question: str = Field(..., min_length=1, max_length=500)
    k: int = Field(default=4, ge=1, le=10)


class Citation(APIModel):
    chunk_id: int
    score: float


class RAGResponse(APIModel):
    answer: str
    citations: List[Citation]
    confidence: float


class HealthResponse(APIModel):
    status: Literal["ok"]


class ReadyDetail(APIModel):
    neo4j: str
    weaviate: str


class LoginRequest(APIModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class TokenResponse(APIModel):
    access_token: str
    token_type: Literal["bearer"]
