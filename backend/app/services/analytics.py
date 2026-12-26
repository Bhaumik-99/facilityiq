from __future__ import annotations

from typing import Any
import pandas as pd
from sqlalchemy.orm import Session

from app.models import Complaint, EnergyRecord, MaintenanceExpense, VendorProfile

QUARTER_MONTHS = {
    "2025-Q3": ["2025-07", "2025-08", "2025-09"],
    "2025-Q4": ["2025-10", "2025-11", "2025-12"],
    "2026-Q1": ["2026-01", "2026-02", "2026-03"],
}


def get_available_periods(db: Session) -> list[str]:
    c_periods = {r[0] for r in db.query(Complaint.period).distinct().all() if r[0]}
    e_periods = {r[0] for r in db.query(MaintenanceExpense.period).distinct().all() if r[0]}
    u_periods = {r[0] for r in db.query(EnergyRecord.period).distinct().all() if r[0]}
    return sorted(c_periods | e_periods | u_periods)


def get_available_sites(db: Session) -> list[str]:
    c_sites = {r[0] for r in db.query(Complaint.site).distinct().all() if r[0]}
    e_sites = {r[0] for r in db.query(MaintenanceExpense.site).distinct().all() if r[0]}
    return sorted(c_sites | e_sites)


def previous_period(period: str, all_periods: list[str]) -> str | None:
    if period in all_periods:
        idx = all_periods.index(period)
        if idx > 0:
            return all_periods[idx - 1]
    year, month = int(period[:4]), int(period[5:7])
    if month == 1:
        return f"{year - 1}-12"
    return f"{year}-{month - 1:02d}"


def _complaints_df(db: Session, periods: list[str] | None = None, site: str | None = None) -> pd.DataFrame:
    q = db.query(Complaint)
    if periods:
        q = q.filter(Complaint.period.in_(periods))
    if site and site != "All Sites":
        q = q.filter(Complaint.site == site)
    rows = q.all()
    if not rows:
        return pd.DataFrame(
            columns=[
                "ticket_id", "period", "site", "region", "category", "priority",
                "status", "vendor_name", "reported_at", "resolved_at",
                "sla_target_hours", "resolution_hours", "sla_breached", "summary",
            ]
        )
    return pd.DataFrame(
        [
            {
                "ticket_id": r.ticket_id,
                "period": r.period,
                "site": r.site,
                "region": r.region,
                "category": r.category,
                "priority": r.priority,
                "status": r.status,
                "vendor_name": r.vendor_name,
                "reported_at": r.reported_at,
                "resolved_at": r.resolved_at,
                "sla_target_hours": r.sla_target_hours,
                "resolution_hours": r.resolution_hours,
                "sla_breached": bool(r.sla_breached),
                "summary": r.summary,
            }
            for r in rows
        ]
    )


def _expenses_df(db: Session, periods: list[str] | None = None, site: str | None = None) -> pd.DataFrame:
    q = db.query(MaintenanceExpense)
    if periods:
        q = q.filter(MaintenanceExpense.period.in_(periods))
    if site and site != "All Sites":
        q = q.filter(MaintenanceExpense.site == site)
    rows = q.all()
    if not rows:
        return pd.DataFrame(
            columns=[
                "invoice_id", "period", "site", "region", "category", "vendor_name",
                "work_type", "amount_usd", "budget_usd", "expense_date", "description",
            ]
        )
    return pd.DataFrame(
        [
            {
                "invoice_id": r.invoice_id,
                "period": r.period,
                "site": r.site,
                "region": r.region,
                "category": r.category,
                "vendor_name": r.vendor_name,
                "work_type": r.work_type,
                "amount_usd": float(r.amount_usd),
                "budget_usd": float(r.budget_usd),
                "expense_date": r.expense_date,
                "description": r.description,
            }
            for r in rows
        ]
    )


def _energy_df(db: Session, periods: list[str] | None = None, site: str | None = None) -> pd.DataFrame:
    q = db.query(EnergyRecord)
    if periods:
        q = q.filter(EnergyRecord.period.in_(periods))
    if site and site != "All Sites":
        q = q.filter(EnergyRecord.site == site)
    rows = q.all()
    if not rows:
        return pd.DataFrame(
            columns=["period", "site", "electricity_kwh", "water_m3", "utility_cost_usd", "occupancy_pct", "carbon_tons"]
        )
    return pd.DataFrame(
        [
            {
                "period": r.period,
                "site": r.site,
                "electricity_kwh": float(r.electricity_kwh),
                "water_m3": float(r.water_m3),
                "utility_cost_usd": float(r.utility_cost_usd),
                "occupancy_pct": float(r.occupancy_pct),
                "carbon_tons": float(r.carbon_tons),
            }
            for r in rows
        ]
    )


