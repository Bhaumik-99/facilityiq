from __future__ import annotations

import io
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.models import (
    Complaint,
    DocumentChunk,
    EnergyRecord,
    IngestionBatch,
    MaintenanceExpense,
)
from app.services.workflows import evaluate_operational_alerts

VALID_PRIORITIES = {"Critical", "High", "Medium", "Low"}
VALID_STATUSES = {"Resolved", "Open", "In Progress", "Escalated"}
SLA_DEFAULTS = {"Critical": 4.0, "High": 8.0, "Medium": 24.0, "Low": 48.0}


def _norm_col(col: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(col).strip().lower()).strip("_")


def _detect_dataset_type(columns: set[str]) -> str:
    if {"ticket_id", "category"} <= columns or "complaint_id" in columns or "sla_breached" in columns:
        return "complaints"
    if {"invoice_id", "amount_usd"} <= columns or "amount" in columns or "budget_usd" in columns:
        return "expenses"
    if "electricity_kwh" in columns or "utility_cost_usd" in columns or "water_m3" in columns:
        return "energy"
    return "unknown"


def _normalize_period(val: Any) -> str | None:
    if val is None or pd.isna(val):
        return None
    s = str(val).strip()
    m = re.match(r"^(\d{4})[-/](\d{1,2})", s)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}"
    return None


def _parse_bool(val: Any) -> bool | None:
    if val is None or pd.isna(val):
        return None
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s in {"true", "yes", "1", "y", "breached"}:
        return True
    if s in {"false", "no", "0", "n", "met"}:
        return False
    return None


def _validate_complaints_df(df: pd.DataFrame, existing_ids: set[str]) -> tuple[list[dict], list[dict], dict]:
    df = df.copy()
    df.columns = [_norm_col(c) for c in df.columns]
    # Alias support
    rename_map = {
        "complaint_id": "ticket_id",
        "work_order_id": "ticket_id",
        "building": "site",
        "property": "site",
        "vendor": "vendor_name",
        "hours": "resolution_hours",
        "sla_hours": "sla_target_hours",
        "description": "summary",
        "month": "period",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns and v not in df.columns})

    valid_rows: list[dict] = []
    issues: list[dict] = []
    seen_in_file: set[str] = set()
    dup_count = 0
    err_count = 0
    warn_count = 0

    for idx, row in df.iterrows():
        row_num = int(idx) + 2
        ticket_id = str(row.get("ticket_id", "")).strip() if pd.notna(row.get("ticket_id")) else ""
        if not ticket_id:
            err_count += 1
            issues.append({"row": row_num, "field": "ticket_id", "severity": "Error", "message": "Missing required ticket_id; row skipped."})
            continue

        if ticket_id in seen_in_file or ticket_id in existing_ids:
            dup_count += 1
            issues.append({"row": row_num, "field": "ticket_id", "severity": "Warning", "message": f"Duplicate ticket_id '{ticket_id}' detected; deduplicated."})
            continue
        seen_in_file.add(ticket_id)

        period = _normalize_period(row.get("period") or row.get("reported_at"))
        if not period:
            err_count += 1
            issues.append({"row": row_num, "field": "period", "severity": "Error", "message": f"Invalid or missing period for {ticket_id}; expected YYYY-MM."})
            continue

        site = str(row.get("site", "")).strip() if pd.notna(row.get("site")) else ""
        if not site:
            err_count += 1
            issues.append({"row": row_num, "field": "site", "severity": "Error", "message": f"Missing property/site name for {ticket_id}."})
            continue

        category = str(row.get("category", "General")).strip() if pd.notna(row.get("category")) else "General"
        vendor = str(row.get("vendor_name", "")).strip() if pd.notna(row.get("vendor_name")) else ""
        if not vendor:
            warn_count += 1
            vendor = "Unassigned Vendor"
            issues.append({"row": row_num, "field": "vendor_name", "severity": "Warning", "message": f"Missing vendor on {ticket_id}; auto-filled as 'Unassigned Vendor'."})

        raw_priority = str(row.get("priority", "Medium")).strip().title() if pd.notna(row.get("priority")) else "Medium"
        if raw_priority not in VALID_PRIORITIES:
            warn_count += 1
            issues.append({"row": row_num, "field": "priority", "severity": "Warning", "message": f"Inconsistent priority '{raw_priority}' on {ticket_id}; normalized to 'Medium'."})
            raw_priority = "Medium"

        raw_status = str(row.get("status", "Open")).strip().title() if pd.notna(row.get("status")) else "Open"
        if raw_status == "Closed":
            raw_status = "Resolved"
        if raw_status not in VALID_STATUSES:
            warn_count += 1
            issues.append({"row": row_num, "field": "status", "severity": "Warning", "message": f"Inconsistent status '{raw_status}' on {ticket_id}; normalized to 'Open'."})
            raw_status = "Open"

        sla_target = float(row.get("sla_target_hours")) if pd.notna(row.get("sla_target_hours")) else SLA_DEFAULTS[raw_priority]
        try:
            res_hours = float(row.get("resolution_hours")) if pd.notna(row.get("resolution_hours")) else 0.0
        except (ValueError, TypeError):
            res_hours = 0.0
        if res_hours < 0:
            warn_count += 1
            issues.append({"row": row_num, "field": "resolution_hours", "severity": "Warning", "message": f"Negative resolution_hours ({res_hours}) on {ticket_id}; clamped to 0."})
            res_hours = 0.0

        parsed_breach = _parse_bool(row.get("sla_breached"))
        computed_breach = res_hours > sla_target
        if parsed_breach is not None and parsed_breach != computed_breach and res_hours > 0:
            warn_count += 1
            issues.append({
                "row": row_num,
                "field": "sla_breached",
                "severity": "Warning",
                "message": f"SLA flag mismatch on {ticket_id} ({res_hours}h vs {sla_target}h target); recalculated deterministically.",
            })
            sla_breached = computed_breach
        else:
            sla_breached = parsed_breach if parsed_breach is not None else computed_breach

        valid_rows.append(
            {
                "ticket_id": ticket_id,
                "period": period,
                "site": site,
                "region": str(row.get("region", "APAC")).strip() if pd.notna(row.get("region")) else "APAC",
                "category": category,
                "priority": raw_priority,
                "status": raw_status,
                "vendor_name": vendor,
                "reported_at": str(row.get("reported_at", f"{period}-15 09:00")),
                "resolved_at": str(row.get("resolved_at")) if pd.notna(row.get("resolved_at")) else None,
                "sla_target_hours": round(sla_target, 1),
                "resolution_hours": round(res_hours, 1),
                "sla_breached": bool(sla_breached),
                "summary": str(row.get("summary", f"{category} operational request")).strip() if pd.notna(row.get("summary")) else f"{category} operational request",
            }
        )

    stats = {
        "total_rows": int(len(df)),
        "valid_rows": len(valid_rows),
        "duplicate_rows": dup_count,
        "error_rows": err_count,
        "warning_rows": warn_count,
    }
    return valid_rows, issues, stats


