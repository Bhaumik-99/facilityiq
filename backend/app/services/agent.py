from __future__ import annotations

import json
import re
import time
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Complaint, MaintenanceExpense
from app.services.analytics import (
    compute_dashboard_summary,
    compute_period_kpis,
    compute_qbr_comparison,
    compute_vendor_scorecard,
    get_available_periods,
    get_available_sites,
)
from app.services.rag import search_operational_documents


# ---------------------------------------------------------------------------
# Deterministic Database & RAG Tool Registry
# ---------------------------------------------------------------------------

def _tool_get_monthly_kpis(db: Session, period: str, site: str = "All Sites") -> dict[str, Any]:
    return compute_period_kpis(db, period, site)


def _tool_get_breached_and_open_tickets(
    db: Session,
    period: str,
    site: str = "All Sites",
    limit: int = 8,
) -> dict[str, Any]:
    q = db.query(Complaint).filter(Complaint.period == period)
    if site and site != "All Sites":
        q = q.filter(Complaint.site == site)
    tickets = q.filter((Complaint.sla_breached.is_(True)) | (Complaint.status != "Resolved")).all()
    tickets.sort(key=lambda t: (not t.sla_breached, t.priority != "Critical", t.priority != "High", -t.resolution_hours))
    top = tickets[:limit]
    return {
        "period": period,
        "site": site,
        "total_flagged": len(tickets),
        "tickets": [
            {
                "ticket_id": t.ticket_id,
                "site": t.site,
                "category": t.category,
                "priority": t.priority,
                "status": t.status,
                "vendor_name": t.vendor_name,
                "resolution_hours": t.resolution_hours,
                "sla_target_hours": t.sla_target_hours,
                "sla_breached": t.sla_breached,
                "summary": t.summary,
            }
            for t in top
        ],
    }


def _tool_get_expense_analysis(db: Session, period: str, site: str = "All Sites") -> dict[str, Any]:
    summary = compute_dashboard_summary(db, period, site)
    q = db.query(MaintenanceExpense).filter(MaintenanceExpense.period == period)
    if site and site != "All Sites":
        q = q.filter(MaintenanceExpense.site == site)
    invoices = sorted(q.all(), key=lambda x: x.amount_usd - x.budget_usd, reverse=True)[:5]
    return {
        "period": period,
        "site": site,
        "total_spend_usd": summary["kpis"]["maintenance_spend_usd"],
        "total_budget_usd": summary["kpis"]["maintenance_budget_usd"],
        "mom_pct": summary["kpis"]["maintenance_mom_pct"],
        "budget_variance_usd": summary["kpis"]["budget_variance_usd"],
        "budget_variance_pct": summary["kpis"]["budget_variance_pct"],
        "category_breakdown": summary["category_breakdown"],
        "top_variance_invoices": [
            {
                "invoice_id": inv.invoice_id,
                "site": inv.site,
                "category": inv.category,
                "vendor_name": inv.vendor_name,
                "work_type": inv.work_type,
                "amount_usd": inv.amount_usd,
                "budget_usd": inv.budget_usd,
                "variance_usd": round(inv.amount_usd - inv.budget_usd, 2),
                "description": inv.description,
            }
            for inv in invoices
        ],
    }


def _tool_get_vendor_performance(db: Session, period: str, site: str = "All Sites") -> dict[str, Any]:
    return {
        "period": period,
        "site": site,
        "vendors": compute_vendor_scorecard(db, period, site),
    }


def _tool_compare_quarters(
    db: Session,
    current_quarter: str = "2025-Q4",
    previous_quarter: str = "2025-Q3",
    site: str = "All Sites",
) -> dict[str, Any]:
    return compute_qbr_comparison(db, current_quarter, previous_quarter, site)


