from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    ticket_id: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    period: Mapped[str] = mapped_column(String(7), index=True)  # YYYY-MM
    site: Mapped[str] = mapped_column(String(80), index=True)
    region: Mapped[str] = mapped_column(String(40), default="APAC")
    category: Mapped[str] = mapped_column(String(60), index=True)
    priority: Mapped[str] = mapped_column(String(20), index=True)  # Critical, High, Medium, Low
    status: Mapped[str] = mapped_column(String(24), index=True)  # Resolved, Open, In Progress, Escalated
    vendor_name: Mapped[str] = mapped_column(String(80), index=True)
    reported_at: Mapped[str] = mapped_column(String(25))
    resolved_at: Mapped[str | None] = mapped_column(String(25), nullable=True)
    sla_target_hours: Mapped[float] = mapped_column(Float, default=24.0)
    resolution_hours: Mapped[float] = mapped_column(Float, default=0.0)
    sla_breached: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    batch_id: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)


class MaintenanceExpense(Base):
    __tablename__ = "maintenance_expenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    invoice_id: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    period: Mapped[str] = mapped_column(String(7), index=True)
    site: Mapped[str] = mapped_column(String(80), index=True)
    region: Mapped[str] = mapped_column(String(40), default="APAC")
    category: Mapped[str] = mapped_column(String(60), index=True)
    vendor_name: Mapped[str] = mapped_column(String(80), index=True)
    work_type: Mapped[str] = mapped_column(String(30), default="Preventive")  # Preventive, Corrective, Emergency
    amount_usd: Mapped[float] = mapped_column(Float, default=0.0)
    budget_usd: Mapped[float] = mapped_column(Float, default=0.0)
    expense_date: Mapped[str] = mapped_column(String(25))
    description: Mapped[str] = mapped_column(Text, default="")
    batch_id: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)


class EnergyRecord(Base):
    __tablename__ = "energy_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    record_key: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    period: Mapped[str] = mapped_column(String(7), index=True)
    site: Mapped[str] = mapped_column(String(80), index=True)
    electricity_kwh: Mapped[float] = mapped_column(Float, default=0.0)
    water_m3: Mapped[float] = mapped_column(Float, default=0.0)
    utility_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    occupancy_pct: Mapped[float] = mapped_column(Float, default=80.0)
    carbon_tons: Mapped[float] = mapped_column(Float, default=0.0)
    batch_id: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)


class VendorProfile(Base):
    __tablename__ = "vendor_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    vendor_name: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    service_line: Mapped[str] = mapped_column(String(60))
    contract_tier: Mapped[str] = mapped_column(String(30), default="Tier 1")
    sla_commitment_pct: Mapped[float] = mapped_column(Float, default=92.0)
    annual_contract_usd: Mapped[float] = mapped_column(Float, default=180000.0)
    account_manager: Mapped[str] = mapped_column(String(80), default="Operations Desk")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_name: Mapped[str] = mapped_column(String(120), index=True)
    period: Mapped[str] = mapped_column(String(7), index=True)
    site: Mapped[str] = mapped_column(String(80), default="All Sites")
    doc_type: Mapped[str] = mapped_column(String(40), default="Operational Note")
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class IngestionBatch(Base):
    __tablename__ = "ingestion_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    batch_id: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    filename: Mapped[str] = mapped_column(String(160))
    dataset_type: Mapped[str] = mapped_column(String(40))  # complaints, expenses, energy, pdf_report, workbook
    status: Mapped[str] = mapped_column(String(24), default="Validated")  # Validated, Committed, Rejected
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    valid_rows: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_rows: Mapped[int] = mapped_column(Integer, default=0)
    error_rows: Mapped[int] = mapped_column(Integer, default=0)
    warning_rows: Mapped[int] = mapped_column(Integer, default=0)
    issues_json: Mapped[str] = mapped_column(Text, default="[]")
    staged_payload_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    committed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class BusinessReview(Base):
    __tablename__ = "business_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    review_id: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    review_type: Mapped[str] = mapped_column(String(10), index=True)  # MBR or QBR
    title: Mapped[str] = mapped_column(String(180))
    period_label: Mapped[str] = mapped_column(String(40), index=True)  # e.g., 2025-12 or 2025-Q4 vs 2025-Q3
    site_scope: Mapped[str] = mapped_column(String(80), default="All Sites")
    status: Mapped[str] = mapped_column(String(24), default="Draft")  # Draft, In Review, Approved, Changes Requested
    executive_summary: Mapped[str] = mapped_column(Text, default="")
    key_findings_json: Mapped[str] = mapped_column(Text, default="[]")
    recommended_actions_json: Mapped[str] = mapped_column(Text, default="[]")
    metrics_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    reviewer_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    reviewer_notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class OperationalAlert(Base):
    __tablename__ = "operational_alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    alert_key: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    period: Mapped[str] = mapped_column(String(7), index=True)
    site: Mapped[str] = mapped_column(String(80), index=True)
    rule_type: Mapped[str] = mapped_column(String(40), index=True)  # SLA_BREACH, OVERDUE_HIGH, COST_SPIKE, VENDOR_SLA
    severity: Mapped[str] = mapped_column(String(20), index=True)  # Critical, High, Medium
    status: Mapped[str] = mapped_column(String(24), default="Open")  # Open, Acknowledged, Escalated, Resolved
    title: Mapped[str] = mapped_column(String(200))
    detail: Mapped[str] = mapped_column(Text)
    evidence_ref: Mapped[str] = mapped_column(String(120), default="")
    owner: Mapped[str] = mapped_column(String(80), default="Regional FM Lead")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