def _validate_expenses_df(df: pd.DataFrame, existing_ids: set[str]) -> tuple[list[dict], list[dict], dict]:
    df = df.copy()
    df.columns = [_norm_col(c) for c in df.columns]
    rename_map = {
        "amount": "amount_usd",
        "spend_usd": "amount_usd",
        "cost_usd": "amount_usd",
        "budget": "budget_usd",
        "vendor": "vendor_name",
        "building": "site",
        "property": "site",
        "month": "period",
        "date": "expense_date",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns and v not in df.columns})

    valid_rows: list[dict] = []
    issues: list[dict] = []
    seen: set[str] = set()
    dup_count = 0
    err_count = 0
    warn_count = 0

    for idx, row in df.iterrows():
        row_num = int(idx) + 2
        inv_id = str(row.get("invoice_id", "")).strip() if pd.notna(row.get("invoice_id")) else ""
        if not inv_id:
            err_count += 1
            issues.append({"row": row_num, "field": "invoice_id", "severity": "Error", "message": "Missing required invoice_id; row skipped."})
            continue
        if inv_id in seen or inv_id in existing_ids:
            dup_count += 1
            issues.append({"row": row_num, "field": "invoice_id", "severity": "Warning", "message": f"Duplicate invoice_id '{inv_id}' detected; deduplicated."})
            continue
        seen.add(inv_id)

        period = _normalize_period(row.get("period") or row.get("expense_date"))
        if not period:
            err_count += 1
            issues.append({"row": row_num, "field": "period", "severity": "Error", "message": f"Missing/invalid period on {inv_id}."})
            continue

        site = str(row.get("site", "")).strip() if pd.notna(row.get("site")) else ""
        if not site:
            err_count += 1
            issues.append({"row": row_num, "field": "site", "severity": "Error", "message": f"Missing site on {inv_id}."})
            continue

        try:
            amt = float(row.get("amount_usd"))
        except (ValueError, TypeError):
            err_count += 1
            issues.append({"row": row_num, "field": "amount_usd", "severity": "Error", "message": f"Non-numeric amount on {inv_id}; row skipped."})
            continue

        if pd.isna(amt) or amt <= 0:
            err_count += 1
            issues.append({"row": row_num, "field": "amount_usd", "severity": "Error", "message": f"Invalid non-positive amount ({amt}) on {inv_id}; row rejected."})
            continue

        try:
            budget = float(row.get("budget_usd")) if pd.notna(row.get("budget_usd")) else round(amt * 0.95, 2)
        except (ValueError, TypeError):
            budget = round(amt * 0.95, 2)
            warn_count += 1
            issues.append({"row": row_num, "field": "budget_usd", "severity": "Warning", "message": f"Missing budget_usd on {inv_id}; estimated from baseline."})

        vendor = str(row.get("vendor_name", "")).strip() if pd.notna(row.get("vendor_name")) else ""
        if not vendor:
            warn_count += 1
            vendor = "Unassigned Vendor"
            issues.append({"row": row_num, "field": "vendor_name", "severity": "Warning", "message": f"Missing vendor_name on {inv_id}; auto-filled."})

        valid_rows.append(
            {
                "invoice_id": inv_id,
                "period": period,
                "site": site,
                "region": str(row.get("region", "APAC")).strip() if pd.notna(row.get("region")) else "APAC",
                "category": str(row.get("category", "General")).strip() if pd.notna(row.get("category")) else "General",
                "vendor_name": vendor,
                "work_type": str(row.get("work_type", "Preventive")).strip().title() if pd.notna(row.get("work_type")) else "Preventive",
                "amount_usd": round(amt, 2),
                "budget_usd": round(budget, 2),
                "expense_date": str(row.get("expense_date", f"{period}-15")),
                "description": str(row.get("description", "Facility maintenance invoice")).strip() if pd.notna(row.get("description")) else "Facility maintenance invoice",
            }
        )

    stats = {
        "total_rows": int(len(df)),
        "valid_rows": len(valid_rows),
        "duplicate_rows": dup_count,
        "error_rows": err_count,
        "warning_rows": warn_count,
    }
    return valid_rows, issues, stats