def _pct_change(current: float, previous: float) -> float:
    if previous == 0:
        return 0.0
    return round(((current - previous) / previous) * 100.0, 2)


def compute_period_kpis(db: Session, period: str, site: str = "All Sites") -> dict[str, Any]:
    all_periods = get_available_periods(db)
    prev_p = previous_period(period, all_periods)

    cdf = _complaints_df(db, [period], site)
    prev_cdf = _complaints_df(db, [prev_p], site) if prev_p else _complaints_df(db, [], site)

    edf = _expenses_df(db, [period], site)
    prev_edf = _expenses_df(db, [prev_p], site) if prev_p else _expenses_df(db, [], site)

    udf = _energy_df(db, [period], site)
    prev_udf = _energy_df(db, [prev_p], site) if prev_p else _energy_df(db, [], site)

    total_complaints = int(len(cdf))
    resolved_complaints = int((cdf["status"] == "Resolved").sum()) if total_complaints else 0
    open_complaints = int((cdf["status"] != "Resolved").sum()) if total_complaints else 0
    sla_breaches = int(cdf["sla_breached"].sum()) if total_complaints else 0
    sla_compliance_pct = round(((total_complaints - sla_breaches) / total_complaints) * 100.0, 1) if total_complaints else 100.0
    avg_resolution_hours = round(float(cdf["resolution_hours"].mean()), 1) if total_complaints else 0.0
    high_priority_open = (
        int(((cdf["status"] != "Resolved") & (cdf["priority"].isin(["Critical", "High"]))).sum())
        if total_complaints
        else 0
    )

    prev_total_complaints = int(len(prev_cdf))
    prev_sla_breaches = int(prev_cdf["sla_breached"].sum()) if prev_total_complaints else 0
    prev_sla_pct = (
        round(((prev_total_complaints - prev_sla_breaches) / prev_total_complaints) * 100.0, 1)
        if prev_total_complaints
        else 100.0
    )

    maint_spend = round(float(edf["amount_usd"].sum()), 2) if len(edf) else 0.0
    maint_budget = round(float(edf["budget_usd"].sum()), 2) if len(edf) else 0.0
    prev_maint_spend = round(float(prev_edf["amount_usd"].sum()), 2) if len(prev_edf) else 0.0
    budget_variance_usd = round(maint_spend - maint_budget, 2)
    budget_variance_pct = _pct_change(maint_spend, maint_budget)
    maint_mom_pct = _pct_change(maint_spend, prev_maint_spend)

    electricity_kwh = round(float(udf["electricity_kwh"].sum()), 1) if len(udf) else 0.0
    prev_kwh = round(float(prev_udf["electricity_kwh"].sum()), 1) if len(prev_udf) else 0.0
    utility_cost = round(float(udf["utility_cost_usd"].sum()), 2) if len(udf) else 0.0
    avg_occupancy = round(float(udf["occupancy_pct"].mean()), 1) if len(udf) else 0.0
    carbon_tons = round(float(udf["carbon_tons"].sum()), 2) if len(udf) else 0.0

    return {
        "period": period,
        "previous_period": prev_p,
        "site": site,
        "total_complaints": total_complaints,
        "complaints_mom_pct": _pct_change(total_complaints, prev_total_complaints),
        "resolved_complaints": resolved_complaints,
        "open_complaints": open_complaints,
        "high_priority_open": high_priority_open,
        "sla_breaches": sla_breaches,
        "sla_breaches_delta": sla_breaches - prev_sla_breaches,
        "sla_compliance_pct": sla_compliance_pct,
        "sla_compliance_delta_pts": round(sla_compliance_pct - prev_sla_pct, 1),
        "avg_resolution_hours": avg_resolution_hours,
        "maintenance_spend_usd": maint_spend,
        "maintenance_budget_usd": maint_budget,
        "previous_maintenance_spend_usd": prev_maint_spend,
        "maintenance_mom_pct": maint_mom_pct,
        "budget_variance_usd": budget_variance_usd,
        "budget_variance_pct": budget_variance_pct,
        "electricity_kwh": electricity_kwh,
        "electricity_mom_pct": _pct_change(electricity_kwh, prev_kwh),
        "utility_cost_usd": utility_cost,
        "avg_occupancy_pct": avg_occupancy,
        "carbon_tons": carbon_tons,
    }


