from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.models import (
    BusinessReview,
    Complaint,
    DocumentChunk,
    EnergyRecord,
    IngestionBatch,
    MaintenanceExpense,
    OperationalAlert,
    VendorProfile,
)

SITES = [
    {"name": "Marina Bay Tower", "region": "Singapore", "weight": 0.32, "base_kwh": 265000},
    {"name": "One Raffles Place", "region": "Singapore", "weight": 0.27, "base_kwh": 218000},
    {"name": "Cyberjaya Tech Hub", "region": "Malaysia", "weight": 0.22, "base_kwh": 182000},
    {"name": "BGC Corporate Plaza", "region": "Philippines", "weight": 0.19, "base_kwh": 164000},
]

VENDORS = [
    ("Apex MEP Engineering", "HVAC", "Tier 1", 92.0, 420000.0, "David Tan"),
    ("KoneLift APAC Services", "Elevators", "Tier 1", 95.0, 310000.0, "Mei Ling Koh"),
    ("VoltGrid Facility Power", "Electrical", "Tier 1", 93.0, 265000.0, "Rajan Nair"),
    ("AquaFlow Building Systems", "Plumbing", "Tier 2", 90.0, 145000.0, "Hafiz Rahman"),
    ("CleanCore Workplace", "Janitorial", "Tier 2", 94.0, 195000.0, "Sofia Mendoza"),
    ("Aegis Access & Security", "Security", "Tier 1", 96.0, 230000.0, "Marcus Lim"),
]

CATEGORY_VENDOR_MAP = {
    "HVAC": "Apex MEP Engineering",
    "Elevators": "KoneLift APAC Services",
    "Electrical": "VoltGrid Facility Power",
    "Plumbing": "AquaFlow Building Systems",
    "Janitorial": "CleanCore Workplace",
    "Security": "Aegis Access & Security",
}

COMPLAINT_TEMPLATES = {
    "HVAC": [
        "Chiller Plant #2 supply air temperature drift above 24.5C on Level 18",
        "AHU-04 VFD fault alarm causing low airflow in East Wing trading floor",
        "Conference suite thermostat calibration drift reported by tenant ops",
        "Condensate drain blockage in mechanical riser B-12",
    ],
    "Elevators": [
        "High-rise passenger lift L-03 door sensor intermittent fault",
        "Service elevator S-02 leveling delay during morning freight window",
        "Destination dispatch kiosk unresponsive at Main Lobby North",
    ],
    "Electrical": [
        "UPS battery module temperature warning in MDF Room Level 14",
        "Emergency lighting circuit breaker trip in Basement Parking P2",
        "Distribution board DB-09 harmonic distortion alert",
    ],
    "Plumbing": [
        "Pantry booster pump pressure drop on Floors 21-24",
        "Restroom sensor valve leak in Core B West",
        "Domestic cold water tank level sensor recalibration required",
    ],
    "Janitorial": [
        "Executive boardroom turnover delayed past 08:30 SLA window",
        "Lobby marble floor slip-resistance treatment requested after heavy rain",
        "Waste compactor bay odor control servicing overdue",
    ],
    "Security": [
        "Turnstile lane #4 NFC badge reader intermittent read failure",
        "CCTV camera CAM-B2-14 feed latency spike on loading dock",
        "Visitor pre-registration QR scanner sync error at Reception",
    ],
}

MONTH_SPECS = {
    # period: (total_complaints, open_count, sla_breached_count, total_maint_usd, total_budget_usd)
    "2025-07": (118, 8, 6, 168400.0, 172000.0),
    "2025-08": (124, 10, 7, 174200.0, 175000.0),
    "2025-09": (121, 9, 6, 171900.0, 175000.0),
    "2025-10": (129, 12, 8, 179600.0, 180000.0),
    "2025-11": (134, 15, 9, 184500.0, 184000.0),
    "2025-12": (142, 24, 12, 200000.0, 186000.0),  # +8.40% vs Nov (184,500 -> 200,000)
}

PRIORITY_SLA = {"Critical": 4.0, "High": 8.0, "Medium": 24.0, "Low": 48.0}

CATEGORY_EXPENSE_SHARES = [
    ("HVAC", 0.34),
    ("Electrical", 0.19),
    ("Elevators", 0.16),
    ("Plumbing", 0.11),
    ("Janitorial", 0.11),
    ("Security", 0.09),
]


def _pick_weighted_site(rng: random.Random) -> dict:
    r = rng.random()
    acc = 0.0
    for s in SITES:
        acc += s["weight"]
        if r <= acc:
            return s
    return SITES[0]