def _validate_energy_df(df: pd.DataFrame, existing_keys: set[str]) -> tuple[list[dict], list[dict], dict]:
    df = df.copy()
    df.columns = [_norm_col(c) for c in df.columns]
    rename_map = {"building": "site", "property": "site", "month": "period", "kwh": "electricity_kwh"}
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns and v not in df.columns})

    valid_rows: list[dict] = []
    issues: list[dict] = []
    seen: set[str] = set()
    dup_count = 0
    err_count = 0
    warn_count = 0

    for idx, row in df.iterrows():
        row_num = int(idx) + 2
        period = _normalize_period(row.get("period"))
        site = str(row.get("site", "")).strip() if pd.notna(row.get("site")) else ""
        if not period or not site:
            err_count += 1
            issues.append({"row": row_num, "field": "period/site", "severity": "Error", "message": "Missing period or site in energy record."})
            continue
        rkey = f"ENG-{period}-{site}"
        if rkey in seen or rkey in existing_keys:
            dup_count += 1
            issues.append({"row": row_num, "field": "record_key", "severity": "Warning", "message": f"Duplicate energy record for {site} ({period}); skipped."})
            continue
        seen.add(rkey)

        try:
            kwh = float(row.get("electricity_kwh", 0))
            water = float(row.get("water_m3", 0)) if pd.notna(row.get("water_m3")) else 0.0
            cost = float(row.get("utility_cost_usd", 0)) if pd.notna(row.get("utility_cost_usd")) else round(kwh * 0.19, 2)
            occ = float(row.get("occupancy_pct", 82.0)) if pd.notna(row.get("occupancy_pct")) else 82.0
        except (ValueError, TypeError):
            err_count += 1
            issues.append({"row": row_num, "field": "electricity_kwh", "severity": "Error", "message": f"Invalid numeric utility reading for {site}."})
            continue

        if kwh <= 0:
            err_count += 1
            issues.append({"row": row_num, "field": "electricity_kwh", "severity": "Error", "message": f"Non-positive kWh reading ({kwh}) for {site}."})
            continue

        if occ > 100 or occ < 0:
            warn_count += 1
            occ = max(0.0, min(100.0, occ))
            issues.append({"row": row_num, "field": "occupancy_pct", "severity": "Warning", "message": f"Out-of-bounds occupancy_pct on {site}; clamped to {occ}%."})

        valid_rows.append(
            {
                "record_key": rkey,
                "period": period,
                "site": site,
                "electricity_kwh": round(kwh, 1),
                "water_m3": round(water, 1),
                "utility_cost_usd": round(cost, 2),
                "occupancy_pct": round(occ, 1),
                "carbon_tons": round(kwh * 0.000408, 2),
            }
        )

    stats = {
        "total_rows": int(len(df)),
        "valid_rows": len(valid_rows),
        "duplicate_rows": dup_count,
        "error_rows": err_count,
        "warning_rows": warn_count,
    }
    return valid_rows, issues, stats