def compute_dashboard_summary(db: Session, period: str, site: str = "All Sites") -> dict[str, Any]:
    all_periods = get_available_periods(db)
    all_sites = get_available_sites(db)
    if not period and all_periods:
        period = all_periods[-1]

    kpis = compute_period_kpis(db, period, site)

    # Monthly trend across available periods
    cdf_all = _complaints_df(db, all_periods, site)
    edf_all = _expenses_df(db, all_periods, site)
    udf_all = _energy_df(db, all_periods, site)

    monthly_trend = []
    for p in all_periods:
        c_p = cdf_all[cdf_all["period"] == p] if len(cdf_all) else cdf_all
        e_p = edf_all[edf_all["period"] == p] if len(edf_all) else edf_all
        u_p = udf_all[udf_all["period"] == p] if len(udf_all) else udf_all
        tot = int(len(c_p))
        breach = int(c_p["sla_breached"].sum()) if tot else 0
        monthly_trend.append(
            {
                "period": p,
                "complaints": tot,
                "resolved": int((c_p["status"] == "Resolved").sum()) if tot else 0,
                "open": int((c_p["status"] != "Resolved").sum()) if tot else 0,
                "sla_breaches": breach,
                "sla_compliance_pct": round(((tot - breach) / tot) * 100.0, 1) if tot else 100.0,
                "maintenance_spend_usd": round(float(e_p["amount_usd"].sum()), 2) if len(e_p) else 0.0,
                "maintenance_budget_usd": round(float(e_p["budget_usd"].sum()), 2) if len(e_p) else 0.0,
                "electricity_kwh": round(float(u_p["electricity_kwh"].sum()), 1) if len(u_p) else 0.0,
            }
        )

    # Category spend breakdown for selected period
    edf_p = edf_all[edf_all["period"] == period] if len(edf_all) else edf_all
    prev_p = kpis["previous_period"]
    edf_prev = edf_all[edf_all["period"] == prev_p] if (prev_p and len(edf_all)) else pd.DataFrame()
    category_breakdown = []
    if len(edf_p):
        grouped = edf_p.groupby("category", as_index=False)[["amount_usd", "budget_usd"]].sum()
        prev_map = (
            edf_prev.groupby("category")["amount_usd"].sum().to_dict() if len(edf_prev) else {}
        )
        for _, row in grouped.sort_values("amount_usd", ascending=False).iterrows():
            cat = str(row["category"])
            amt = round(float(row["amount_usd"]), 2)
            bgt = round(float(row["budget_usd"]), 2)
            prev_amt = float(prev_map.get(cat, 0.0))
            category_breakdown.append(
                {
                    "category": cat,
                    "spend_usd": amt,
                    "budget_usd": bgt,
                    "variance_usd": round(amt - bgt, 2),
                    "variance_pct": _pct_change(amt, bgt),
                    "mom_pct": _pct_change(amt, prev_amt),
                }
            )

    # Vendor scorecard for selected period
    vendor_scorecard = compute_vendor_scorecard(db, period, site)

    # Site matrix for selected period (always across all sites for comparison)
    site_matrix = compute_site_matrix(db, period)

    # Top open / breached complaints
    cdf_p = cdf_all[cdf_all["period"] == period] if len(cdf_all) else cdf_all
    priority_issues = []
    if len(cdf_p):
        flagged = cdf_p[(cdf_p["sla_breached"]) | (cdf_p["status"] != "Resolved")].copy()
        priority_rank = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
        flagged["p_rank"] = flagged["priority"].map(lambda x: priority_rank.get(x, 4))
        flagged = flagged.sort_values(["sla_breached", "p_rank", "resolution_hours"], ascending=[False, True, False])
        priority_issues = flagged.drop(columns=["p_rank"]).head(15).to_dict(orient="records")

    return {
        "available_periods": all_periods,
        "available_sites": ["All Sites"] + all_sites,
        "kpis": kpis,
        "monthly_trend": monthly_trend,
        "category_breakdown": category_breakdown,
        "vendor_scorecard": vendor_scorecard,
        "site_matrix": site_matrix,
        "priority_issues": priority_issues,
    }


