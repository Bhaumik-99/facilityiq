from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import OperationalAlert
from app.services.workflows import evaluate_operational_alerts

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


class AlertStatusUpdate(BaseModel):
    status: str  # Open, Acknowledged, Escalated, Resolved


@router.get("")
def list_alerts(
    period: str | None = Query(default=None),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(OperationalAlert)
    if period and period != "All":
        q = q.filter(OperationalAlert.period == period)
    if status and status != "All":
        q = q.filter(OperationalAlert.status == status)
    rows = q.order_by(OperationalAlert.created_at.desc()).all()
    return {
        "alerts": [
            {
                "id": a.id,
                "alert_key": a.alert_key,
                "period": a.period,
                "site": a.site,
                "rule_type": a.rule_type,
                "severity": a.severity,
                "status": a.status,
                "title": a.title,
                "detail": a.detail,
                "evidence_ref": a.evidence_ref,
                "owner": a.owner,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in rows
        ]
    }


@router.post("/scan")
def run_alert_scan(period: str = Query(default="2025-12"), db: Session = Depends(get_db)):
    return evaluate_operational_alerts(db, period=period)


@router.patch("/{alert_id}")
def update_alert(alert_id: int, req: AlertStatusUpdate, db: Session = Depends(get_db)):
    if req.status not in {"Open", "Acknowledged", "Escalated", "Resolved"}:
        raise HTTPException(status_code=400, detail="Invalid alert status.")
    alert = db.query(OperationalAlert).filter(OperationalAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    alert.status = req.status
    alert.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": alert.id, "status": alert.status}