def ingest_uploaded_file(db: Session, filename: str, content: bytes) -> dict[str, Any]:
    lower = filename.lower()
    batch_id = f"ING-{uuid.uuid4().hex[:8].upper()}"

    # PDF ingestion -> extract text into RAG DocumentChunks
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))
        pages_text = [p.extract_text() or "" for p in reader.pages]
        full_text = "\n\n".join(t.strip() for t in pages_text if t.strip())
        if not full_text:
            full_text = f"Uploaded PDF facility report: {filename} (no selectable text extracted)."
        # Chunk into ~900-char blocks
        chunks = [full_text[i : i + 900].strip() for i in range(0, len(full_text), 900)]
        period_match = re.search(r"(202\d[-/]\d{2})", filename + " " + full_text[:300])
        detected_period = period_match.group(1).replace("/", "-") if period_match else "2025-12"

        staged = {
            "pdf_chunks": [
                {
                    "source_name": filename,
                    "period": detected_period,
                    "site": "All Sites",
                    "doc_type": "Uploaded PDF Report",
                    "content": ch,
                }
                for ch in chunks
            ]
        }
        batch = IngestionBatch(
            batch_id=batch_id,
            filename=filename,
            dataset_type="pdf_report",
            status="Validated",
            total_rows=len(chunks),
            valid_rows=len(chunks),
            duplicate_rows=0,
            error_rows=0,
            warning_rows=0,
            issues_json="[]",
            staged_payload_json=json.dumps(staged),
        )
        db.add(batch)
        db.commit()
        return _serialize_batch(batch)

    # Tabular Excel or CSV ingestion
    existing_tickets = {r[0] for r in db.query(Complaint.ticket_id).all()}
    existing_invoices = {r[0] for r in db.query(MaintenanceExpense.invoice_id).all()}
    existing_energy = {r[0] for r in db.query(EnergyRecord.record_key).all()}

    sheets: dict[str, pd.DataFrame] = {}
    if lower.endswith(".csv"):
        sheets["csv"] = pd.read_csv(io.BytesIO(content))
    elif lower.endswith((".xlsx", ".xls")):
        xls = pd.ExcelFile(io.BytesIO(content))
        for sname in xls.sheet_names:
            df_sheet = xls.parse(sname)
            if not df_sheet.empty:
                sheets[sname] = df_sheet
    else:
        raise ValueError("Unsupported file type. Please upload .xlsx, .xls, .csv, or .pdf files.")

    staged_payload: dict[str, list[dict]] = {"complaints": [], "expenses": [], "energy": []}
    all_issues: list[dict] = []
    totals = {"total_rows": 0, "valid_rows": 0, "duplicate_rows": 0, "error_rows": 0, "warning_rows": 0}
    detected_types: set[str] = set()

    for sname, df in sheets.items():
        cols = {_norm_col(c) for c in df.columns}
        dtype = _detect_dataset_type(cols)
        if dtype == "complaints":
            vrows, issues, stats = _validate_complaints_df(df, existing_tickets)
            staged_payload["complaints"].extend(vrows)
            existing_tickets.update(r["ticket_id"] for r in vrows)
            detected_types.add("complaints")
        elif dtype == "expenses":
            vrows, issues, stats = _validate_expenses_df(df, existing_invoices)
            staged_payload["expenses"].extend(vrows)
            existing_invoices.update(r["invoice_id"] for r in vrows)
            detected_types.add("expenses")
        elif dtype == "energy":
            vrows, issues, stats = _validate_energy_df(df, existing_energy)
            staged_payload["energy"].extend(vrows)
            existing_energy.update(r["record_key"] for r in vrows)
            detected_types.add("energy")
        else:
            all_issues.append(
                {
                    "row": 1,
                    "field": f"sheet:{sname}",
                    "severity": "Error",
                    "message": f"Could not classify schema for sheet '{sname}'. Expected complaint, expense, or energy columns.",
                }
            )
            totals["error_rows"] += 1
            continue

        for iss in issues:
            iss["sheet"] = sname
            all_issues.append(iss)
        for k in totals:
            totals[k] += stats[k]

    dataset_type = (
        list(detected_types)[0]
        if len(detected_types) == 1
        else ("workbook" if len(detected_types) > 1 else "unknown")
    )

    batch = IngestionBatch(
        batch_id=batch_id,
        filename=filename,
        dataset_type=dataset_type,
        status="Validated" if totals["valid_rows"] > 0 else "Rejected",
        total_rows=totals["total_rows"],
        valid_rows=totals["valid_rows"],
        duplicate_rows=totals["duplicate_rows"],
        error_rows=totals["error_rows"],
        warning_rows=totals["warning_rows"],
        issues_json=json.dumps(all_issues[:200]),
        staged_payload_json=json.dumps(staged_payload),
    )
    db.add(batch)
    db.commit()
    return _serialize_batch(batch)


