from __future__ import annotations

import io
import pandas as pd


def build_sample_excel(sample_type: str) -> tuple[str, bytes]:
    """Builds realistic January 2026 Excel files including intentional data-quality anomalies to demonstrate validation."""
    buf = io.BytesIO()

    if sample_type == "complaints":
        rows = [
            {
                "ticket_id": "WO-202601-9001",
                "period": "2026-01",
                "site": "Marina Bay Tower",
                "region": "Singapore",
                "category": "HVAC",
                "priority": "Critical",
                "status": "Escalated",
                "vendor_name": "Apex MEP Engineering",
                "reported_at": "2026-01-06 08:15",
                "resolved_at": "",
                "sla_target_hours": 4,
                "resolution_hours": 9.5,
                "sla_breached": True,
                "summary": "Chiller Plant #1 condenser water pump vibration alarm on Level 19",
            },
            {
                "ticket_id": "WO-202601-9002",
                "period": "2026-01",
                "site": "One Raffles Place",
                "region": "Singapore",
                "category": "Elevators",
                "priority": "High",
                "status": "Resolved",
                "vendor_name": "KoneLift APAC Services",
                "reported_at": "2026-01-08 09:40",
                "resolved_at": "2026-01-08 15:10",
                "sla_target_hours": 8,
                "resolution_hours": 5.5,
                "sla_breached": False,
                "summary": "Passenger Lift L-02 optical door safety curtain realigned",
            },
            {
                "ticket_id": "WO-202601-9003",
                "period": "2026-01",
                "site": "Cyberjaya Tech Hub",
                "region": "Malaysia",
                "category": "Electrical",
                "priority": "High",
                "status": "Open",
                "vendor_name": "VoltGrid Facility Power",
                "reported_at": "2026-01-11 11:20",
                "resolved_at": "",
                "sla_target_hours": 8,
                "resolution_hours": 14.0,
                "sla_breached": False,  # Intentional SLA mismatch to test deterministic correction
                "summary": "MDF backup generator automatic transfer switch fault",
            },
            {
                "ticket_id": "WO-202601-9004",
                "period": "2026-01",
                "site": "BGC Corporate Plaza",
                "region": "Philippines",
                "category": "Plumbing",
                "priority": "Medium",
                "status": "Resolved",
                "vendor_name": "",  # Intentional missing vendor to trigger validation warning
                "reported_at": "2026-01-14 14:00",
                "resolved_at": "2026-01-15 06:00",
                "sla_target_hours": 24,
                "resolution_hours": 16.0,
                "sla_breached": False,
                "summary": "Pantry booster pump seal replacement completed on Floor 22",
            },
            {
                "ticket_id": "WO-202601-9002",  # Intentional duplicate ticket ID
                "period": "2026-01",
                "site": "One Raffles Place",
                "region": "Singapore",
                "category": "Elevators",
                "priority": "High",
                "status": "Resolved",
                "vendor_name": "KoneLift APAC Services",
                "reported_at": "2026-01-08 09:40",
                "resolved_at": "2026-01-08 15:10",
                "sla_target_hours": 8,
                "resolution_hours": 5.5,
                "sla_breached": False,
                "summary": "Duplicate export row from regional helpdesk",
            },
            {
                "ticket_id": "WO-202601-9005",
                "period": "2026-01",
                "site": "Marina Bay Tower",
                "region": "Singapore",
                "category": "Security",
                "priority": "Low",
                "status": "Resolved",
                "vendor_name": "Aegis Access & Security",
                "reported_at": "2026-01-17 10:15",
                "resolved_at": "2026-01-18 08:15",
                "sla_target_hours": 48,
                "resolution_hours": 22.0,
                "sla_breached": False,
                "summary": "Lobby turnstile lane #2 badge reader firmware updated",
            },
            {
                "ticket_id": "WO-202601-9006",
                "period": "2026-01",
                "site": "One Raffles Place",
                "region": "Singapore",
                "category": "Janitorial",
                "priority": "Medium",
                "status": "Resolved",
                "vendor_name": "CleanCore Workplace",
                "reported_at": "2026-01-19 07:30",
                "resolved_at": "2026-01-19 13:30",
                "sla_target_hours": 24,
                "resolution_hours": 6.0,
                "sla_breached": False,
                "summary": "Boardroom floor deep steam clean before client summit",
            },
        ]
        pd.DataFrame(rows).to_excel(buf, index=False, sheet_name="Complaints")
        return "facilityiq_complaints_jan2026.xlsx", buf.getvalue()

    if sample_type == "expenses":
        rows = [
            {
                "invoice_id": "INV-202601-8001",
                "period": "2026-01",
                "site": "Marina Bay Tower",
                "region": "Singapore",
                "category": "HVAC",
                "vendor_name": "Apex MEP Engineering",
                "work_type": "Emergency",
                "amount_usd": 31400.0,
                "budget_usd": 20500.0,
                "expense_date": "2026-01-10",
                "description": "Chiller Plant #1 condenser pump impeller & alignment overhaul",
            },
            {
                "invoice_id": "INV-202601-8002",
                "period": "2026-01",
                "site": "One Raffles Place",
                "region": "Singapore",
                "category": "Elevators",
                "vendor_name": "KoneLift APAC Services",
                "work_type": "Preventive",
                "amount_usd": 14800.0,
                "budget_usd": 15200.0,
                "expense_date": "2026-01-12",
                "description": "Monthly high-rise vertical transport preventive servicing",
            },
            {
                "invoice_id": "INV-202601-8003",
                "period": "2026-01",
                "site": "Cyberjaya Tech Hub",
                "region": "Malaysia",
                "category": "Electrical",
                "vendor_name": "VoltGrid Facility Power",
                "work_type": "Corrective",
                "amount_usd": 19600.0,
                "budget_usd": 13500.0,
                "expense_date": "2026-01-15",
                "description": "Automatic transfer switch relay module replacement",
            },
            {
                "invoice_id": "INV-202601-8004",
                "period": "2026-01",
                "site": "BGC Corporate Plaza",
                "region": "Philippines",
                "category": "Plumbing",
                "vendor_name": "AquaFlow Building Systems",
                "work_type": "Preventive",
                "amount_usd": 8200.0,
                "budget_usd": 8500.0,
                "expense_date": "2026-01-18",
                "description": "Domestic water riser valve servicing & booster inspection",
            },
            {
                "invoice_id": "INV-202601-8005",
                "period": "2026-01",
                "site": "Marina Bay Tower",
                "region": "Singapore",
                "category": "Janitorial",
                "vendor_name": "CleanCore Workplace",
                "work_type": "Preventive",
                "amount_usd": -1250.0,  # Intentional negative amount error
                "budget_usd": 11000.0,
                "expense_date": "2026-01-20",
                "description": "Corrupted credit note row with negative value",
            },
            {
                "invoice_id": "INV-202601-8006",
                "period": "2026-01",
                "site": "One Raffles Place",
                "region": "Singapore",
                "category": "Security",
                "vendor_name": "Aegis Access & Security",
                "work_type": "Preventive",
                "amount_usd": 12400.0,
                "budget_usd": 12500.0,
                "expense_date": "2026-01-21",
                "description": "Access control & CCTV monitoring SLA retainer",
            },
        ]
        pd.DataFrame(rows).to_excel(buf, index=False, sheet_name="MaintenanceExpenses")
        return "facilityiq_expenses_jan2026.xlsx", buf.getvalue()

    # Default: energy
    rows = [
        {"period": "2026-01", "site": "Marina Bay Tower", "electricity_kwh": 274200, "water_m3": 1140, "utility_cost_usd": 59748, "occupancy_pct": 85.4},
        {"period": "2026-01", "site": "One Raffles Place", "electricity_kwh": 225800, "water_m3": 945, "utility_cost_usd": 49214, "occupancy_pct": 83.1},
        {"period": "2026-01", "site": "Cyberjaya Tech Hub", "electricity_kwh": 184600, "water_m3": 760, "utility_cost_usd": 27288, "occupancy_pct": 80.5},
        {"period": "2026-01", "site": "BGC Corporate Plaza", "electricity_kwh": 168900, "water_m3": 698, "utility_cost_usd": 30039, "occupancy_pct": 82.0},
    ]
    pd.DataFrame(rows).to_excel(buf, index=False, sheet_name="EnergyUtilities")
    return "facilityiq_energy_jan2026.xlsx", buf.getvalue()
