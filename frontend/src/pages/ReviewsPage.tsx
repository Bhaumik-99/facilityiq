import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  Download,
  FileText,
  Plus,
  Presentation,
  Save,
} from "lucide-react";
import { api } from "../api/client";
import type { BusinessReview } from "../types";
import { StatusBadge } from "../components/StatusBadge";

interface ReviewsPageProps {
  selectedPeriod: string;
  selectedSite: string;
  focusReviewId?: string | null;
}

export const ReviewsPage: React.FC<ReviewsPageProps> = ({
  selectedPeriod,
  selectedSite,
  focusReviewId,
}) => {
  const [reviews, setReviews] = useState<BusinessReview[]>([]);
  const [selected, setSelected] = useState<BusinessReview | null>(null);
  const [generating, setGenerating] = useState<"MBR" | "QBR" | null>(null);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Editable draft fields
  const [summaryText, setSummaryText] = useState("");
  const [findingsText, setFindingsText] = useState("");
  const [actionsText, setActionsText] = useState("");
  const [reviewerName, setReviewerName] = useState("Priya Subramaniam (Account Director)");
  const [reviewerNotes, setReviewerNotes] = useState("");

  const syncForm = (r: BusinessReview) => {
    setSummaryText(r.executive_summary);
    setFindingsText(r.key_findings.join("\n"));
    setActionsText(r.recommended_actions.join("\n"));
    setReviewerName(r.reviewer_name || "Priya Subramaniam (Account Director)");
    setReviewerNotes(r.reviewer_notes || "");
  };

  const loadReviews = async (preferId?: string | null) => {
    try {
      const res = await api.listReviews();
      setReviews(res.reviews);
      const target =
        (preferId && res.reviews.find((r) => r.review_id === preferId)) ||
        (selected && res.reviews.find((r) => r.review_id === selected.review_id)) ||
        res.reviews[0] ||
        null;
      setSelected(target);
      if (target) syncForm(target);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load reviews");
    }
  };

  useEffect(() => {
    loadReviews(focusReviewId);
  }, [focusReviewId]);

  const handleSelect = (r: BusinessReview) => {
    setSelected(r);
    syncForm(r);
    setNotice(null);
    setError(null);
  };

  const handleGenerate = async (type: "MBR" | "QBR") => {
    setGenerating(type);
    setError(null);
    setNotice(null);
    try {
      const created = await api.generateReview({
        review_type: type,
        period: selectedPeriod,
        current_quarter: "2025-Q4",
        previous_quarter: "2025-Q3",
        site: selectedSite,
      });
      await loadReviews(created.review_id);
      setNotice(`Generated ${type} draft (${created.review_id}) from verified database metrics.`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to generate report");
    } finally {
      setGenerating(null);
    }
  };

  const handleSaveEdits = async () => {
    if (!selected) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await api.updateReview(selected.review_id, {
        executive_summary: summaryText,
        key_findings: findingsText
          .split("\n")
          .map((s) => s.trim())
          .filter(Boolean),
        recommended_actions: actionsText
          .split("\n")
          .map((s) => s.trim())
          .filter(Boolean),
        reviewer_name: reviewerName,
        reviewer_notes: reviewerNotes,
      });
      await loadReviews(updated.review_id);
      setNotice("Saved narrative edits. PPTX and PDF exports will reflect these updates immediately.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed");
    } finally {
      setSaving(false);
    }
  };

  const handleDecision = async (status: "In Review" | "Approved" | "Changes Requested") => {
    if (!selected) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      await api.updateReview(selected.review_id, {
        executive_summary: summaryText,
        key_findings: findingsText
          .split("\n")
          .map((s) => s.trim())
          .filter(Boolean),
        recommended_actions: actionsText
          .split("\n")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      const decided = await api.decideReview(selected.review_id, {
        status,
        reviewer_name: reviewerName.trim() || "Operations Manager",
        reviewer_notes: reviewerNotes,
      });
      await loadReviews(decided.review_id);
      setNotice(`Report ${decided.review_id} transitioned to "${status}".`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Workflow update failed");
    } finally {
      setSaving(false);
    }
  };

  const kpis = (selected?.metrics as { kpis?: Record<string, number> } | undefined)?.kpis;
  const qbrCurr = (selected?.metrics as { current?: Record<string, number> } | undefined)?.current;

  return (
    <div className="space-y-4">
      {/* Generation Bar */}
      <div className="panel px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="text-[13px] font-bold text-ink">Generate Automated Business Review Pack</div>
          <div className="text-[11.5px] text-ink-muted">
            Pulls deterministic KPIs, variance tables, and charts for{" "}
            <span className="font-mono text-ink">{selectedPeriod}</span> ({selectedSite})
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => handleGenerate("MBR")}
            disabled={generating !== null}
            className="btn-primary"
          >
            <Plus className="w-3.5 h-3.5" />
            {generating === "MBR" ? "Building MBR..." : `New MBR (${selectedPeriod})`}
          </button>
          <button
            onClick={() => handleGenerate("QBR")}
            disabled={generating !== null}
            className="btn-secondary"
          >
            <Plus className="w-3.5 h-3.5" />
            {generating === "QBR" ? "Building QBR..." : "New QBR (Q4 vs Q3)"}
          </button>
        </div>
      </div>

      {error && (
        <div className="px-4 py-2.5 bg-crimson-soft border border-crimson/25 rounded-[3px] text-[12.5px] text-crimson">
          {error}
        </div>
      )}
      {notice && (
        <div className="px-4 py-2.5 bg-emerald-soft border border-emerald/25 rounded-[3px] text-[12.5px] text-emerald flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Master-Detail Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
        {/* Left List */}
        <div className="panel lg:col-span-4 overflow-hidden">
          <div className="px-4 py-3 border-b border-line flex items-center justify-between">
            <span className="text-[12px] font-bold uppercase tracking-[0.06em] text-ink-secondary">
              Review Queue ({reviews.length})
            </span>
          </div>
          <div className="divide-y divide-line max-h-[680px] overflow-y-auto">
            {reviews.map((r) => {
              const active = selected?.review_id === r.review_id;
              return (
                <button
                  key={r.review_id}
                  onClick={() => handleSelect(r)}
                  className={`w-full text-left px-4 py-3.5 transition-colors relative ${
                    active ? "bg-subtle" : "hover:bg-subtle/60"
                  }`}
                >
                  {active && <span className="absolute left-0 top-0 bottom-0 w-[3px] bg-crimson" />}
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[11px] font-semibold text-ink-muted">{r.review_id}</span>
                    <StatusBadge label={r.status} />
                  </div>
                  <div className="text-[13px] font-semibold text-ink mt-1 leading-snug">{r.title}</div>
                  <div className="flex items-center gap-2 mt-1.5 text-[11px] text-ink-muted">
                    <span className="font-mono font-semibold text-crimson">{r.review_type}</span>
                    <span>·</span>
                    <span className="font-mono">{r.period_label}</span>
                    <span>·</span>
                    <span className="truncate">{r.site_scope}</span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Right Editor & Approval Panel */}
        {selected ? (
          <div className="panel lg:col-span-8 overflow-hidden">
            {/* Header & Exports */}
            <div className="px-5 py-4 border-b border-line flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <StatusBadge label={selected.review_type} tone="info" />
                  <StatusBadge label={selected.status} />
                  <span className="font-mono text-[11.5px] text-ink-muted">{selected.period_label}</span>
                </div>
                <h2 className="text-[16px] font-bold text-ink mt-1.5">{selected.title}</h2>
              </div>

              <div className="flex items-center gap-2">
                <a
                  href={api.exportPptxUrl(selected.review_id)}
                  download
                  className="btn-primary"
                >
                  <Presentation className="w-3.5 h-3.5" />
                  Export PPTX
                </a>
                <a
                  href={api.exportPdfUrl(selected.review_id)}
                  download
                  className="btn-secondary"
                >
                  <Download className="w-3.5 h-3.5" />
                  Export PDF
                </a>
              </div>
            </div>

            {/* Frozen Deterministic Metrics Strip */}
            {(kpis || qbrCurr) && (
              <div className="grid grid-cols-2 sm:grid-cols-4 border-b border-line bg-subtle divide-x divide-line">
                {kpis ? (
                  <>
                    <div className="px-4 py-2.5">
                      <div className="text-[10px] font-semibold uppercase tracking-[0.06em] text-ink-muted">Complaints</div>
                      <div className="font-mono text-lg font-semibold text-ink">{kpis.total_complaints}</div>
                    </div>
                    <div className="px-4 py-2.5">
                      <div className="text-[10px] font-semibold uppercase tracking-[0.06em] text-ink-muted">SLA Compliance</div>
                      <div className="font-mono text-lg font-semibold text-ink">{kpis.sla_compliance_pct}%</div>
                    </div>
                    <div className="px-4 py-2.5">
                      <div className="text-[10px] font-semibold uppercase tracking-[0.06em] text-ink-muted">Maint. Spend</div>
                      <div className="font-mono text-lg font-semibold text-ink">
                        ${Math.round(kpis.maintenance_spend_usd).toLocaleString()}
                      </div>
                    </div>
                    <div className="px-4 py-2.5">
                      <div className="text-[10px] font-semibold uppercase tracking-[0.06em] text-ink-muted">MoM Spend Delta</div>
                      <div className={`font-mono text-lg font-semibold ${kpis.maintenance_mom_pct > 5 ? "text-crimson" : "text-emerald"}`}>
                        {kpis.maintenance_mom_pct >= 0 ? "+" : ""}
                        {kpis.maintenance_mom_pct}%
                      </div>
                    </div>
                  </>
                ) : (
                  qbrCurr && (
                    <>
                      <div className="px-4 py-2.5">
                        <div className="text-[10px] font-semibold uppercase tracking-[0.06em] text-ink-muted">Q4 Tickets</div>
                        <div className="font-mono text-lg font-semibold text-ink">{qbrCurr.total_complaints}</div>
                      </div>
                      <div className="px-4 py-2.5">
                        <div className="text-[10px] font-semibold uppercase tracking-[0.06em] text-ink-muted">Q4 SLA %</div>
                        <div className="font-mono text-lg font-semibold text-ink">{qbrCurr.sla_compliance_pct}%</div>
                      </div>
                      <div className="px-4 py-2.5">
                        <div className="text-[10px] font-semibold uppercase tracking-[0.06em] text-ink-muted">Q4 OpEx</div>
                        <div className="font-mono text-lg font-semibold text-ink">
                          ${Math.round(qbrCurr.maintenance_spend_usd).toLocaleString()}
                        </div>
                      </div>
                      <div className="px-4 py-2.5">
                        <div className="text-[10px] font-semibold uppercase tracking-[0.06em] text-ink-muted">Q4 Energy</div>
                        <div className="font-mono text-lg font-semibold text-ink">
                          {Math.round(qbrCurr.electricity_kwh / 1000)} MWh
                        </div>
                      </div>
                    </>
                  )
                )}
              </div>
            )}

            {/* Editable Sections */}
            <div className="p-5 space-y-4">
              <div>
                <label className="block text-[11px] font-bold uppercase tracking-[0.06em] text-ink-secondary mb-1.5">
                  Executive Summary
                </label>
                <textarea
                  rows={3}
                  value={summaryText}
                  onChange={(e) => setSummaryText(e.target.value)}
                  className="w-full px-3 py-2 text-[13px] leading-relaxed bg-subtle border border-line-strong rounded-[3px] focus:outline-none focus:border-ink"
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-[11px] font-bold uppercase tracking-[0.06em] text-ink-secondary mb-1.5">
                    Key Findings (One per line)
                  </label>
                  <textarea
                    rows={5}
                    value={findingsText}
                    onChange={(e) => setFindingsText(e.target.value)}
                    className="w-full px-3 py-2 text-[12.5px] leading-relaxed bg-subtle border border-line-strong rounded-[3px] focus:outline-none focus:border-ink"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold uppercase tracking-[0.06em] text-ink-secondary mb-1.5">
                    Recommended Actions (One per line)
                  </label>
                  <textarea
                    rows={5}
                    value={actionsText}
                    onChange={(e) => setActionsText(e.target.value)}
                    className="w-full px-3 py-2 text-[12.5px] leading-relaxed bg-subtle border border-line-strong rounded-[3px] focus:outline-none focus:border-ink"
                  />
                </div>
              </div>

              <div className="flex justify-end">
                <button onClick={handleSaveEdits} disabled={saving} className="btn-secondary">
                  <Save className="w-3.5 h-3.5" />
                  Save Narrative Edits
                </button>
              </div>

              {/* Human Approval Workflow Block */}
              <div className="mt-2 pt-4 border-t border-line bg-subtle -mx-5 -mb-5 px-5 py-4 space-y-3">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-[11px] font-bold uppercase tracking-[0.07em] text-crimson">
                      Human-in-the-Loop Governance & Sign-Off
                    </div>
                    <div className="text-[12px] text-ink-secondary">
                      Review narrative, record approval commentary, and stamp final release before distribution.
                    </div>
                  </div>
                  {selected.approved_at && (
                    <span className="font-mono text-[11px] text-emerald font-semibold">
                      Approved {new Date(selected.approved_at).toLocaleString()}
                    </span>
                  )}
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-semibold text-ink-secondary mb-1">
                      Approving Manager / Account Director
                    </label>
                    <input
                      type="text"
                      value={reviewerName}
                      onChange={(e) => setReviewerName(e.target.value)}
                      className="w-full px-3 py-1.5 text-[12.5px] bg-surface border border-line-strong rounded-[3px] focus:outline-none focus:border-ink"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] font-semibold text-ink-secondary mb-1">
                      Review Notes / Conditions
                    </label>
                    <input
                      type="text"
                      value={reviewerNotes}
                      onChange={(e) => setReviewerNotes(e.target.value)}
                      placeholder="Optional sign-off commentary included on final slide..."
                      className="w-full px-3 py-1.5 text-[12.5px] bg-surface border border-line-strong rounded-[3px] focus:outline-none focus:border-ink"
                    />
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2 pt-1">
                  <button
                    onClick={() => handleDecision("In Review")}
                    disabled={saving}
                    className="btn-secondary"
                  >
                    Mark In Review
                  </button>
                  <button
                    onClick={() => handleDecision("Changes Requested")}
                    disabled={saving}
                    className="btn-secondary text-crimson border-crimson/30 hover:bg-crimson-soft"
                  >
                    Request Changes
                  </button>
                  <button
                    onClick={() => handleDecision("Approved")}
                    disabled={saving}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold text-white bg-emerald hover:bg-[#0B633D] rounded-[3px] transition-colors"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Approve Final Report
                  </button>
                </div>
              </div>
            </div>
          </div>
        ) : (
          <div className="panel lg:col-span-8 p-10 text-center text-ink-muted">
            <FileText className="w-6 h-6 mx-auto mb-2" />
            Select or generate an MBR/QBR report to inspect and approve.
          </div>
        )}
      </div>
    </div>
  );
};
