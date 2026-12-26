from __future__ import annotations

import io
import json
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models import BusinessReview

# Brand palette — clean architectural corporate aesthetic
CRIMSON = RGBColor(0xC8, 0x10, 0x2E)
INK = RGBColor(0x11, 0x13, 0x15)
MUTED = RGBColor(0x57, 0x5B, 0x62)
BORDER_RGB = RGBColor(0xDC, 0xDC, 0xD6)
SURFACE = RGBColor(0xF7, 0xF7, 0xF5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
EMERALD = RGBColor(0x0E, 0x7C, 0x4B)
AMBER = RGBColor(0xB4, 0x53, 0x09)


def _style_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#DCDCD6")
    ax.spines["bottom"].set_color("#DCDCD6")
    ax.tick_params(colors="#575B62", labelsize=9)
    ax.yaxis.grid(True, linestyle="-", linewidth=0.6, color="#E8E8E4")
    ax.set_axisbelow(True)


def _make_trend_chart(trend: list[dict[str, Any]]) -> bytes:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.8), dpi=180)
    fig.patch.set_facecolor("white")

    periods = [t["period"][2:] for t in trend]
    x = np.arange(len(periods))
    complaints = [t["complaints"] for t in trend]
    breaches = [t["sla_breaches"] for t in trend]

    ax1.bar(x, complaints, width=0.52, color="#1F2937", label="Total Complaints")
    ax1.bar(x, breaches, width=0.52, color="#C8102E", label="SLA Breaches")
    ax1.set_title("Monthly Complaint Volume & SLA Breaches", fontsize=10.5, fontweight="bold", color="#111315", loc="left", pad=10)
    ax1.set_xticks(x)
    ax1.set_xticklabels(periods)
    ax1.legend(frameon=False, fontsize=8.5, loc="upper left")
    _style_ax(ax1)

    spend = [t["maintenance_spend_usd"] / 1000.0 for t in trend]
    budget = [t["maintenance_budget_usd"] / 1000.0 for t in trend]
    ax2.plot(x, spend, color="#C8102E", marker="o", linewidth=2.2, markersize=5, label="Actual Spend ($k)")
    ax2.plot(x, budget, color="#6B7280", linestyle="--", marker="s", linewidth=1.6, markersize=4, label="Budget ($k)")
    ax2.set_title("Maintenance OpEx vs Budget ($k USD)", fontsize=10.5, fontweight="bold", color="#111315", loc="left", pad=10)
    ax2.set_xticks(x)
    ax2.set_xticklabels(periods)
    ax2.legend(frameon=False, fontsize=8.5, loc="upper left")
    _style_ax(ax2)

    plt.tight_layout(pad=1.6)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def _make_category_chart(categories: list[dict[str, Any]]) -> bytes:
    fig, ax = plt.subplots(figsize=(6.4, 3.8), dpi=180)
    fig.patch.set_facecolor("white")

    labels = [c["category"] for c in categories]
    y = np.arange(len(labels))
    spend = [c["spend_usd"] / 1000.0 for c in categories]
    budget = [c["budget_usd"] / 1000.0 for c in categories]

    ax.barh(y - 0.18, spend, height=0.34, color="#C8102E", label="Actual ($k)")
    ax.barh(y + 0.18, budget, height=0.34, color="#CBD5E1", label="Budget ($k)")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.5, color="#111315")
    ax.invert_yaxis()
    ax.set_xlabel("USD Thousands ($k)", fontsize=9, color="#575B62")
    ax.set_title("Maintenance Spend vs Budget by Discipline", fontsize=10.5, fontweight="bold", color="#111315", loc="left", pad=10)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    _style_ax(ax)
    ax.xaxis.grid(True, linestyle="-", linewidth=0.6, color="#E8E8E4")
    ax.yaxis.grid(False)

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def _make_qbr_bridge_chart(bridge: list[dict[str, Any]], curr_q: str, prev_q: str) -> bytes:
    fig, ax = plt.subplots(figsize=(9.5, 3.8), dpi=180)
    fig.patch.set_facecolor("white")

    labels = [b["category"] for b in bridge]
    x = np.arange(len(labels))
    prev_vals = [b["previous_usd"] / 1000.0 for b in bridge]
    curr_vals = [b["current_usd"] / 1000.0 for b in bridge]

    ax.bar(x - 0.18, prev_vals, width=0.34, color="#94A3B8", label=f"{prev_q} ($k)")
    ax.bar(x + 0.18, curr_vals, width=0.34, color="#C8102E", label=f"{curr_q} ($k)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.5)
    ax.set_ylabel("USD Thousands ($k)", fontsize=9, color="#575B62")
    ax.set_title(f"Quarterly Spend Comparison by Discipline ({curr_q} vs {prev_q})", fontsize=11, fontweight="bold", color="#111315", loc="left", pad=10)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    _style_ax(ax)

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def _add_slide_chrome(slide, title: str, subtitle: str, page_num: int, status_label: str):
    # Top thin crimson hairline bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = CRIMSON
    bar.line.fill.background()

    # Header title
    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.32), Inches(9.5), Inches(0.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = "Calibri"
    p.font.size = Pt(22)
    p.font.bold = True
    p.font.color.rgb = INK

    # Subtitle
    sb = slide.shapes.add_textbox(Inches(0.65), Inches(0.80), Inches(9.5), Inches(0.3))
    sp = sb.text_frame.paragraphs[0]
    sp.text = subtitle
    sp.font.name = "Calibri"
    sp.font.size = Pt(11)
    sp.font.color.rgb = MUTED

    # Status pill top-right
    pill = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(11.1), Inches(0.38), Inches(1.6), Inches(0.34))
    pill.fill.solid()
    pill.fill.fore_color.rgb = SURFACE
    pill.line.color.rgb = BORDER_RGB
    ptf = pill.text_frame
    ptf.paragraphs[0].text = status_label.upper()
    ptf.paragraphs[0].alignment = PP_ALIGN.CENTER
    ptf.paragraphs[0].font.name = "Calibri"
    ptf.paragraphs[0].font.size = Pt(9.5)
    ptf.paragraphs[0].font.bold = True
    ptf.paragraphs[0].font.color.rgb = EMERALD if status_label == "Approved" else CRIMSON

    # Header divider
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(1.18), Inches(12.03), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER_RGB
    line.line.fill.background()

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.65), Inches(7.05), Inches(10.0), Inches(0.28))
    fp = ft.text_frame.paragraphs[0]
    fp.text = "FacilityIQ  |  Integrated Facilities Operations & Business Review Automation"
    fp.font.name = "Calibri"
    fp.font.size = Pt(8.5)
    fp.font.color.rgb = MUTED

    pg = slide.shapes.add_textbox(Inches(12.0), Inches(7.05), Inches(0.68), Inches(0.28))
    pgp = pg.text_frame.paragraphs[0]
    pgp.text = f"{page_num:02d}"
    pgp.alignment = PP_ALIGN.RIGHT
    pgp.font.name = "Calibri"
    pgp.font.size = Pt(8.5)
    pgp.font.bold = True
    pgp.font.color.rgb = MUTED