def commit_ingestion_batch(db: Session, batch_id: str) -> dict[str, Any]:
    batch = db.query(IngestionBatch).filter(IngestionBatch.batch_id == batch_id).first()
    if not batch:
        raise ValueError(f"Ingestion batch '{batch_id}' not found.")
    if batch.status == "Committed":
        return _serialize_batch(batch)
    if batch.valid_rows == 0:
        raise ValueError("Batch has no valid rows to commit.")

    payload = json.loads(batch.staged_payload_json or "{}")
    affected_periods: set[str] = set()

    for r in payload.get("complaints", []):
        if not db.query(Complaint).filter(Complaint.ticket_id == r["ticket_id"]).first():
            db.add(Complaint(**r, batch_id=batch.batch_id))
            affected_periods.add(r["period"])

    for r in payload.get("expenses", []):
        if not db.query(MaintenanceExpense).filter(MaintenanceExpense.invoice_id == r["invoice_id"]).first():
            db.add(MaintenanceExpense(**r, batch_id=batch.batch_id))
            affected_periods.add(r["period"])

    for r in payload.get("energy", []):
        if not db.query(EnergyRecord).filter(EnergyRecord.record_key == r["record_key"]).first():
            db.add(EnergyRecord(**r, batch_id=batch.batch_id))
            affected_periods.add(r["period"])

    for ch in payload.get("pdf_chunks", []):
        db.add(DocumentChunk(**ch))

    batch.status = "Committed"
    batch.committed_at = datetime.now(timezone.utc)
    # Clear bulky staged payload after commit
    batch.staged_payload_json = "{}"
    db.commit()

    # Automatically run workflow rules for newly ingested periods
    alerts_triggered = 0
    for per in sorted(affected_periods):
        res = evaluate_operational_alerts(db, period=per)
        alerts_triggered += res["new_alerts_created"]

    out = _serialize_batch(batch)
    out["affected_periods"] = sorted(affected_periods)
    out["alerts_triggered"] = alerts_triggered
    return out


def _serialize_batch(batch: IngestionBatch) -> dict[str, Any]:
    payload = json.loads(batch.staged_payload_json or "{}")
    preview_rows = (
        payload.get("complaints", [])[:5]
        or payload.get("expenses", [])[:5]
        or payload.get("energy", [])[:5]
        or payload.get("pdf_chunks", [])[:3]
    )
    return {
        "batch_id": batch.batch_id,
        "filename": batch.filename,
        "dataset_type": batch.dataset_type,
        "status": batch.status,
        "total_rows": batch.total_rows,
        "valid_rows": batch.valid_rows,
        "duplicate_rows": batch.duplicate_rows,
        "error_rows": batch.error_rows,
        "warning_rows": batch.warning_rows,
        "issues": json.loads(batch.issues_json or "[]"),
        "preview_rows": preview_rows,
        "created_at": batch.created_at.isoformat() if batch.created_at else None,
        "committed_at": batch.committed_at.isoformat() if batch.committed_at else None,
    }