def _tool_search_operational_notes(
    db: Session,
    query: str,
    period: str | None = None,
    site: str = "All Sites",
) -> dict[str, Any]:
    return {
        "query": query,
        "documents": search_operational_documents(db, query=query, period=period, site=site, top_k=3),
    }


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_monthly_kpis",
            "description": "Compute deterministic monthly complaints, SLA compliance, maintenance spend, MoM variance, and energy KPIs.",
            "parameters": {
                "type": "object",
                "properties": {
                    "period": {"type": "string", "description": "Month in YYYY-MM format, e.g. 2025-12"},
                    "site": {"type": "string", "description": "Property name or 'All Sites'"},
                },
                "required": ["period"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_breached_and_open_tickets",
            "description": "Retrieve overdue, open, and SLA-breached facility complaints with ticket IDs and vendors.",
            "parameters": {
                "type": "object",
                "properties": {
                    "period": {"type": "string"},
                    "site": {"type": "string"},
                },
                "required": ["period"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_expense_analysis",
            "description": "Retrieve maintenance expenditure by category, budget variance, MoM change, and outlier invoices.",
            "parameters": {
                "type": "object",
                "properties": {
                    "period": {"type": "string"},
                    "site": {"type": "string"},
                },
                "required": ["period"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_vendor_performance",
            "description": "Retrieve vendor SLA compliance ranking, breach counts, average resolution time, and spend.",
            "parameters": {
                "type": "object",
                "properties": {
                    "period": {"type": "string"},
                    "site": {"type": "string"},
                },
                "required": ["period"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compare_quarters",
            "description": "Compare two quarters (e.g. 2025-Q4 vs 2025-Q3) for QBR trend and cost bridge analysis.",
            "parameters": {
                "type": "object",
                "properties": {
                    "current_quarter": {"type": "string"},
                    "previous_quarter": {"type": "string"},
                    "site": {"type": "string"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_operational_notes",
            "description": "Search ingested engineering RCAs, vendor audits, and PDF facility reports via RAG.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "period": {"type": "string"},
                    "site": {"type": "string"},
                },
                "required": ["query"],
            },
        },
    },
]


def _execute_tool(db: Session, name: str, args: dict[str, Any], default_period: str, default_site: str) -> dict[str, Any]:
    period = args.get("period") or default_period
    site = args.get("site") or default_site
    if name == "get_monthly_kpis":
        return _tool_get_monthly_kpis(db, period, site)
    if name == "get_breached_and_open_tickets":
        return _tool_get_breached_and_open_tickets(db, period, site)
    if name == "get_expense_analysis":
        return _tool_get_expense_analysis(db, period, site)
    if name == "get_vendor_performance":
        return _tool_get_vendor_performance(db, period, site)
    if name == "compare_quarters":
        return _tool_compare_quarters(
            db,
            args.get("current_quarter", "2025-Q4"),
            args.get("previous_quarter", "2025-Q3"),
            site,
        )
    if name == "search_operational_notes":
        return _tool_search_operational_notes(db, args.get("query", ""), period, site)
    return {"error": f"Unknown tool: {name}"}


def _infer_period_and_site(question: str, default_period: str, default_site: str, db: Session) -> tuple[str, str]:
    q_low = question.lower()
    periods = get_available_periods(db)
    sites = get_available_sites(db)

    chosen_period = default_period
    m = re.search(r"(202\d-\d{2})", question)
    if m and m.group(1) in periods:
        chosen_period = m.group(1)
    else:
        month_names = {
            "january": "01", "jan": "01", "february": "02", "feb": "02", "march": "03", "mar": "03",
            "july": "07", "jul": "07", "august": "08", "aug": "08", "september": "09", "sep": "09",
            "october": "10", "oct": "10", "november": "11", "nov": "11", "december": "12", "dec": "12",
        }
        for mname, mm in month_names.items():
            if re.search(rf"\b{mname}\b", q_low):
                for p in reversed(periods):
                    if p.endswith(f"-{mm}"):
                        chosen_period = p
                        break

    chosen_site = default_site
    for s in sites:
        if s.lower() in q_low or s.split()[0].lower() in q_low:
            chosen_site = s
            break

    return chosen_period, chosen_site


def _plan_deterministic_tools(question: str, period: str, site: str) -> list[tuple[str, dict[str, Any]]]:
    q = question.lower()
    calls: list[tuple[str, dict[str, Any]]] = []

    is_qbr = any(w in q for w in ["quarter", "qbr", "q4", "q3", "qoq", "quarterly"])
    is_expense = any(w in q for w in ["cost", "spend", "expense", "budget", "invoice", "variance", "expenditure", "opex"])
    is_vendor = any(w in q for w in ["vendor", "contractor", "supplier", "apex", "konelift", "voltgrid", "scorecard"])
    is_tickets = any(w in q for w in ["sla", "breach", "overdue", "open", "complaint", "ticket", "issue", "escalat"])
    is_energy = any(w in q for w in ["energy", "kwh", "utility", "power", "water", "carbon", "chiller"])

    if is_qbr:
        calls.append(("compare_quarters", {"current_quarter": "2025-Q4", "previous_quarter": "2025-Q3", "site": site}))
        calls.append(("search_operational_notes", {"query": question, "period": period, "site": site}))
        return calls

    calls.append(("get_monthly_kpis", {"period": period, "site": site}))
    if is_tickets or not (is_expense or is_vendor or is_energy):
        calls.append(("get_breached_and_open_tickets", {"period": period, "site": site}))
    if is_expense or not (is_vendor or is_energy):
        calls.append(("get_expense_analysis", {"period": period, "site": site}))
    if is_vendor or "issue" in q or "major" in q or "delayed" in q:
        calls.append(("get_vendor_performance", {"period": period, "site": site}))

    calls.append(("search_operational_notes", {"query": question, "period": period, "site": site}))
    return calls


def _synthesize_deterministic_answer(
    question: str,
    period: str,
    site: str,
    tool_results: dict[str, Any],
) -> tuple[str, list[str], list[dict[str, str]]]:
    lines: list[str] = []
    actions: list[str] = []
    evidence: list[dict[str, str]] = []

    if "compare_quarters" in tool_results:
        qbr = tool_results["compare_quarters"]
        c, p, d = qbr["current"], qbr["previous"], qbr["deltas"]
        lines.append(f"Quarterly Performance Comparison — {qbr['current_quarter']} vs {qbr['previous_quarter']} ({site}):")
        lines.append(
            f"- Complaints: {c['total_complaints']} in {qbr['current_quarter']} vs {p['total_complaints']} in {qbr['previous_quarter']} ({d['complaints_pct']:+.1f}% QoQ)."
        )
        lines.append(
            f"- SLA Compliance: {c['sla_compliance_pct']}% ({c['sla_breaches']} breaches, {d['sla_breaches_delta']:+d} vs prior quarter)."
        )
        lines.append(
            f"- Maintenance Spend: ${c['maintenance_spend_usd']:,.0f} vs ${p['maintenance_spend_usd']:,.0f} ({d['maintenance_spend_pct']:+.1f}% QoQ; {d['maintenance_spend_usd']:+,.0f} USD)."
        )
        lines.append(
            f"- Energy Consumption: {c['electricity_kwh']:,.0f} kWh ({d['electricity_kwh_pct']:+.1f}% QoQ; ${c['utility_cost_usd']:,.0f} utility cost)."
        )
        if qbr["category_bridge"]:
            top = qbr["category_bridge"][0]
            lines.append(
                f"- Top Cost Driver: {top['category']} increased by ${top['delta_usd']:+,.0f} ({top['delta_pct']:+.1f}% QoQ)."
            )
        actions = [
            "Generate and circulate the Q4 vs Q3 QBR executive pack for Account Director approval.",
            "Pre-stage critical HVAC and elevator spare parts at high-volume sites before Q1.",
            "Replicate Cyberjaya Tech Hub BMS chilled-water reset optimization across Singapore properties.",
        ]
    else:
        k = tool_results.get("get_monthly_kpis", {})
        if k:
            prev_label = k.get("previous_period") or "prior month"
            lines.append(f"Based on the verified {period} operational records ({site}):")
            lines.append(f"- {k['total_complaints']} complaints received ({k['complaints_mom_pct']:+.1f}% vs {prev_label}).")
            lines.append(f"- {k['resolved_complaints']} complaints resolved; {k['open_complaints']} remain open ({k['high_priority_open']} Critical/High priority).")
            lines.append(f"- {k['sla_breaches']} complaints breached SLA ({k['sla_compliance_pct']}% overall compliance; avg resolution {k['avg_resolution_hours']} hrs).")
            lines.append(
                f"- Maintenance expenditure reached ${k['maintenance_spend_usd']:,.0f}, "
                f"{'increasing' if k['maintenance_mom_pct'] >= 0 else 'decreasing'} by {abs(k['maintenance_mom_pct']):.1f}% vs {prev_label} "
                f"({k['budget_variance_pct']:+.1f}% vs ${k['maintenance_budget_usd']:,.0f} budget)."
            )
            if "energy" in question.lower() or "kwh" in question.lower() or "utility" in question.lower():
                lines.append(
                    f"- Electricity usage totaled {k['electricity_kwh']:,.0f} kWh ({k['electricity_mom_pct']:+.1f}% MoM) at ${k['utility_cost_usd']:,.0f} utility cost."
                )

        exp = tool_results.get("get_expense_analysis")
        if exp and exp.get("top_variance_invoices"):
            top_inv = exp["top_variance_invoices"][0]
            if top_inv["variance_usd"] > 0:
                lines.append(
                    f"- Primary Cost Outlier: {top_inv['invoice_id']} ({top_inv['site']}, {top_inv['category']} — {top_inv['vendor_name']}) "
                    f"at ${top_inv['amount_usd']:,.0f} vs ${top_inv['budget_usd']:,.0f} budget ({top_inv['description']})."
                )
            for inv in exp["top_variance_invoices"][:3]:
                evidence.append(
                    {
                        "type": "Invoice",
                        "ref": inv["invoice_id"],
                        "detail": f"{inv['site']} • {inv['category']} • ${inv['amount_usd']:,.0f} ({inv['variance_usd']:+,.0f} vs budget)",
                    }
                )

        vend = tool_results.get("get_vendor_performance")
        if vend and vend.get("vendors"):
            worst = vend["vendors"][0]
            lines.append(
                f"- Vendor Risk Spotlight: {worst['vendor_name']} posted {worst['sla_compliance_pct']}% SLA compliance "
                f"(target {worst['sla_target_pct']}%) with {worst['sla_breaches']} breaches and {worst['open_tickets']} open tickets."
            )

        tix = tool_results.get("get_breached_and_open_tickets")
        if tix and tix.get("tickets"):
            for t in tix["tickets"][:4]:
                evidence.append(
                    {
                        "type": "Work Order",
                        "ref": t["ticket_id"],
                        "detail": f"{t['site']} • {t['priority']} {t['category']} • {t['status']} ({t['resolution_hours']}h / {t['sla_target_hours']}h SLA)",
                    }
                )

        actions = [
            f"Escalate the {k.get('high_priority_open', 0)} overdue Critical/High complaints for same-day site resolution." if k else "Escalate overdue high-priority complaints.",
            "Review emergency maintenance expenditure and verify warranty/contract caps on outlier invoices.",
            (
                f"Follow up with {vend['vendors'][0]['vendor_name']} on delayed resolutions and on-site spare-parts staging."
                if vend and vend.get("vendors")
                else "Follow up with vendors responsible for SLA breaches."
            ),
        ]

    rag = tool_results.get("search_operational_notes")
    if rag and rag.get("documents"):
        top_doc = rag["documents"][0]
        lines.append(f"- Supporting Evidence ({top_doc['source_name']}): {top_doc['excerpt'][:240]}...")
        for doc in rag["documents"]:
            evidence.append(
                {
                    "type": doc["doc_type"],
                    "ref": doc["source_name"],
                    "detail": f"{doc['site']} ({doc['period']}) • relevance {doc['score']}",
                }
            )

    return "\n".join(lines), actions, evidence


def _try_openai_tool_calling(
    db: Session,
    question: str,
    period: str,
    site: str,
    api_key: str,
    model: str,
) -> dict[str, Any] | None:
    """Optional live OpenAI function-calling loop when OPENAI_API_KEY is configured."""
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "You are FacilityIQ, a precise commercial real estate operations analyst for an enterprise FM portfolio. "
                "NEVER invent numbers. Always invoke the provided Python database & RAG tools first, then present concise, "
                "factual, executive-ready answers citing exact numbers, ticket IDs, invoices, and documents. "
                f"Default context: period={period}, site={site}."
            ),
        },
        {"role": "user", "content": question},
    ]
    traces: list[dict[str, Any]] = []
    evidence: list[dict[str, str]] = []

    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json={"model": model, "messages": messages, "tools": TOOL_SCHEMAS, "tool_choice": "auto", "temperature": 0.1},
            )
            resp.raise_for_status()
            first = resp.json()["choices"][0]["message"]
            tool_calls = first.get("tool_calls") or []
            if not tool_calls:
                return None

            messages.append(first)
            for tc in tool_calls:
                fn_name = tc["function"]["name"]
                fn_args = json.loads(tc["function"].get("arguments") or "{}")
                t0 = time.perf_counter()
                result = _execute_tool(db, fn_name, fn_args, period, site)
                ms = round((time.perf_counter() - t0) * 1000, 1)
                traces.append({"tool": fn_name, "args": fn_args, "duration_ms": ms, "result_preview": result})
                messages.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(result)})

            resp2 = client.post(
                "https://api.openai.com/v1/chat/completions",
                headers=headers,
                json={"model": model, "messages": messages, "temperature": 0.1},
            )
            resp2.raise_for_status()
            final_text = resp2.json()["choices"][0]["message"]["content"]
            return {
                "mode": f"LLM Tool-Calling ({model})",
                "period": period,
                "site": site,
                "answer": final_text,
                "recommended_actions": [],
                "tool_trace": traces,
                "evidence": evidence,
            }
    except Exception:
        return None


