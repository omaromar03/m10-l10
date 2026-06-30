"""FastAPI application for the Module 10 recipe service."""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from neo4j import GraphDatabase
from sentence_transformers import SentenceTransformer
import spacy
import weaviate

from .deps import get_embedder, get_generator, get_nlp, get_session, get_weaviate
from .kg import UnsupportedQueryError, wrap_kg_query
from .m8_rag.generator import load_generator
from .models import (
    ExtractRequest,
    ExtractResponse,
    HealthResponse,
    KGRequest,
    KGResponse,
    RAGRequest,
    RAGResponse,
    ReadyDetail,
    UnsupportedQueryDetail,
)
from .nlp import extract_entities
from .rag import compose_rag
from .settings import Settings
from .w9b_mapper.shapes import SUPPORTED_PATTERNS


class DeferredWeaviateClient:
    """Reconnectable Weaviate client used when startup finds Weaviate offline."""

    def __init__(self, url: str) -> None:
        self.url = url
        self._client = None

    def _connect(self):
        if self._client is None:
            self._client = weaviate.Client(self.url)
        return self._client

    def is_ready(self) -> bool:
        try:
            return bool(self._connect().is_ready())
        except Exception:
            self._client = None
            return False

    def __getattr__(self, name: str):
        return getattr(self._connect(), name)


def build_weaviate_client(url: str):
    try:
        return weaviate.Client(url)
    except Exception:
        return DeferredWeaviateClient(url)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    app.state.neo4j_driver = GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password),
    )
    app.state.weaviate_client = build_weaviate_client(settings.weaviate_url)
    app.state.nlp = spacy.load("en_core_web_sm")
    app.state.generator = load_generator()
    app.state.embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    try:
        yield
    finally:
        app.state.neo4j_driver.close()


app = FastAPI(title="M10 Recipe Service", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[Settings().web_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/extract", response_model=ExtractResponse)
def extract(req: ExtractRequest, nlp=Depends(get_nlp)):
    entities = extract_entities(req.text, nlp)
    return ExtractResponse(entities=entities)


@app.post("/kg/query", response_model=KGResponse)
def kg_query(req: KGRequest, session=Depends(get_session)):
    try:
        cypher, params = wrap_kg_query(req.question)
    except UnsupportedQueryError as exc:
        detail = UnsupportedQueryDetail(
            reason="unsupported_question",
            supported_patterns=list(SUPPORTED_PATTERNS),
        )
        raise HTTPException(status_code=422, detail=detail.model_dump()) from exc

    rows = [record.data() for record in session.run(cypher, **params)]
    return KGResponse(cypher=cypher, rows=rows, count=len(rows))


@app.post("/rag/answer", response_model=RAGResponse)
def rag_answer(
    req: RAGRequest,
    weaviate_client=Depends(get_weaviate),
    generator=Depends(get_generator),
    embedder=Depends(get_embedder),
):
    result = compose_rag(req.question, embedder, weaviate_client, generator, req.k)
    return RAGResponse.model_validate(result)


@app.get("/healthz", response_model=HealthResponse)
def healthz():
    return HealthResponse(status="ok")


@app.get("/readyz", response_model=ReadyDetail)
def readyz(session=Depends(get_session), weaviate_client=Depends(get_weaviate)):
    detail = {"neo4j": "ok", "weaviate": "ok"}

    try:
        session.run("RETURN 1 AS ok").single()
    except Exception:
        detail["neo4j"] = "error"

    try:
        if not weaviate_client.is_ready():
            detail["weaviate"] = "error"
    except Exception:
        detail["weaviate"] = "error"

    ready = ReadyDetail.model_validate(detail)
    if detail["neo4j"] != "ok" or detail["weaviate"] != "ok":
        raise HTTPException(status_code=503, detail=ready.model_dump())
    return ready
