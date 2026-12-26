from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.agent import run_operations_agent

router = APIRouter(prefix="/api/agent", tags=["agent"])


class AgentQueryRequest(BaseModel):
    question: str
    period: str = "2025-12"
    site: str = "All Sites"


@router.post("/query")
def query_agent(req: AgentQueryRequest, db: Session = Depends(get_db)):
    return run_operations_agent(
        db=db,
        question=req.question,
        period=req.period,
        site=req.site,
    )