def compute_vendor_scorecard(db: Session, period: str, site: str = "All Sites") -> list[dict[str, Any]]:
    cdf = _complaints_df(db, [period], site)
    edf = _expenses_df(db, [period], site)
    profiles = {v.vendor_name: v for v in db.query(VendorProfile).all()}

    vendors = sorted(set(cdf["vendor_name"].unique().tolist() if len(cdf) else []) | set(edf["vendor_name"].unique().tolist() if len(edf) else []))
    rows = []
    for vname in vendors:
        vc = cdf[cdf["vendor_name"] == vname] if len(cdf) else cdf
        ve = edf[edf["vendor_name"] == vname] if len(edf) else edf
        total = int(len(vc))
        breaches = int(vc["sla_breached"].sum()) if total else 0
        open_cnt = int((vc["status"] != "Resolved").sum()) if total else 0
        sla_pct = round(((total - breaches) / total) * 100.0, 1) if total else 100.0
        avg_hrs = round(float(vc["resolution_hours"].mean()), 1) if total else 0.0
        spend = round(float(ve["amount_usd"].sum()), 2) if len(ve) else 0.0
        prof = profiles.get(vname)
        target_sla = prof.sla_commitment_pct if prof else 92.0
        rows.append(
            {
                "vendor_name": vname,
                "service_line": prof.service_line if prof else (str(vc["category"].iloc[0]) if total else "General"),
                "contract_tier": prof.contract_tier if prof else "Tier 2",
                "total_tickets": total,
                "open_tickets": open_cnt,
                "sla_breaches": breaches,
                "sla_compliance_pct": sla_pct,
                "sla_target_pct": target_sla,
                "status": "At Risk" if sla_pct < target_sla - 4 else ("Watch" if sla_pct < target_sla else "On Target"),
                "avg_resolution_hours": avg_hrs,
                "spend_usd": spend,
            }
        )
    rows.sort(key=lambda r: (r["sla_compliance_pct"], -r["sla_breaches"]))
    return rows


def compute_site_matrix(db: Session, period: str) -> list[dict[str, Any]]:
    sites = get_available_sites(db)
    cdf = _complaints_df(db, [period], "All Sites")
    edf = _expenses_df(db, [period], "All Sites")
    udf = _energy_df(db, [period], "All Sites")
    rows = []
    for s in sites:
        sc = cdf[cdf["site"] == s] if len(cdf) else cdf
        se = edf[edf["site"] == s] if len(edf) else edf
        su = udf[udf["site"] == s] if len(udf) else udf
        tot = int(len(sc))
        breach = int(sc["sla_breached"].sum()) if tot else 0
        open_cnt = int((sc["status"] != "Resolved").sum()) if tot else 0
        spend = round(float(se["amount_usd"].sum()), 2) if len(se) else 0.0
        budget = round(float(se["budget_usd"].sum()), 2) if len(se) else 0.0
        rows.append(
            {
                "site": s,
                "region": str(sc["region"].iloc[0]) if tot else "APAC",
                "complaints": tot,
                "open_complaints": open_cnt,
                "sla_breaches": breach,
                "sla_compliance_pct": round(((tot - breach) / tot) * 100.0, 1) if tot else 100.0,
                "maintenance_spend_usd": spend,
                "budget_variance_pct": _pct_change(spend, budget),
                "electricity_kwh": round(float(su["electricity_kwh"].sum()), 1) if len(su) else 0.0,
            }
        )
    rows.sort(key=lambda r: r["sla_compliance_pct"])
    return rows


def compute_quarter_kpis(db: Session, quarter: str, site: str = "All Sites") -> dict[str, Any]:
    months = QUARTER_MONTHS.get(quarter, ["2025-10", "2025-11", "2025-12"])
    cdf = _complaints_df(db, months, site)
    edf = _expenses_df(db, months, site)
    udf = _energy_df(db, months, site)
    tot = int(len(cdf))
    resolved = int((cdf["status"] == "Resolved").sum()) if tot else 0
    open_cnt = int((cdf["status"] != "Resolved").sum()) if tot else 0
    breach = int(cdf["sla_breached"].sum()) if tot else 0
    spend = round(float(edf["amount_usd"].sum()), 2) if len(edf) else 0.0
    budget = round(float(edf["budget_usd"].sum()), 2) if len(edf) else 0.0
    kwh = round(float(udf["electricity_kwh"].sum()), 1) if len(udf) else 0.0
    util_cost = round(float(udf["utility_cost_usd"].sum()), 2) if len(udf) else 0.0
    return {
        "quarter": quarter,
        "months": months,
        "total_complaints": tot,
        "resolved_complaints": resolved,
        "open_complaints": open_cnt,
        "sla_breaches": breach,
        "sla_compliance_pct": round(((tot - breach) / tot) * 100.0, 1) if tot else 100.0,
        "avg_resolution_hours": round(float(cdf["resolution_hours"].mean()), 1) if tot else 0.0,
        "maintenance_spend_usd": spend,
        "maintenance_budget_usd": budget,
        "budget_variance_usd": round(spend - budget, 2),
        "budget_variance_pct": _pct_change(spend, budget),
        "electricity_kwh": kwh,
        "utility_cost_usd": util_cost,
    }


