import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowUpRight } from "lucide-react";
import { api } from "../api/client";
import type { DashboardSummary, QbrComparison } from "../types";
import { KpiCard } from "../components/KpiCard";
import { StatusBadge } from "../components/StatusBadge";

interface DashboardPageProps {
  summary: DashboardSummary | null;
  loading: boolean;
  selectedSite: string;
  onNavigateAgent: (prefill: string) => void;
}

const fmtCurrency = (v: number) =>
  new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(v);

const fmtSignedPct = (v: number) => `${v >= 0 ? "+" : ""}${v.toFixed(1)}%`;

export const DashboardPage: React.FC<DashboardPageProps> = ({
  summary,
  loading,
  selectedSite,
  onNavigateAgent,
}) => {
  const [viewMode, setViewMode] = useState<"monthly" | "qbr">("monthly");
  const [qbr, setQbr] = useState<QbrComparison | null>(null);
  const [loadingQbr, setLoadingQbr] = useState(false);

  useEffect(() => {
    if (viewMode === "qbr") {
      setLoadingQbr(true);
      api
        .getQbrComparison("2025-Q4", "2025-Q3", selectedSite)
        .then(setQbr)
        .finally(() => setLoadingQbr(false));
    }
  }, [viewMode, selectedSite]);

  if (loading || !summary) {
    return (
      <div className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="panel h-[108px] animate-pulse bg-subtle" />
          ))}
        </div>
        <div className="panel h-72 animate-pulse bg-subtle" />
      </div>
    );
  }

  const { kpis, monthly_trend, category_breakdown, vendor_scorecard, site_matrix, priority_issues } = summary;

  return (
    <div className="space-y-5">
      {/* View Switcher Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex bg-surface border border-line rounded-[3px] p-0.5">
          <button
            onClick={() => setViewMode("monthly")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-[2px] transition-colors ${
              viewMode === "monthly" ? "bg-ink text-white" : "text-ink-secondary hover:text-ink"
            }`}
          >
            Monthly Operations ({kpis.period})
          </button>
          <button
            onClick={() => setViewMode("qbr")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-[2px] transition-colors ${
              viewMode === "qbr" ? "bg-ink text-white" : "text-ink-secondary hover:text-ink"
            }`}
          >
            QBR Comparison (2025-Q4 vs 2025-Q3)
          </button>
        </div>

        <button
          onClick={() =>
            onNavigateAgent(
              viewMode === "qbr"
                ? "Compare Q4 2025 vs Q3 2025 operational performance and main cost drivers."
                : `What were the major operational issues in ${kpis.period}?`
            )
          }
          className="btn-secondary text-xs"
        >
          Investigate in Operations Assistant
          <ArrowUpRight className="w-3.5 h-3.5 text-crimson" />
        </button>
      </div>

      {viewMode === "qbr" ? (
        loadingQbr || !qbr ? (
          <div className="panel h-80 animate-pulse bg-subtle" />
        ) : (
          <div className="space-y-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              <KpiCard
                label="Q4 Total Complaints"
                value={String(qbr.current.total_complaints)}
                delta={fmtSignedPct(qbr.deltas.complaints_pct)}
                deltaTone={qbr.deltas.complaints_pct > 5 ? "danger" : "neutral"}
                footnote={`vs ${qbr.previous.total_complaints} in ${qbr.previous_quarter}`}
              />
              <KpiCard
                label="Q4 SLA Compliance"
                value={`${qbr.current.sla_compliance_pct.toFixed(1)}%`}
                delta={`${qbr.deltas.sla_compliance_delta_pts >= 0 ? "+" : ""}${qbr.deltas.sla_compliance_delta_pts.toFixed(1)} pts`}
                deltaTone={qbr.deltas.sla_compliance_delta_pts < 0 ? "danger" : "positive"}
                footnote={`${qbr.current.sla_breaches} breaches (${qbr.deltas.sla_breaches_delta >= 0 ? "+" : ""}${qbr.deltas.sla_breaches_delta} QoQ)`}
              />
              <KpiCard
                label="Q4 Maintenance Spend"
                value={fmtCurrency(qbr.current.maintenance_spend_usd)}
                delta={fmtSignedPct(qbr.deltas.maintenance_spend_pct)}
                deltaTone={qbr.deltas.maintenance_spend_pct > 4 ? "danger" : "positive"}
                footnote={`${fmtCurrency(qbr.deltas.maintenance_spend_usd)} vs ${qbr.previous_quarter}`}
              />
              <KpiCard
                label="Q4 Energy Demand"
                value={`${(qbr.current.electricity_kwh / 1000).toFixed(0)} MWh`}
                delta={fmtSignedPct(qbr.deltas.electricity_kwh_pct)}
                deltaTone={qbr.deltas.electricity_kwh_pct > 3 ? "danger" : "positive"}
                footnote={`Utility cost ${fmtCurrency(qbr.current.utility_cost_usd)}`}
              />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
              <div className="panel p-4 lg:col-span-7">
                <div className="mb-3">
                  <h2 className="text-[13px] font-bold text-ink">
                    Quarterly Expenditure Comparison by Discipline ($k USD)
                  </h2>
                  <p className="text-[11.5px] text-ink-muted">
                    {qbr.previous_quarter} baseline vs {qbr.current_quarter} actual maintenance spend
                  </p>
                </div>
                <div className="h-[260px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={qbr.category_bridge.map((c) => ({
                        category: c.category,
                        prev: Math.round(c.previous_usd / 1000),
                        curr: Math.round(c.current_usd / 1000),
                      }))}
                      margin={{ top: 8, right: 8, left: -12, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="2 2" stroke="#E8E8E4" vertical={false} />
                      <XAxis dataKey="category" tick={{ fontSize: 11, fill: "#5A5E66" }} axisLine={{ stroke: "#E4E4DE" }} tickLine={false} />
                      <YAxis tick={{ fontSize: 11, fill: "#5A5E66" }} axisLine={false} tickLine={false} />
                      <Tooltip
                        contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #D0D0C8", borderRadius: 3, fontSize: 12 }}
                        formatter={(value: number) => [`$${value}k`, ""]}
                      />
                      <Bar dataKey="prev" name={qbr.previous_quarter} fill="#94A3B8" radius={[2, 2, 0, 0]} />
                      <Bar dataKey="curr" name={qbr.current_quarter} fill="#C8102E" radius={[2, 2, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="panel lg:col-span-5 overflow-hidden">
                <div className="px-4 py-3 border-b border-line">
                  <h2 className="text-[13px] font-bold text-ink">Quarterly Cost Bridge</h2>
                  <p className="text-[11.5px] text-ink-muted">Deterministic QoQ variance by discipline</p>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full data-table">
                    <thead>
                      <tr>
                        <th>Discipline</th>
                        <th className="text-right">{qbr.previous_quarter}</th>
                        <th className="text-right">{qbr.current_quarter}</th>
                        <th className="text-right">Delta %</th>
                      </tr>
                    </thead>
                    <tbody>
                      {qbr.category_bridge.map((row) => (
                        <tr key={row.category}>
                          <td className="font-medium">{row.category}</td>
                          <td className="text-right font-mono tabular-nums text-ink-secondary">
                            {fmtCurrency(row.previous_usd)}
                          </td>
                          <td className="text-right font-mono tabular-nums font-medium">
                            {fmtCurrency(row.current_usd)}
                          </td>
                          <td
                            className={`text-right font-mono tabular-nums font-semibold ${
                              row.delta_pct > 5 ? "text-crimson" : "text-ink-secondary"
                            }`}
                          >
                            {fmtSignedPct(row.delta_pct)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        )
      ) : (
        <>
          {/* KPI Strip */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            <KpiCard
              label="Total Complaints"
              value={String(kpis.total_complaints)}
              delta={fmtSignedPct(kpis.complaints_mom_pct)}
              deltaTone={kpis.complaints_mom_pct > 5 ? "danger" : "neutral"}
              footnote={`${kpis.resolved_complaints} resolved · ${kpis.open_complaints} open`}
            />
            <KpiCard
              label="SLA Compliance"
              value={`${kpis.sla_compliance_pct.toFixed(1)}%`}
              delta={`${kpis.sla_compliance_delta_pts >= 0 ? "+" : ""}${kpis.sla_compliance_delta_pts.toFixed(1)} pts`}
              deltaTone={kpis.sla_compliance_delta_pts < 0 ? "danger" : "positive"}
              footnote={`${kpis.sla_breaches} breaches · ${kpis.avg_resolution_hours}h avg res`}
            />
            <KpiCard
              label="Maintenance OpEx"
              value={fmtCurrency(kpis.maintenance_spend_usd)}
              delta={fmtSignedPct(kpis.maintenance_mom_pct)}
              deltaTone={kpis.maintenance_mom_pct > 5 ? "danger" : "positive"}
              footnote={`${fmtSignedPct(kpis.budget_variance_pct)} vs ${fmtCurrency(kpis.maintenance_budget_usd)} budget`}
            />
            <KpiCard
              label="Electricity Demand"
              value={`${(kpis.electricity_kwh / 1000).toFixed(1)} MWh`}
              delta={fmtSignedPct(kpis.electricity_mom_pct)}
              deltaTone={kpis.electricity_mom_pct > 3 ? "danger" : "positive"}
              footnote={`${fmtCurrency(kpis.utility_cost_usd)} utility · ${kpis.carbon_tons.toFixed(0)} tCO2e`}
            />
            <KpiCard
              label="Critical/High Open"
              value={String(kpis.high_priority_open)}
              delta={kpis.high_priority_open > 4 ? "ACTION" : "STABLE"}
              deltaTone={kpis.high_priority_open > 4 ? "danger" : "positive"}
              footnote={`Avg occupancy ${kpis.avg_occupancy_pct.toFixed(1)}% across scope`}
            />
          </div>

          {/* Primary Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="panel p-4">
              <div className="flex items-center justify-between mb-3">
                <div>
                  <h2 className="text-[13px] font-bold text-ink">Complaint Load & SLA Breaches</h2>
                  <p className="text-[11.5px] text-ink-muted">Monthly volume vs SLA breach count</p>
                </div>
                <div className="flex items-center gap-3 text-[11px] text-ink-secondary">
                  <span className="inline-flex items-center gap-1.5">
                    <span className="w-2.5 h-2.5 bg-[#1F2937] inline-block" /> Total
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="w-2.5 h-2.5 bg-crimson inline-block" /> Breaches
                  </span>
                </div>
              </div>
              <div className="h-[235px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={monthly_trend} margin={{ top: 6, right: 8, left: -18, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="2 2" stroke="#E8E8E4" vertical={false} />
                    <XAxis dataKey="period" tick={{ fontSize: 11, fill: "#5A5E66" }} axisLine={{ stroke: "#E4E4DE" }} tickLine={false} />
                    <YAxis tick={{ fontSize: 11, fill: "#5A5E66" }} axisLine={false} tickLine={false} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #D0D0C8", borderRadius: 3, fontSize: 12 }}
                    />
                    <Bar dataKey="complaints" name="Complaints" fill="#1F2937" radius={[2, 2, 0, 0]} />
                    <Bar dataKey="sla_breaches" name="SLA Breaches" fill="#C8102E" radius={[2, 2, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="panel p-4">
              <div className="flex items-center justify-between mb-3">
                <div>
                  <h2 className="text-[13px] font-bold text-ink">Maintenance Expenditure vs Budget</h2>
                  <p className="text-[11.5px] text-ink-muted">Monthly OpEx trajectory (USD thousands)</p>
                </div>
                <div className="flex items-center gap-3 text-[11px] text-ink-secondary">
                  <span className="inline-flex items-center gap-1.5">
                    <span className="w-3 h-0.5 bg-crimson inline-block" /> Actual
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="w-3 h-0.5 bg-[#6B7280] inline-block" /> Budget
                  </span>
                </div>
              </div>
              <div className="h-[235px]">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={monthly_trend.map((m) => ({
                      ...m,
                      spend_k: Number((m.maintenance_spend_usd / 1000).toFixed(1)),
                      budget_k: Number((m.maintenance_budget_usd / 1000).toFixed(1)),
                    }))}
                    margin={{ top: 6, right: 12, left: -12, bottom: 0 }}
                  >
                    <CartesianGrid strokeDasharray="2 2" stroke="#E8E8E4" vertical={false} />
                    <XAxis dataKey="period" tick={{ fontSize: 11, fill: "#5A5E66" }} axisLine={{ stroke: "#E4E4DE" }} tickLine={false} />
                    <YAxis tick={{ fontSize: 11, fill: "#5A5E66" }} axisLine={false} tickLine={false} unit="k" />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#FFFFFF", border: "1px solid #D0D0C8", borderRadius: 3, fontSize: 12 }}
                      formatter={(val: number) => [`$${val}k`, ""]}
                    />
                    <Line type="monotone" dataKey="spend_k" name="Actual Spend" stroke="#C8102E" strokeWidth={2.2} dot={{ r: 3.5, fill: "#C8102E" }} />
                    <Line type="monotone" dataKey="budget_k" name="Budget" stroke="#6B7280" strokeWidth={1.6} strokeDasharray="4 4" dot={{ r: 2.5, fill: "#6B7280" }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Category Variance + Site Matrix */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div className="panel lg:col-span-6 overflow-hidden">
              <div className="px-4 py-3 border-b border-line flex items-center justify-between">
                <div>
                  <h2 className="text-[13px] font-bold text-ink">Maintenance Spend by Discipline</h2>
                  <p className="text-[11.5px] text-ink-muted">Actual vs budget & MoM delta ({kpis.period})</p>
                </div>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full data-table">
                  <thead>
                    <tr>
                      <th>Discipline</th>
                      <th className="text-right">Actual</th>
                      <th className="text-right">Budget</th>
                      <th className="text-right">Var %</th>
                      <th className="text-right">MoM %</th>
                    </tr>
                  </thead>
                  <tbody>
                    {category_breakdown.map((c) => (
                      <tr key={c.category}>
                        <td className="font-medium">{c.category}</td>
                        <td className="text-right font-mono tabular-nums font-medium">{fmtCurrency(c.spend_usd)}</td>
                        <td className="text-right font-mono tabular-nums text-ink-secondary">{fmtCurrency(c.budget_usd)}</td>
                        <td className={`text-right font-mono tabular-nums font-semibold ${c.variance_pct > 5 ? "text-crimson" : c.variance_pct < 0 ? "text-emerald" : "text-ink-secondary"}`}>
                          {fmtSignedPct(c.variance_pct)}
                        </td>
                        <td className={`text-right font-mono tabular-nums ${c.mom_pct > 8 ? "text-crimson font-semibold" : "text-ink-secondary"}`}>
                          {fmtSignedPct(c.mom_pct)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="panel lg:col-span-6 overflow-hidden">
              <div className="px-4 py-3 border-b border-line">
                <h2 className="text-[13px] font-bold text-ink">Property Portfolio Health Matrix</h2>
                <p className="text-[11.5px] text-ink-muted">Cross-site SLA compliance & budget adherence ({kpis.period})</p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full data-table">
                  <thead>
                    <tr>
                      <th>Property</th>
                      <th className="text-right">Tickets</th>
                      <th className="text-right">Breaches</th>
                      <th className="text-right">SLA %</th>
                      <th className="text-right">OpEx Var</th>
                    </tr>
                  </thead>
                  <tbody>
                    {site_matrix.map((s) => (
                      <tr key={s.site}>
                        <td>
                          <div className="font-medium text-ink">{s.site}</div>
                          <div className="text-[11px] text-ink-muted">{s.region}</div>
                        </td>
                        <td className="text-right font-mono tabular-nums">{s.complaints}</td>
                        <td className="text-right font-mono tabular-nums text-crimson font-medium">{s.sla_breaches}</td>
                        <td className={`text-right font-mono tabular-nums font-semibold ${s.sla_compliance_pct < 90 ? "text-crimson" : "text-emerald"}`}>
                          {s.sla_compliance_pct.toFixed(1)}%
                        </td>
                        <td className={`text-right font-mono tabular-nums ${s.budget_variance_pct > 5 ? "text-crimson font-semibold" : "text-ink-secondary"}`}>
                          {fmtSignedPct(s.budget_variance_pct)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          {/* Vendor SLA Governance Table */}
          <div className="panel overflow-hidden">
            <div className="px-4 py-3 border-b border-line flex items-center justify-between">
              <div>
                <h2 className="text-[13px] font-bold text-ink">Vendor SLA Governance Scorecard</h2>
                <p className="text-[11.5px] text-ink-muted">Contracted SLA compliance, open backlog, and monthly spend</p>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full data-table">
                <thead>
                  <tr>
                    <th>Vendor</th>
                    <th>Discipline</th>
                    <th>Tier</th>
                    <th className="text-right">Tickets</th>
                    <th className="text-right">Open</th>
                    <th className="text-right">Breaches</th>
                    <th className="text-right">SLA % (Target)</th>
                    <th className="text-right">Avg Res (h)</th>
                    <th className="text-right">Spend</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {vendor_scorecard.map((v) => (
                    <tr key={v.vendor_name}>
                      <td className="font-semibold text-ink">{v.vendor_name}</td>
                      <td className="text-ink-secondary">{v.service_line}</td>
                      <td className="font-mono text-xs text-ink-secondary">{v.contract_tier}</td>
                      <td className="text-right font-mono tabular-nums">{v.total_tickets}</td>
                      <td className="text-right font-mono tabular-nums">{v.open_tickets}</td>
                      <td className="text-right font-mono tabular-nums font-semibold text-crimson">{v.sla_breaches}</td>
                      <td className="text-right font-mono tabular-nums font-semibold">
                        {v.sla_compliance_pct.toFixed(1)}%{" "}
                        <span className="text-ink-muted font-normal">({v.sla_target_pct.toFixed(0)}%)</span>
                      </td>
                      <td className="text-right font-mono tabular-nums">{v.avg_resolution_hours.toFixed(1)}h</td>
                      <td className="text-right font-mono tabular-nums">{fmtCurrency(v.spend_usd)}</td>
                      <td>
                        <StatusBadge label={v.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Priority Breached / Open Work Orders */}
          <div className="panel overflow-hidden">
            <div className="px-4 py-3 border-b border-line">
              <h2 className="text-[13px] font-bold text-ink">Escalated & SLA-Breached Work Orders</h2>
              <p className="text-[11.5px] text-ink-muted">Top operational exceptions requiring immediate follow-up</p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full data-table">
                <thead>
                  <tr>
                    <th>Ticket ID</th>
                    <th>Property</th>
                    <th>Discipline</th>
                    <th>Priority</th>
                    <th>Vendor</th>
                    <th>Elapsed / SLA</th>
                    <th>Status</th>
                    <th>Issue Summary</th>
                  </tr>
                </thead>
                <tbody>
                  {priority_issues.slice(0, 10).map((t) => (
                    <tr key={t.ticket_id}>
                      <td className="font-mono text-xs font-semibold text-ink whitespace-nowrap">{t.ticket_id}</td>
                      <td className="whitespace-nowrap">{t.site}</td>
                      <td className="whitespace-nowrap text-ink-secondary">{t.category}</td>
                      <td>
                        <StatusBadge label={t.priority} />
                      </td>
                      <td className="whitespace-nowrap text-ink-secondary">{t.vendor_name}</td>
                      <td className={`font-mono text-xs tabular-nums whitespace-nowrap ${t.sla_breached ? "text-crimson font-semibold" : "text-ink-secondary"}`}>
                        {t.resolution_hours.toFixed(1)}h / {t.sla_target_hours.toFixed(0)}h
                      </td>
                      <td>
                        <StatusBadge label={t.sla_breached ? "Breached" : t.status} />
                      </td>
                      <td className="max-w-[320px] truncate text-ink-secondary" title={t.summary}>
                        {t.summary}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
