from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.analytics import (
    compute_dashboard_summary,
    compute_qbr_comparison,
    get_available_periods,
    get_available_sites,
)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def dashboard_summary(
    period: str = Query(default="2025-12"),
    site: str = Query(default="All Sites"),
    db: Session = Depends(get_db),
):
    return compute_dashboard_summary(db, period=period, site=site)


@router.get("/qbr")
def qbr_comparison(
    current_quarter: str = Query(default="2025-Q4"),
    previous_quarter: str = Query(default="2025-Q3"),
    site: str = Query(default="All Sites"),
    db: Session = Depends(get_db),
):
    return compute_qbr_comparison(
        db,
        current_quarter=current_quarter,
        previous_quarter=previous_quarter,
        site=site,
    )


@router.get("/filters")
def dashboard_filters(db: Session = Depends(get_db)):
    return {
        "periods": get_available_periods(db),
        "sites": ["All Sites"] + get_available_sites(db),
    }