def compute_qbr_comparison(
    db: Session,
    current_quarter: str = "2025-Q4",
    previous_quarter: str = "2025-Q3",
    site: str = "All Sites",
) -> dict[str, Any]:
    curr = compute_quarter_kpis(db, current_quarter, site)
    prev = compute_quarter_kpis(db, previous_quarter, site)

    curr_months = QUARTER_MONTHS.get(current_quarter, [])
    prev_months = QUARTER_MONTHS.get(previous_quarter, [])
    edf_c = _expenses_df(db, curr_months, site)
    edf_p = _expenses_df(db, prev_months, site)

    cats = sorted(
        set(edf_c["category"].unique().tolist() if len(edf_c) else [])
        | set(edf_p["category"].unique().tolist() if len(edf_p) else [])
    )
    category_bridge = []
    for cat in cats:
        c_val = round(float(edf_c[edf_c["category"] == cat]["amount_usd"].sum()), 2) if len(edf_c) else 0.0
        p_val = round(float(edf_p[edf_p["category"] == cat]["amount_usd"].sum()), 2) if len(edf_p) else 0.0
        category_bridge.append(
            {
                "category": cat,
                "current_usd": c_val,
                "previous_usd": p_val,
                "delta_usd": round(c_val - p_val, 2),
                "delta_pct": _pct_change(c_val, p_val),
            }
        )
    category_bridge.sort(key=lambda x: x["delta_usd"], reverse=True)

    return {
        "current_quarter": current_quarter,
        "previous_quarter": previous_quarter,
        "site": site,
        "current": curr,
        "previous": prev,
        "deltas": {
            "complaints_pct": _pct_change(curr["total_complaints"], prev["total_complaints"]),
            "sla_breaches_delta": curr["sla_breaches"] - prev["sla_breaches"],
            "sla_compliance_delta_pts": round(curr["sla_compliance_pct"] - prev["sla_compliance_pct"], 1),
            "maintenance_spend_pct": _pct_change(curr["maintenance_spend_usd"], prev["maintenance_spend_usd"]),
            "maintenance_spend_usd": round(curr["maintenance_spend_usd"] - prev["maintenance_spend_usd"], 2),
            "electricity_kwh_pct": _pct_change(curr["electricity_kwh"], prev["electricity_kwh"]),
        },
        "category_bridge": category_bridge,
    }


