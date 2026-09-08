from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.deps import get_change_detector, get_pipeline
from app.changes.differ import ChangeDetector
from app.core.pipeline import QueryPipeline
from app.models.schemas import ChangeReport, QueryResponse

router = APIRouter()


class QueryRequest(BaseModel):
    question: str


class ChangesRequest(BaseModel):
    part: str = "229"
    from_date: str
    to_date: str


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/query", response_model=QueryResponse)
def query(req: QueryRequest, pipeline: QueryPipeline = Depends(get_pipeline)) -> QueryResponse:
    return pipeline.run(req.question)


@router.post("/changes", response_model=ChangeReport)
def changes(
    req: ChangesRequest, detector: ChangeDetector = Depends(get_change_detector)
) -> ChangeReport:
    return detector.detect(req.part, req.from_date, req.to_date)
