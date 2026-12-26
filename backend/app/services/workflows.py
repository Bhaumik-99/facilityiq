from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models import Complaint, MaintenanceExpense, OperationalAlert
from app.services.analytics import compute_dashboard_summary, compute_vendor_scorecard


def evaluate_operational_alerts(db: Session, period: str) -> dict:
    """Deterministic workflow rules for SLA breaches, overdue high-priority tickets, cost spikes, and vendor SLA risk."""
    summary = compute_dashboard_summary(db, period, "All Sites")
    existing_keys = {a.alert_key for a in db.query(OperationalAlert.alert_key).all()}
    created = 0

    def _add_alert(alert_key: str, site: str, rule_type: str, severity: str, title: str, detail: str, evidence_ref: str, owner: str):
        nonlocal created
        if alert_key in existing_keys:
            return
        db.add(
            OperationalAlert(
                alert_key=alert_key,
                period=period,
                site=site,
                rule_type=rule_type,
                severity=severity,
                status="Open",
                title=title,
                detail=detail,
                evidence_ref=evidence_ref,
                owner=owner,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
        )
        existing_keys.add(alert_key)
        created += 1

    # Rule 1: Critical / High overdue open tickets with SLA breach
    overdue_critical = (
        db.query(Complaint)
        .filter(
            Complaint.period == period,
            Complaint.status != "Resolved",
            Complaint.priority.in_(["Critical", "High"]),
            Complaint.sla_breached.is_(True),
        )
        .order_by(Complaint.resolution_hours.desc())
        .limit(6)
        .all()
    )
    for t in overdue_critical:
        _add_alert(
            alert_key=f"OVERDUE-{t.ticket_id}",
            site=t.site,
            rule_type="OVERDUE_HIGH",
            severity="Critical" if t.priority == "Critical" else "High",
            title=f"Overdue {t.priority} {t.category} ticket ({t.ticket_id})",
            detail=(
                f"{t.summary}. Open for {t.resolution_hours:.1f}h against {t.sla_target_hours:.0f}h SLA target. "
                f"Assigned vendor: {t.vendor_name}."
            ),
            evidence_ref=t.ticket_id,
            owner=f"{t.site} FM Manager",
        )

    # Rule 2: Portfolio SLA breach volume threshold (> 8 breaches in a month)
    kpis = summary["kpis"]
    if kpis["sla_breaches"] >= 10:
        _add_alert(
            alert_key=f"SLA-CLUSTER-{period}",
            site="All Sites",
            rule_type="SLA_BREACH",
            severity="High",
            title=f"Monthly SLA breach threshold exceeded ({kpis['sla_breaches']} breaches)",
            detail=(
                f"{period} recorded {kpis['sla_breaches']} SLA breaches ({kpis['sla_compliance_pct']}% compliance, "
                f"{kpis['sla_compliance_delta_pts']:+.1f} pts MoM). Immediate vendor escalation recommended."
            ),
            evidence_ref=f"PERIOD:{period}",
            owner="Regional Operations Director",
        )

    # Rule 3: Unusual category cost spikes (> +8% vs budget OR > +10% MoM)
    for cat in summary["category_breakdown"]:
        if cat["variance_pct"] >= 8.0 or cat["mom_pct"] >= 10.0:
            _add_alert(
                alert_key=f"COST-SPIKE-{period}-{cat['category']}",
                site="All Sites",
                rule_type="COST_SPIKE",
                severity="High" if cat["variance_pct"] >= 12.0 else "Medium",
                title=f"Unusual {cat['category']} maintenance spend spike ({cat['variance_pct']:+.1f}% vs budget)",
                detail=(
                    f"{cat['category']} expenditure reached ${cat['spend_usd']:,.0f} vs ${cat['budget_usd']:,.0f} budget "
                    f"({cat['variance_usd']:+,.0f} USD; {cat['mom_pct']:+.1f}% MoM)."
                ),
                evidence_ref=f"CAT:{cat['category']}:{period}",
                owner="Commercial Finance Lead",
            )

    # Rule 4: Single emergency invoice outlier (> 1.4x budget)
    outliers = (
        db.query(MaintenanceExpense)
        .filter(MaintenanceExpense.period == period)
        .all()
    )
    for inv in outliers:
        if inv.budget_usd > 0 and (inv.amount_usd / inv.budget_usd) >= 1.38:
            over_pct = round(((inv.amount_usd - inv.budget_usd) / inv.budget_usd) * 100.0, 1)
            _add_alert(
                alert_key=f"INV-OUTLIER-{inv.invoice_id}",
                site=inv.site,
                rule_type="COST_SPIKE",
                severity="High",
                title=f"Invoice outlier {inv.invoice_id} (+{over_pct}% over line budget)",
                detail=(
                    f"{inv.vendor_name} billed ${inv.amount_usd:,.0f} vs ${inv.budget_usd:,.0f} budget at {inv.site} "
                    f"({inv.work_type}): {inv.description}."
                ),
                evidence_ref=inv.invoice_id,
                owner="Procurement & Finance",
            )

    # Rule 5: Vendor SLA underperformance below contractual target
    for v in compute_vendor_scorecard(db, period, "All Sites"):
        if v["total_tickets"] >= 5 and v["sla_compliance_pct"] < v["sla_target_pct"] - 2.0:
            _add_alert(
                alert_key=f"VENDOR-SLA-{period}-{v['vendor_name']}",
                site="All Sites",
                rule_type="VENDOR_SLA",
                severity="High" if v["sla_compliance_pct"] < v["sla_target_pct"] - 5.0 else "Medium",
                title=f"Vendor SLA shortfall: {v['vendor_name']} ({v['sla_compliance_pct']}%)",
                detail=(
                    f"{v['vendor_name']} achieved {v['sla_compliance_pct']}% SLA compliance vs {v['sla_target_pct']}% target "
                    f"({v['sla_breaches']} breaches across {v['total_tickets']} tickets; {v['open_tickets']} still open)."
                ),
                evidence_ref=v["vendor_name"],
                owner="Vendor Governance Manager",
            )

    db.commit()
    return {
        "period": period,
        "new_alerts_created": created,
        "total_open_alerts": db.query(OperationalAlert).filter(OperationalAlert.status.in_(["Open", "Escalated"])).count(),
    }