def build_mbr_payload(db: Session, period: str, site: str = "All Sites") -> dict[str, Any]:
    summary = compute_dashboard_summary(db, period, site)
    k = summary["kpis"]
    vendors = summary["vendor_scorecard"]
    cats = summary["category_breakdown"]
    top_cat = max(cats, key=lambda c: c["variance_usd"]) if cats else None
    worst_vendor = vendors[0] if vendors else None

    exec_summary = (
        f"In {period} ({site}), facilities teams logged {k['total_complaints']} operational complaints "
        f"({k['resolved_complaints']} resolved, {k['open_complaints']} remaining open) with {k['sla_breaches']} SLA breaches "
        f"({k['sla_compliance_pct']}% SLA compliance). Total maintenance expenditure reached "
        f"${k['maintenance_spend_usd']:,.0f}, a {k['maintenance_mom_pct']:+.1f}% change vs {k['previous_period']} "
        f"and {k['budget_variance_pct']:+.1f}% against monthly budget (${k['maintenance_budget_usd']:,.0f})."
    )

    findings = [
        f"Complaint volume moved {k['complaints_mom_pct']:+.1f}% MoM ({k['total_complaints']} total; {k['high_priority_open']} high/critical tickets still open).",
        f"SLA compliance stands at {k['sla_compliance_pct']}% ({k['sla_compliance_delta_pts']:+.1f} pts MoM) with average resolution time of {k['avg_resolution_hours']} hrs.",
    ]
    if top_cat:
        findings.append(
            f"Primary OpEx variance driver: {top_cat['category']} at ${top_cat['spend_usd']:,.0f} "
            f"({top_cat['variance_pct']:+.1f}% vs budget, {top_cat['mom_pct']:+.1f}% MoM)."
        )
    if worst_vendor:
        findings.append(
            f"Lowest vendor SLA adherence: {worst_vendor['vendor_name']} ({worst_vendor['sla_compliance_pct']}% vs "
            f"{worst_vendor['sla_target_pct']}% contract commitment, {worst_vendor['sla_breaches']} breaches)."
        )

    actions = [
        f"Escalate all {k['high_priority_open']} open Critical/High work orders and enforce daily closure standups until backlog drops below 10.",
        (
            f"Conduct cost audit with {top_cat['category']} vendor on emergency work orders exceeding budget by ${top_cat['variance_usd']:,.0f}."
            if top_cat and top_cat["variance_usd"] > 0
            else "Maintain preventive maintenance ratio above 70% to protect Q1 OpEx baseline."
        ),
        (
            f"Issue formal SLA remediation notice to {worst_vendor['vendor_name']} and verify on-site critical spares buffer."
            if worst_vendor and worst_vendor["sla_compliance_pct"] < worst_vendor["sla_target_pct"]
            else "Continue quarterly vendor governance reviews across Tier 1 contractors."
        ),
        "Review BMS chilled-water setpoints and after-hours HVAC schedules to curb utility consumption growth.",
    ]

    return {
        "executive_summary": exec_summary,
        "key_findings": findings,
        "recommended_actions": actions,
        "metrics": {
            "kpis": k,
            "category_breakdown": cats,
            "vendor_scorecard": vendors,
            "site_matrix": summary["site_matrix"],
            "monthly_trend": summary["monthly_trend"],
            "priority_issues": summary["priority_issues"][:8],
        },
    }


def build_qbr_payload(
    db: Session,
    current_quarter: str = "2025-Q4",
    previous_quarter: str = "2025-Q3",
    site: str = "All Sites",
) -> dict[str, Any]:
    qbr = compute_qbr_comparison(db, current_quarter, previous_quarter, site)
    c = qbr["current"]
    p = qbr["previous"]
    d = qbr["deltas"]
    top_driver = qbr["category_bridge"][0] if qbr["category_bridge"] else None

    exec_summary = (
        f"Across {current_quarter} ({site}), portfolio work-order demand reached {c['total_complaints']} tickets "
        f"({d['complaints_pct']:+.1f}% vs {previous_quarter}'s {p['total_complaints']}), while SLA compliance shifted "
        f"{d['sla_compliance_delta_pts']:+.1f} pts to {c['sla_compliance_pct']}% ({c['sla_breaches']} total breaches). "
        f"Quarterly maintenance expenditure totaled ${c['maintenance_spend_usd']:,.0f}, up {d['maintenance_spend_pct']:+.1f}% "
        f"(${d['maintenance_spend_usd']:+,.0f}) QoQ and {c['budget_variance_pct']:+.1f}% vs budget."
    )

    findings = [
        f"Quarterly complaint volume grew by {c['total_complaints'] - p['total_complaints']:+d} tickets ({d['complaints_pct']:+.1f}% QoQ), concentrated in late-quarter peak operations.",
        f"SLA breaches increased by {d['sla_breaches_delta']:+d} QoQ ({p['sla_breaches']} in {previous_quarter} -> {c['sla_breaches']} in {current_quarter}).",
        (
            f"Largest quarterly cost bridge driver: {top_driver['category']} ({top_driver['delta_usd']:+,.0f} USD, {top_driver['delta_pct']:+.1f}% QoQ)."
            if top_driver
            else "Maintenance categories tracked within tolerance."
        ),
        f"Portfolio electricity demand moved {d['electricity_kwh_pct']:+.1f}% QoQ to {c['electricity_kwh']:,.0f} kWh (${c['utility_cost_usd']:,.0f} utility spend).",
    ]

    actions = [
        "Pre-stage critical HVAC and elevator spare parts at Singapore flagship properties before Q1 peak load.",
        "Renegotiate emergency call-out rate caps and SLA penalty credits during Q1 Tier 1 vendor renewals.",
        "Replicate Cyberjaya Tech Hub BMS chilled-water optimization across Marina Bay Tower and One Raffles Place.",
        "Approve targeted Q1 CapEx replacement for aging MDF UPS battery strings identified in BGC thermography audit.",
    ]

    return {
        "executive_summary": exec_summary,
        "key_findings": findings,
        "recommended_actions": actions,
        "metrics": qbr,
    }