def seed_database(db: Session, force: bool = False) -> dict:
    existing = db.query(Complaint).count()
    if existing > 0 and not force:
        return {"seeded": False, "complaints": existing}

    if force:
        db.query(OperationalAlert).delete()
        db.query(BusinessReview).delete()
        db.query(DocumentChunk).delete()
        db.query(IngestionBatch).delete()
        db.query(EnergyRecord).delete()
        db.query(MaintenanceExpense).delete()
        db.query(Complaint).delete()
        db.query(VendorProfile).delete()
        db.commit()

    rng = random.Random(202512)

    # 1. Vendors
    for v in VENDORS:
        db.add(
            VendorProfile(
                vendor_name=v[0],
                service_line=v[1],
                contract_tier=v[2],
                sla_commitment_pct=v[3],
                annual_contract_usd=v[4],
                account_manager=v[5],
            )
        )

    # 2. Complaints, Maintenance Expenses, and Energy Records across 6 months
    categories = list(CATEGORY_VENDOR_MAP.keys())
    cat_weights_base = [0.30, 0.14, 0.18, 0.14, 0.13, 0.11]

    ticket_seq = 1001
    invoice_seq = 5001

    for period, (total_c, open_c, breach_c, target_spend, target_budget) in MONTH_SPECS.items():
        year, month = int(period[:4]), int(period[5:7])
        month_start = datetime(year, month, 1, 8, 0, tzinfo=timezone.utc)

        # Construct exact indices for open and breached tickets
        breach_indices = set(range(breach_c))
        # Half of breaches are still open/escalated, rest resolved late
        open_breaches = breach_c // 2
        open_indices = set(range(open_breaches)) | set(range(breach_c, breach_c + (open_c - open_breaches)))

        for idx in range(total_c):
            site = _pick_weighted_site(rng)
            # Make HVAC & Elevators more prominent among breaches in Dec for realistic operational story
            if idx in breach_indices and period == "2025-12":
                category = "HVAC" if idx % 3 != 0 else ("Elevators" if idx % 2 == 0 else "Electrical")
            else:
                category = rng.choices(categories, weights=cat_weights_base, k=1)[0]

            vendor = CATEGORY_VENDOR_MAP[category]
            if idx in breach_indices:
                priority = rng.choices(["Critical", "High", "Medium"], weights=[0.42, 0.43, 0.15], k=1)[0]
            else:
                priority = rng.choices(["Critical", "High", "Medium", "Low"], weights=[0.08, 0.24, 0.46, 0.22], k=1)[0]

            sla_target = PRIORITY_SLA[priority]
            is_open = idx in open_indices
            is_breach = idx in breach_indices

            day_offset = rng.randint(0, 26)
            hour_offset = rng.randint(0, 14)
            reported_dt = month_start + timedelta(days=day_offset, hours=hour_offset)

            if is_breach:
                res_hours = round(sla_target * rng.uniform(1.25, 2.35), 1)
            else:
                res_hours = round(sla_target * rng.uniform(0.22, 0.88), 1)

            if is_open:
                status = "Escalated" if (is_breach and priority in ("Critical", "High")) else (
                    "In Progress" if idx % 2 == 0 else "Open"
                )
                resolved_at = None
            else:
                status = "Resolved"
                resolved_at = (reported_dt + timedelta(hours=res_hours)).strftime("%Y-%m-%d %H:%M")

            summary = rng.choice(COMPLAINT_TEMPLATES[category])
            db.add(
                Complaint(
                    ticket_id=f"WO-{period.replace('-', '')}-{ticket_seq}",
                    period=period,
                    site=site["name"],
                    region=site["region"],
                    category=category,
                    priority=priority,
                    status=status,
                    vendor_name=vendor,
                    reported_at=reported_dt.strftime("%Y-%m-%d %H:%M"),
                    resolved_at=resolved_at,
                    sla_target_hours=sla_target,
                    resolution_hours=res_hours,
                    sla_breached=is_breach,
                    summary=summary,
                    batch_id="SEED-INITIAL",
                )
            )
            ticket_seq += 1

        # Expenses: 4 sites x 6 categories = 24 line items per month, scaled to exact target_spend & target_budget
        raw_expenses = []
        for s in SITES:
            for cat, cat_share in CATEGORY_EXPENSE_SHARES:
                # In Dec 2025, HVAC emergency chiller overhaul drives cost spike at Marina Bay Tower
                spike_mult = 1.0
                work_type = "Preventive"
                if period == "2025-12" and cat == "HVAC" and s["name"] == "Marina Bay Tower":
                    spike_mult = 1.52
                    work_type = "Emergency"
                elif period == "2025-12" and cat == "Elevators" and s["name"] == "One Raffles Place":
                    spike_mult = 1.24
                    work_type = "Corrective"
                elif rng.random() < 0.30:
                    work_type = "Corrective"

                raw_amt = target_spend * s["weight"] * cat_share * spike_mult * rng.uniform(0.92, 1.08)
                raw_bgt = target_budget * s["weight"] * cat_share
                raw_expenses.append((s, cat, work_type, raw_amt, raw_bgt))

        amt_scale = target_spend / sum(x[3] for x in raw_expenses)
        bgt_scale = target_budget / sum(x[4] for x in raw_expenses)

        # Ensure exact sum to the dollar
        running_amt = 0.0
        running_bgt = 0.0
        for i, (s, cat, work_type, raw_amt, raw_bgt) in enumerate(raw_expenses):
            if i < len(raw_expenses) - 1:
                amt = round(raw_amt * amt_scale, 2)
                bgt = round(raw_bgt * bgt_scale, 2)
                running_amt += amt
                running_bgt += bgt
            else:
                amt = round(target_spend - running_amt, 2)
                bgt = round(target_budget - running_bgt, 2)

            desc = (
                "Emergency Chiller #2 compressor bearing & VFD replacement"
                if (period == "2025-12" and cat == "HVAC" and s["name"] == "Marina Bay Tower")
                else (
                    "High-rise lift L-03 hoist motor brake assembly replacement"
                    if (period == "2025-12" and cat == "Elevators" and s["name"] == "One Raffles Place")
                    else f"{work_type} {cat.lower()} maintenance & consumables"
                )
            )
            db.add(
                MaintenanceExpense(
                    invoice_id=f"INV-{period.replace('-', '')}-{invoice_seq}",
                    period=period,
                    site=s["name"],
                    region=s["region"],
                    category=cat,
                    vendor_name=CATEGORY_VENDOR_MAP[cat],
                    work_type=work_type,
                    amount_usd=amt,
                    budget_usd=bgt,
                    expense_date=f"{period}-{rng.randint(4, 27):02d}",
                    description=desc,
                    batch_id="SEED-INITIAL",
                )
            )
            invoice_seq += 1

        # Energy records per site per month
        seasonal_factor = {"2025-07": 0.98, "2025-08": 1.01, "2025-09": 0.99, "2025-10": 1.02, "2025-11": 1.04, "2025-12": 1.08}[period]
        for s in SITES:
            kwh = round(s["base_kwh"] * seasonal_factor * rng.uniform(0.97, 1.03), 1)
            water = round((kwh / 240.0) * rng.uniform(0.92, 1.08), 1)
            rate = 0.21 if s["region"] == "Singapore" else (0.14 if s["region"] == "Malaysia" else 0.17)
            cost = round(kwh * rate + water * 1.9, 2)
            occ = round(rng.uniform(76.0, 89.5), 1)
            carbon = round(kwh * 0.000408, 2)
            db.add(
                EnergyRecord(
                    record_key=f"ENG-{period}-{s['name']}",
                    period=period,
                    site=s["name"],
                    electricity_kwh=kwh,
                    water_m3=water,
                    utility_cost_usd=cost,
                    occupancy_pct=occ,
                    carbon_tons=carbon,
                    batch_id="SEED-INITIAL",
                )
            )

    # 3. Document chunks (simulating ingested site inspection PDFs & vendor incident briefs for RAG)
    notes = [
        (
            "Marina_Bay_Chiller_RCA_Dec2025.pdf",
            "2025-12",
            "Marina Bay Tower",
            "Engineering RCA",
            "Root Cause Analysis (Dec 14, 2025): Chiller Plant #2 at Marina Bay Tower experienced a main bearing seizure "
            "and VFD overcurrent trip during peak cooling load. Apex MEP Engineering deployed emergency technicians after "
            "a 6.5-hour mobilization delay due to spare part lead time from Jurong depot. Emergency replacement cost "
            "added $14,200 above monthly preventive budget and triggered 4 HVAC SLA breaches on Levels 16-20.",
        ),
        (
            "One_Raffles_Vertical_Transport_Audit_Dec2025.pdf",
            "2025-12",
            "One Raffles Place",
            "Vendor Audit",
            "Vertical Transport Inspection (Dec 19, 2025): KoneLift APAC Services replaced the hoist brake assembly on "
            "Passenger Lift L-03 following intermittent leveling alerts. Peak-hour wait times temporarily rose to 58 seconds. "
            "Corrective parts invoice exceeded baseline allocation by $4,850. Preventive brake sensor audit scheduled for Jan 2026.",
        ),
        (
            "APAC_Portfolio_Energy_Brief_Q4_2025.pdf",
            "2025-12",
            "All Sites",
            "Energy Report",
            "Q4 2025 Utility Review: Portfolio electricity consumption rose 4.9% QoQ driven by extended trading-floor "
            "HVAC runtime during December year-end close and higher ambient wet-bulb temperatures in Singapore and Manila. "
            "BMS chilled-water reset optimization at Cyberjaya Tech Hub saved an estimated 14,200 kWh in Q4.",
        ),
        (
            "Vendor_Governance_Minutes_Nov2025.pdf",
            "2025-11",
            "All Sites",
            "Governance Minutes",
            "November Vendor SLA Committee: Apex MEP Engineering was placed on a 60-day corrective action plan after "
            "first-time-fix rates dipped below 86% across Singapore sites. Spare parts buffer stock for critical AHU drives "
            "and chiller sensors must be pre-staged on site by January 15, 2026.",
        ),
        (
            "BGC_Electrical_Preventive_Report_Dec2025.pdf",
            "2025-12",
            "BGC Corporate Plaza",
            "Maintenance Log",
            "BGC Corporate Plaza Thermography Audit: VoltGrid Facility Power completed infrared scans on all primary "
            "switchgear and MDF UPS cabinets. Two aging battery strings in Level 14 MDF Room flagged for Q1 2026 capex "
            "replacement to prevent unplanned outage risk.",
        ),
    ]
    for src, per, site_name, dtype, body in notes:
        db.add(
            DocumentChunk(
                source_name=src,
                period=per,
                site=site_name,
                doc_type=dtype,
                content=body,
            )
        )

    # 4. Initial ingestion log entry so audit trail looks real from day 1
    db.add(
        IngestionBatch(
            batch_id="SEED-INITIAL",
            filename="APAC_Portfolio_Baseline_Jul_Dec_2025.xlsx",
            dataset_type="workbook",
            status="Committed",
            total_rows=936,
            valid_rows=936,
            duplicate_rows=0,
            error_rows=0,
            warning_rows=0,
            issues_json="[]",
            staged_payload_json="{}",
            committed_at=datetime(2025, 12, 28, 9, 15, tzinfo=timezone.utc),
        )
    )

    db.commit()

    # Generate initial alerts and one baseline MBR draft + QBR draft via services
    from app.services.workflows import evaluate_operational_alerts
    from app.services.analytics import build_mbr_payload, build_qbr_payload

    evaluate_operational_alerts(db, period="2025-12")

    mbr_data = build_mbr_payload(db, period="2025-12", site="All Sites")
    db.add(
        BusinessReview(
            review_id="MBR-2025-12-ALL",
            review_type="MBR",
            title="December 2025 Monthly Business Review — APAC Portfolio",
            period_label="2025-12",
            site_scope="All Sites",
            status="In Review",
            executive_summary=mbr_data["executive_summary"],
            key_findings_json=json.dumps(mbr_data["key_findings"]),
            recommended_actions_json=json.dumps(mbr_data["recommended_actions"]),
            metrics_snapshot_json=json.dumps(mbr_data["metrics"]),
            reviewer_name="Priya Subramaniam (Account Director)",
            reviewer_notes="Pending verification of Marina Bay emergency chiller warranty claim before final sign-off.",
        )
    )

    qbr_data = build_qbr_payload(db, current_quarter="2025-Q4", previous_quarter="2025-Q3", site="All Sites")
    db.add(
        BusinessReview(
            review_id="QBR-2025-Q4-ALL",
            review_type="QBR",
            title="Q4 2025 Quarterly Business Review (vs Q3 2025) — APAC Portfolio",
            period_label="2025-Q4 vs 2025-Q3",
            site_scope="All Sites",
            status="Draft",
            executive_summary=qbr_data["executive_summary"],
            key_findings_json=json.dumps(qbr_data["key_findings"]),
            recommended_actions_json=json.dumps(qbr_data["recommended_actions"]),
            metrics_snapshot_json=json.dumps(qbr_data["metrics"]),
        )
    )

    db.commit()
    return {"seeded": True, "complaints": db.query(Complaint).count()}
