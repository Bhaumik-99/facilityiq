from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import BusinessReview
from app.services.analytics import build_mbr_payload, build_qbr_payload
from app.services.reports import generate_review_pdf, generate_review_pptx

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


class GenerateReviewRequest(BaseModel):
    review_type: str = "MBR"  # MBR or QBR
    period: str = "2025-12"
    current_quarter: str = "2025-Q4"
    previous_quarter: str = "2025-Q3"
    site: str = "All Sites"


class UpdateReviewRequest(BaseModel):
    title: str | None = None
    executive_summary: str | None = None
    key_findings: list[str] | None = None
    recommended_actions: list[str] | None = None
    reviewer_name: str | None = None
    reviewer_notes: str | None = None


class ReviewDecisionRequest(BaseModel):
    status: str  # Draft, In Review, Approved, Changes Requested
    reviewer_name: str
    reviewer_notes: str = ""


def _serialize_review(r: BusinessReview) -> dict:
    return {
        "review_id": r.review_id,
        "review_type": r.review_type,
        "title": r.title,
        "period_label": r.period_label,
        "site_scope": r.site_scope,
        "status": r.status,
        "executive_summary": r.executive_summary,
        "key_findings": json.loads(r.key_findings_json or "[]"),
        "recommended_actions": json.loads(r.recommended_actions_json or "[]"),
        "metrics": json.loads(r.metrics_snapshot_json or "{}"),
        "reviewer_name": r.reviewer_name,
        "reviewer_notes": r.reviewer_notes,
        "created_at": r.created_at.isoformat() if r.created_at else None,
        "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        "approved_at": r.approved_at.isoformat() if r.approved_at else None,
    }


@router.get("")
def list_reviews(db: Session = Depends(get_db)):
    rows = db.query(BusinessReview).order_by(BusinessReview.created_at.desc()).all()
    return {"reviews": [_serialize_review(r) for r in rows]}


@router.post("/generate")
def generate_review(req: GenerateReviewRequest, db: Session = Depends(get_db)):
    rtype = req.review_type.upper()
    if rtype not in {"MBR", "QBR"}:
        raise HTTPException(status_code=400, detail="review_type must be MBR or QBR.")

    if rtype == "MBR":
        payload = build_mbr_payload(db, period=req.period, site=req.site)
        period_label = req.period
        title = f"{req.period} Monthly Business Review — {req.site}"
    else:
        payload = build_qbr_payload(
            db,
            current_quarter=req.current_quarter,
            previous_quarter=req.previous_quarter,
            site=req.site,
        )
        period_label = f"{req.current_quarter} vs {req.previous_quarter}"
        title = f"{req.current_quarter} Quarterly Business Review (vs {req.previous_quarter}) — {req.site}"

    review = BusinessReview(
        review_id=f"{rtype}-{uuid.uuid4().hex[:8].upper()}",
        review_type=rtype,
        title=title,
        period_label=period_label,
        site_scope=req.site,
        status="Draft",
        executive_summary=payload["executive_summary"],
        key_findings_json=json.dumps(payload["key_findings"]),
        recommended_actions_json=json.dumps(payload["recommended_actions"]),
        metrics_snapshot_json=json.dumps(payload["metrics"]),
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return _serialize_review(review)


@router.patch("/{review_id}")
def update_review(review_id: str, req: UpdateReviewRequest, db: Session = Depends(get_db)):
    review = db.query(BusinessReview).filter(BusinessReview.review_id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Business review not found.")

    if req.title is not None:
        review.title = req.title
    if req.executive_summary is not None:
        review.executive_summary = req.executive_summary
    if req.key_findings is not None:
        review.key_findings_json = json.dumps(req.key_findings)
    if req.recommended_actions is not None:
        review.recommended_actions_json = json.dumps(req.recommended_actions)
    if req.reviewer_name is not None:
        review.reviewer_name = req.reviewer_name
    if req.reviewer_notes is not None:
        review.reviewer_notes = req.reviewer_notes
    review.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(review)
    return _serialize_review(review)


@router.post("/{review_id}/decision")
def decide_review(review_id: str, req: ReviewDecisionRequest, db: Session = Depends(get_db)):
    if req.status not in {"Draft", "In Review", "Approved", "Changes Requested"}:
        raise HTTPException(status_code=400, detail="Invalid review status.")
    review = db.query(BusinessReview).filter(BusinessReview.review_id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Business review not found.")

    review.status = req.status
    review.reviewer_name = req.reviewer_name
    review.reviewer_notes = req.reviewer_notes
    review.updated_at = datetime.now(timezone.utc)
    if req.status == "Approved":
        review.approved_at = datetime.now(timezone.utc)
    elif req.status in {"Draft", "Changes Requested"}:
        review.approved_at = None
    db.commit()
    db.refresh(review)
    return _serialize_review(review)


@router.get("/{review_id}/export/pptx")
def export_pptx(review_id: str, db: Session = Depends(get_db)):
    review = db.query(BusinessReview).filter(BusinessReview.review_id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Business review not found.")
    data = generate_review_pptx(review)
    filename = f"FacilityIQ_{review.review_id}.pptx"
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{review_id}/export/pdf")
def export_pdf(review_id: str, db: Session = Depends(get_db)):
    review = db.query(BusinessReview).filter(BusinessReview.review_id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Business review not found.")
    data = generate_review_pdf(review)
    filename = f"FacilityIQ_{review.review_id}.pdf"
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