def _add_kpi_box(slide, left: float, top: float, width: float, height: float, label: str, value: str, sub: str):
    box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = SURFACE
    box.line.color.rgb = BORDER_RGB

    tb = slide.shapes.add_textbox(Inches(left + 0.16), Inches(top + 0.12), Inches(width - 0.32), Inches(height - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.text = label.upper()
    p1.font.name = "Calibri"
    p1.font.size = Pt(8.5)
    p1.font.bold = True
    p1.font.color.rgb = MUTED

    p2 = tf.add_paragraph()
    p2.text = value
    p2.space_before = Pt(4)
    p2.font.name = "Calibri"
    p2.font.size = Pt(22)
    p2.font.bold = True
    p2.font.color.rgb = INK

    p3 = tf.add_paragraph()
    p3.text = sub
    p3.space_before = Pt(3)
    p3.font.name = "Calibri"
    p3.font.size = Pt(9)
    p3.font.color.rgb = MUTED


def generate_review_pptx(review: BusinessReview) -> bytes:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    metrics = json.loads(review.metrics_snapshot_json or "{}")
    findings = json.loads(review.key_findings_json or "[]")
    actions = json.loads(review.recommended_actions_json or "[]")

    # Slide 1: Cover
    s1 = prs.slides.add_slide(blank)
    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    accent.fill.solid()
    accent.fill.fore_color.rgb = CRIMSON
    accent.line.fill.background()

    kicker = s1.shapes.add_textbox(Inches(1.0), Inches(1.45), Inches(8.0), Inches(0.4))
    kp = kicker.text_frame.paragraphs[0]
    kp.text = f"FACILITYIQ  //  {'MONTHLY BUSINESS REVIEW (MBR)' if review.review_type == 'MBR' else 'QUARTERLY BUSINESS REVIEW (QBR)'}"
    kp.font.name = "Calibri"
    kp.font.size = Pt(11)
    kp.font.bold = True
    kp.font.color.rgb = CRIMSON

    title_tb = s1.shapes.add_textbox(Inches(1.0), Inches(2.0), Inches(10.8), Inches(1.6))
    title_tb.text_frame.word_wrap = True
    tp = title_tb.text_frame.paragraphs[0]
    tp.text = review.title
    tp.font.name = "Calibri"
    tp.font.size = Pt(34)
    tp.font.bold = True
    tp.font.color.rgb = INK

    meta_tb = s1.shapes.add_textbox(Inches(1.0), Inches(4.0), Inches(10.0), Inches(1.6))
    mtf = meta_tb.text_frame
    mtf.word_wrap = True
    meta_lines = [
        f"Reporting Period:   {review.period_label}",
        f"Portfolio Scope:     {review.site_scope}",
        f"Governance Status:  {review.status}",
        f"Reviewer:           {review.reviewer_name or 'Pending Manager Assignment'}",
    ]
    for i, ml in enumerate(meta_lines):
        p = mtf.paragraphs[0] if i == 0 else mtf.add_paragraph()
        p.text = ml
        p.space_after = Pt(6)
        p.font.name = "Calibri"
        p.font.size = Pt(13)
        p.font.color.rgb = MUTED

    if review.review_type == "MBR":
        k = metrics.get("kpis", {})
        # Slide 2: Executive Summary & KPI Scorecard
        s2 = prs.slides.add_slide(blank)
        _add_slide_chrome(s2, "Executive Operational Scorecard", f"Deterministic KPIs for {review.period_label} ({review.site_scope})", 2, review.status)

        kpi_cards = [
            ("Total Complaints", f"{k.get('total_complaints', 0)}", f"{k.get('complaints_mom_pct', 0):+.1f}% MoM  |  {k.get('open_complaints', 0)} Open"),
            ("SLA Compliance", f"{k.get('sla_compliance_pct', 0):.1f}%", f"{k.get('sla_breaches', 0)} Breaches  |  {k.get('avg_resolution_hours', 0)}h Avg"),
            ("Maintenance OpEx", f"${k.get('maintenance_spend_usd', 0):,.0f}", f"{k.get('maintenance_mom_pct', 0):+.1f}% MoM  |  {k.get('budget_variance_pct', 0):+.1f}% vs Budget"),
            ("Energy Consumption", f"{k.get('electricity_kwh', 0) / 1000:,.1f} MWh", f"{k.get('electricity_mom_pct', 0):+.1f}% MoM  |  ${k.get('utility_cost_usd', 0):,.0f}"),
        ]
        for idx, (lbl, val, sub) in enumerate(kpi_cards):
            _add_kpi_box(s2, 0.65 + idx * 3.06, 1.45, 2.88, 1.32, lbl, val, sub)

        # Executive Summary Box
        sum_box = s2.shapes.add_textbox(Inches(0.65), Inches(3.05), Inches(12.0), Inches(1.4))
        stf = sum_box.text_frame
        stf.word_wrap = True
        sp0 = stf.paragraphs[0]
        sp0.text = "EXECUTIVE SUMMARY"
        sp0.font.size = Pt(10)
        sp0.font.bold = True
        sp0.font.color.rgb = CRIMSON
        sp1 = stf.add_paragraph()
        sp1.text = review.executive_summary
        sp1.space_before = Pt(6)
        sp1.font.size = Pt(12.5)
        sp1.font.color.rgb = INK

        # Findings List
        f_box = s2.shapes.add_textbox(Inches(0.65), Inches(4.55), Inches(12.0), Inches(2.2))
        ftf = f_box.text_frame
        ftf.word_wrap = True
        fp0 = ftf.paragraphs[0]
        fp0.text = "KEY EVIDENCE-BACKED FINDINGS"
        fp0.font.size = Pt(10)
        fp0.font.bold = True
        fp0.font.color.rgb = CRIMSON
        for item in findings[:5]:
            p = ftf.add_paragraph()
            p.text = f"▪  {item}"
            p.space_before = Pt(5)
            p.font.size = Pt(11.5)
            p.font.color.rgb = INK

        # Slide 3: 6-Month Operational & OpEx Trend
        s3 = prs.slides.add_slide(blank)
        _add_slide_chrome(s3, "Multi-Month Operational & OpEx Trajectory", "Six-month complaint load, SLA breaches, and maintenance expenditure vs budget", 3, review.status)
        trend = metrics.get("monthly_trend", [])
        if trend:
            img_bytes = _make_trend_chart(trend)
            s3.shapes.add_picture(io.BytesIO(img_bytes), Inches(0.65), Inches(1.55), width=Inches(12.0))

        # Slide 4: Category Expense Variance
        s4 = prs.slides.add_slide(blank)
        _add_slide_chrome(s4, "Maintenance Spend & Budget Variance by Discipline", f"Financial variance drivers for {review.period_label}", 4, review.status)
        cats = metrics.get("category_breakdown", [])
        if cats:
            cat_img = _make_category_chart(cats)
            s4.shapes.add_picture(io.BytesIO(cat_img), Inches(0.65), Inches(1.55), width=Inches(6.2))

            # Table on right
            tbl_shape = s4.shapes.add_table(len(cats) + 1, 4, Inches(7.1), Inches(1.65), Inches(5.55), Inches(0.45 * (len(cats) + 1)))
            tbl = tbl_shape.table
            headers = ["Category", "Actual ($)", "Var vs Bgt", "MoM %"]
            for ci, h in enumerate(headers):
                cell = tbl.cell(0, ci)
                cell.fill.solid()
                cell.fill.fore_color.rgb = INK
                cell.text = h
                cell.text_frame.paragraphs[0].font.size = Pt(9.5)
                cell.text_frame.paragraphs[0].font.bold = True
                cell.text_frame.paragraphs[0].font.color.rgb = WHITE

            for ri, c in enumerate(cats, start=1):
                vals = [c["category"], f"${c['spend_usd']:,.0f}", f"{c['variance_pct']:+.1f}%", f"{c['mom_pct']:+.1f}%"]
                for ci, val in enumerate(vals):
                    cell = tbl.cell(ri, ci)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = SURFACE if ri % 2 == 0 else WHITE
                    cell.text = val
                    cell.text_frame.paragraphs[0].font.size = Pt(9.5)
                    cell.text_frame.paragraphs[0].font.color.rgb = CRIMSON if (ci == 2 and c["variance_pct"] > 5) else INK

        # Slide 5: Vendor Performance Scorecard
        s5 = prs.slides.add_slide(blank)
        _add_slide_chrome(s5, "Vendor SLA Governance & Accountability", f"Contractor compliance against contractual targets ({review.period_label})", 5, review.status)
        vendors = metrics.get("vendor_scorecard", [])[:8]
        if vendors:
            tbl_shape = s5.shapes.add_table(len(vendors) + 1, 6, Inches(0.65), Inches(1.55), Inches(12.0), Inches(0.5 * (len(vendors) + 1)))
            tbl = tbl_shape.table
            headers = ["Vendor", "Service Line", "Tickets", "Breaches", "SLA % (Target)", "Status"]
            for ci, h in enumerate(headers):
                cell = tbl.cell(0, ci)
                cell.fill.solid()
                cell.fill.fore_color.rgb = INK
                cell.text = h
                cell.text_frame.paragraphs[0].font.size = Pt(10)
                cell.text_frame.paragraphs[0].font.bold = True
                cell.text_frame.paragraphs[0].font.color.rgb = WHITE

            for ri, v in enumerate(vendors, start=1):
                vals = [
                    v["vendor_name"],
                    v["service_line"],
                    str(v["total_tickets"]),
                    str(v["sla_breaches"]),
                    f"{v['sla_compliance_pct']:.1f}% ({v['sla_target_pct']:.0f}%)",
                    v["status"],
                ]
                for ci, val in enumerate(vals):
                    cell = tbl.cell(ri, ci)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = SURFACE if ri % 2 == 0 else WHITE
                    cell.text = val
                    cell.text_frame.paragraphs[0].font.size = Pt(10)
                    if ci == 5:
                        cell.text_frame.paragraphs[0].font.bold = True
                        cell.text_frame.paragraphs[0].font.color.rgb = (
                            CRIMSON if v["status"] == "At Risk" else (AMBER if v["status"] == "Watch" else EMERALD)
                        )
                    else:
                        cell.text_frame.paragraphs[0].font.color.rgb = INK

        # Slide 6: Recommended Actions & Governance Sign-off
        s6 = prs.slides.add_slide(blank)
        _add_slide_chrome(s6, "Recommended Actions & Management Sign-Off", "Action plan and human-in-the-loop approval record", 6, review.status)
    else:
        # QBR Slides
        curr = metrics.get("current", {})
        prev = metrics.get("previous", {})
        deltas = metrics.get("deltas", {})
        curr_q = metrics.get("current_quarter", "2025-Q4")
        prev_q = metrics.get("previous_quarter", "2025-Q3")

        s2 = prs.slides.add_slide(blank)
        _add_slide_chrome(s2, f"Quarterly Performance Comparison ({curr_q} vs {prev_q})", f"Portfolio scope: {review.site_scope}", 2, review.status)

        kpi_cards = [
            ("Quarterly Tickets", f"{curr.get('total_complaints', 0)}", f"{deltas.get('complaints_pct', 0):+.1f}% vs {prev_q} ({prev.get('total_complaints', 0)})"),
            ("SLA Compliance", f"{curr.get('sla_compliance_pct', 0):.1f}%", f"{deltas.get('sla_compliance_delta_pts', 0):+.1f} pts  |  {curr.get('sla_breaches', 0)} Breaches"),
            ("Quarterly Maint. OpEx", f"${curr.get('maintenance_spend_usd', 0):,.0f}", f"{deltas.get('maintenance_spend_pct', 0):+.1f}% QoQ (${deltas.get('maintenance_spend_usd', 0):+,.0f})"),
            ("Energy Demand", f"{curr.get('electricity_kwh', 0) / 1000:,.0f} MWh", f"{deltas.get('electricity_kwh_pct', 0):+.1f}% vs {prev_q}"),
        ]
        for idx, (lbl, val, sub) in enumerate(kpi_cards):
            _add_kpi_box(s2, 0.65 + idx * 3.06, 1.45, 2.88, 1.32, lbl, val, sub)

        sum_box = s2.shapes.add_textbox(Inches(0.65), Inches(3.1), Inches(12.0), Inches(3.5))
        stf = sum_box.text_frame
        stf.word_wrap = True
        p0 = stf.paragraphs[0]
        p0.text = "EXECUTIVE SUMMARY"
        p0.font.size = Pt(10)
        p0.font.bold = True
        p0.font.color.rgb = CRIMSON
        p1 = stf.add_paragraph()
        p1.text = review.executive_summary
        p1.space_before = Pt(6)
        p1.font.size = Pt(12.5)
        p1.font.color.rgb = INK

        p2 = stf.add_paragraph()
        p2.text = "KEY QUARTERLY FINDINGS"
        p2.space_before = Pt(14)
        p2.font.size = Pt(10)
        p2.font.bold = True
        p2.font.color.rgb = CRIMSON
        for item in findings[:5]:
            pf = stf.add_paragraph()
            pf.text = f"▪  {item}"
            pf.space_before = Pt(4)
            pf.font.size = Pt(11.5)
            pf.font.color.rgb = INK

        s3 = prs.slides.add_slide(blank)
        _add_slide_chrome(s3, "Quarterly Expenditure Bridge by Discipline", f"Direct cost comparison across maintenance categories ({curr_q} vs {prev_q})", 3, review.status)
        bridge = metrics.get("category_bridge", [])
        if bridge:
            b_img = _make_qbr_bridge_chart(bridge, curr_q, prev_q)
            s3.shapes.add_picture(io.BytesIO(b_img), Inches(0.65), Inches(1.55), width=Inches(12.0))

        s6 = prs.slides.add_slide(blank)
        _add_slide_chrome(s6, "Strategic Q1 Priorities & Approval Record", "Recommended executive interventions and governance sign-off", 4, review.status)

    # Populate final slide (s6) with actions + sign-off box
    act_tb = s6.shapes.add_textbox(Inches(0.65), Inches(1.5), Inches(12.0), Inches(3.2))
    atf = act_tb.text_frame
    atf.word_wrap = True
    ap0 = atf.paragraphs[0]
    ap0.text = "RECOMMENDED OPERATIONAL & COMMERCIAL ACTIONS"
    ap0.font.size = Pt(10.5)
    ap0.font.bold = True
    ap0.font.color.rgb = CRIMSON
    for idx, act in enumerate(actions, start=1):
        p = atf.add_paragraph()
        p.text = f"{idx}.  {act}"
        p.space_before = Pt(9)
        p.font.size = Pt(13)
        p.font.color.rgb = INK

    sign_box = s6.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(5.05), Inches(12.03), Inches(1.65))
    sign_box.fill.solid()
    sign_box.fill.fore_color.rgb = SURFACE
    sign_box.line.color.rgb = BORDER_RGB
    sb_tb = s6.shapes.add_textbox(Inches(0.9), Inches(5.2), Inches(11.5), Inches(1.35))
    sbtf = sb_tb.text_frame
    sbtf.word_wrap = True
    sp0 = sbtf.paragraphs[0]
    sp0.text = f"APPROVAL STATUS:  {review.status.upper()}"
    sp0.font.size = Pt(11)
    sp0.font.bold = True
    sp0.font.color.rgb = EMERALD if review.status == "Approved" else CRIMSON
    sp1 = sbtf.add_paragraph()
    sp1.text = f"Reviewer: {review.reviewer_name or 'Pending Assignment'}   |   Approved At: {review.approved_at.strftime('%Y-%m-%d %H:%M UTC') if review.approved_at else 'Pending'}"
    sp1.space_before = Pt(5)
    sp1.font.size = Pt(10.5)
    sp1.font.color.rgb = INK
    sp2 = sbtf.add_paragraph()
    sp2.text = f"Reviewer Notes: {review.reviewer_notes or 'No additional review notes recorded.'}"
    sp2.space_before = Pt(5)
    sp2.font.size = Pt(10)
    sp2.font.color.rgb = MUTED

    out = io.BytesIO()
    prs.save(out)
    return out.getvalue()


def generate_review_pdf(review: BusinessReview) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )
    styles = getSampleStyleSheet()
    crimson_hex = colors.HexColor("#C8102E")
    ink_hex = colors.HexColor("#111315")
    muted_hex = colors.HexColor("#575B62")
    surface_hex = colors.HexColor("#F7F7F5")
    border_hex = colors.HexColor("#DCDCD6")

    kicker_style = ParagraphStyle("Kicker", parent=styles["Normal"], fontSize=8.5, textColor=crimson_hex, fontName="Helvetica-Bold", spaceAfter=4)
    title_style = ParagraphStyle("TitleCustom", parent=styles["Heading1"], fontSize=18, leading=22, textColor=ink_hex, fontName="Helvetica-Bold", spaceAfter=6)
    sub_style = ParagraphStyle("Sub", parent=styles["Normal"], fontSize=9.5, textColor=muted_hex, spaceAfter=12)
    h2_style = ParagraphStyle("H2Custom", parent=styles["Heading2"], fontSize=11, textColor=crimson_hex, fontName="Helvetica-Bold", spaceBefore=12, spaceAfter=6)
    body_style = ParagraphStyle("BodyCustom", parent=styles["Normal"], fontSize=9.5, leading=14, textColor=ink_hex, spaceAfter=6)

    metrics = json.loads(review.metrics_snapshot_json or "{}")
    findings = json.loads(review.key_findings_json or "[]")
    actions = json.loads(review.recommended_actions_json or "[]")

    story: list[Any] = []
    story.append(Paragraph(f"FACILITYIQ  //  {review.review_type} EXECUTIVE REPORT", kicker_style))
    story.append(Paragraph(review.title, title_style))
    story.append(
        Paragraph(
            f"Period: <b>{review.period_label}</b>  |  Scope: <b>{review.site_scope}</b>  |  Status: <b>{review.status}</b>",
            sub_style,
        )
    )

    story.append(Paragraph("EXECUTIVE SUMMARY", h2_style))
    story.append(Paragraph(review.executive_summary, body_style))

    if review.review_type == "MBR":
        k = metrics.get("kpis", {})
        kpi_data = [
            ["Metric", "Value", "Benchmark / Variance"],
            ["Total Complaints", str(k.get("total_complaints", 0)), f"{k.get('complaints_mom_pct', 0):+.1f}% MoM ({k.get('resolved_complaints', 0)} resolved / {k.get('open_complaints', 0)} open)"],
            ["SLA Compliance", f"{k.get('sla_compliance_pct', 0):.1f}%", f"{k.get('sla_breaches', 0)} breaches ({k.get('sla_compliance_delta_pts', 0):+.1f} pts MoM)"],
            ["Maintenance Expenditure", f"${k.get('maintenance_spend_usd', 0):,.0f}", f"{k.get('maintenance_mom_pct', 0):+.1f}% MoM | {k.get('budget_variance_pct', 0):+.1f}% vs Budget"],
            ["Electricity Demand", f"{k.get('electricity_kwh', 0):,.0f} kWh", f"{k.get('electricity_mom_pct', 0):+.1f}% MoM (${k.get('utility_cost_usd', 0):,.0f})"],
        ]
        t = Table(kpi_data, colWidths=[2.1 * inch, 1.5 * inch, 3.6 * inch])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), ink_hex),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, surface_hex]),
                    ("GRID", (0, 0), (-1, -1), 0.5, border_hex),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(Spacer(1, 6))
        story.append(t)

        trend = metrics.get("monthly_trend", [])
        if trend:
            story.append(Spacer(1, 10))
            story.append(RLImage(io.BytesIO(_make_trend_chart(trend)), width=7.1 * inch, height=2.55 * inch))

        vendors = metrics.get("vendor_scorecard", [])[:6]
        if vendors:
            story.append(Paragraph("VENDOR SLA SCORECARD", h2_style))
            v_data = [["Vendor", "Service", "Tickets", "Breaches", "SLA %", "Status"]]
            for v in vendors:
                v_data.append([v["vendor_name"], v["service_line"], str(v["total_tickets"]), str(v["sla_breaches"]), f"{v['sla_compliance_pct']:.1f}%", v["status"]])
            vt = Table(v_data, colWidths=[2.1 * inch, 1.1 * inch, 0.8 * inch, 0.85 * inch, 0.9 * inch, 1.45 * inch])
            vt.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), ink_hex),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, surface_hex]),
                        ("GRID", (0, 0), (-1, -1), 0.5, border_hex),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(vt)
    else:
        curr = metrics.get("current", {})
        prev = metrics.get("previous", {})
        deltas = metrics.get("deltas", {})
        curr_q = metrics.get("current_quarter", "2025-Q4")
        prev_q = metrics.get("previous_quarter", "2025-Q3")

        q_data = [
            ["Quarterly KPI", prev_q, curr_q, "QoQ Change"],
            ["Total Complaints", str(prev.get("total_complaints", 0)), str(curr.get("total_complaints", 0)), f"{deltas.get('complaints_pct', 0):+.1f}%"],
            ["SLA Compliance", f"{prev.get('sla_compliance_pct', 0):.1f}%", f"{curr.get('sla_compliance_pct', 0):.1f}%", f"{deltas.get('sla_compliance_delta_pts', 0):+.1f} pts"],
            ["Maintenance Spend", f"${prev.get('maintenance_spend_usd', 0):,.0f}", f"${curr.get('maintenance_spend_usd', 0):,.0f}", f"{deltas.get('maintenance_spend_pct', 0):+.1f}%"],
            ["Electricity Usage", f"{prev.get('electricity_kwh', 0):,.0f} kWh", f"{curr.get('electricity_kwh', 0):,.0f} kWh", f"{deltas.get('electricity_kwh_pct', 0):+.1f}%"],
        ]
        qt = Table(q_data, colWidths=[2.2 * inch, 1.6 * inch, 1.6 * inch, 1.8 * inch])
        qt.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), ink_hex),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, surface_hex]),
                    ("GRID", (0, 0), (-1, -1), 0.5, border_hex),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(Spacer(1, 6))
        story.append(qt)

        bridge = metrics.get("category_bridge", [])
        if bridge:
            story.append(Spacer(1, 10))
            story.append(RLImage(io.BytesIO(_make_qbr_bridge_chart(bridge, curr_q, prev_q)), width=7.1 * inch, height=2.8 * inch))

    story.append(Paragraph("KEY FINDINGS", h2_style))
    for f in findings:
        story.append(Paragraph(f"• {f}", body_style))

    story.append(Paragraph("RECOMMENDED ACTIONS", h2_style))
    for i, a in enumerate(actions, start=1):
        story.append(Paragraph(f"{i}. {a}", body_style))

    story.append(Paragraph("GOVERNANCE & APPROVAL RECORD", h2_style))
    approval_tbl = Table(
        [
            ["Review Status", review.status],
            ["Reviewer", review.reviewer_name or "Pending Assignment"],
            ["Approved At", review.approved_at.strftime("%Y-%m-%d %H:%M UTC") if review.approved_at else "Pending"],
            ["Reviewer Notes", review.reviewer_notes or "—"],
        ],
        colWidths=[1.8 * inch, 5.4 * inch],
    )
    approval_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), surface_hex),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, border_hex),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(approval_tbl)

    doc.build(story)
    return buf.getvalue()