def run_operations_agent(
    db: Session,
    question: str,
    period: str = "2025-12",
    site: str = "All Sites",
) -> dict[str, Any]:
    chosen_period, chosen_site = _infer_period_and_site(question, period, site, db)
    settings = get_settings()

    if settings.openai_api_key:
        llm_res = _try_openai_tool_calling(
            db, question, chosen_period, chosen_site, settings.openai_api_key, settings.openai_model
        )
        if llm_res:
            return llm_res

    # Deterministic multi-tool execution engine (100% Python-calculated KPIs + RAG)
    planned = _plan_deterministic_tools(question, chosen_period, chosen_site)
    tool_trace: list[dict[str, Any]] = []
    tool_results: dict[str, Any] = {}

    for tool_name, args in planned:
        t0 = time.perf_counter()
        result = _execute_tool(db, tool_name, args, chosen_period, chosen_site)
        ms = round((time.perf_counter() - t0) * 1000, 1)
        tool_results[tool_name] = result
        tool_trace.append(
            {
                "tool": tool_name,
                "args": args,
                "duration_ms": ms,
                "result_preview": result,
            }
        )

    answer, actions, evidence = _synthesize_deterministic_answer(
        question, chosen_period, chosen_site, tool_results
    )

    return {
        "mode": "Deterministic Python Tool Orchestrator",
        "period": chosen_period,
        "site": chosen_site,
        "answer": answer,
        "recommended_actions": actions,
        "tool_trace": tool_trace,
        "evidence": evidence,
    }
