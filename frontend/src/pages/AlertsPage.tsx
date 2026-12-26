import React, { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { api } from "../api/client";
import type { OperationalAlert } from "../types";
import { StatusBadge } from "../components/StatusBadge";

interface AlertsPageProps {
  selectedPeriod: string;
  onAlertsChanged: () => void;
}

const RULE_LABELS: Record<string, string> = {
  OVERDUE_HIGH: "Overdue High-Priority",
  SLA_BREACH: "SLA Threshold Breach",
  COST_SPIKE: "Cost / Budget Anomaly",
  VENDOR_SLA: "Vendor SLA Shortfall",
};

export const AlertsPage: React.FC<AlertsPageProps> = ({ selectedPeriod, onAlertsChanged }) => {
  const [alerts, setAlerts] = useState<OperationalAlert[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("All");
  const [scanning, setScanning] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAlerts = async () => {
    const res = await api.listAlerts(undefined, statusFilter === "All" ? undefined : statusFilter);
    setAlerts(res.alerts);
  };

  useEffect(() => {
    loadAlerts();
  }, [statusFilter]);

  const handleScan = async () => {
    setScanning(true);
    setNotice(null);
    try {
      const res = await api.scanAlerts(selectedPeriod);
      await loadAlerts();
      onAlertsChanged();
      setNotice(
        `Rule scan completed for ${res.period}: ${res.new_alerts_created} new alert(s) triggered (${res.total_open_alerts} active).`
      );
    } finally {
      setScanning(false);
    }
  };

  const handleStatusChange = async (id: number, nextStatus: string) => {
    await api.updateAlertStatus(id, nextStatus);
    await loadAlerts();
    onAlertsChanged();
  };

  const criticalCount = alerts.filter((a) => a.severity === "Critical" && a.status !== "Resolved").length;
  const openCount = alerts.filter((a) => a.status === "Open" || a.status === "Escalated").length;
  const resolvedCount = alerts.filter((a) => a.status === "Resolved").length;

  return (
    <div className="space-y-4">
      {/* Control Bar */}
      <div className="panel px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-5">
          <div>
            <div className="text-[10px] font-semibold uppercase tracking-[0.07em] text-ink-muted">Active Alerts</div>
            <div className="font-mono text-xl font-semibold text-ink tabular-nums">{openCount}</div>
          </div>
          <div className="h-7 w-px bg-line" />
          <div>
            <div className="text-[10px] font-semibold uppercase tracking-[0.07em] text-ink-muted">Critical</div>
            <div className="font-mono text-xl font-semibold text-crimson tabular-nums">{criticalCount}</div>
          </div>
          <div className="h-7 w-px bg-line" />
          <div>
            <div className="text-[10px] font-semibold uppercase tracking-[0.07em] text-ink-muted">Resolved</div>
            <div className="font-mono text-xl font-semibold text-emerald tabular-nums">{resolvedCount}</div>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-2.5 py-1.5 text-xs bg-subtle border border-line-strong rounded-[3px] focus:outline-none"
          >
            <option value="All">All Statuses</option>
            <option value="Open">Open</option>
            <option value="Escalated">Escalated</option>
            <option value="Acknowledged">Acknowledged</option>
            <option value="Resolved">Resolved</option>
          </select>

          <button onClick={handleScan} disabled={scanning} className="btn-primary">
            <RefreshCw className={`w-3.5 h-3.5 ${scanning ? "animate-spin" : ""}`} />
            {scanning ? "Scanning Rules..." : `Run Rule Scan (${selectedPeriod})`}
          </button>
        </div>
      </div>

      {notice && (
        <div className="px-4 py-2.5 bg-emerald-soft border border-emerald/25 rounded-[3px] text-[12.5px] text-emerald font-medium">
          {notice}
        </div>
      )}

      {/* Alerts Queue Table */}
      <div className="panel overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full data-table">
            <thead>
              <tr>
                <th>Severity</th>
                <th>Rule</th>
                <th>Period / Site</th>
                <th>Alert & Evidence</th>
                <th>Owner</th>
                <th>Status</th>
                <th className="text-right">Workflow Action</th>
              </tr>
            </thead>
            <tbody>
              {alerts.length === 0 ? (
                <tr>
                  <td colSpan={7} className="text-center py-8 text-ink-muted">
                    No alerts match the current filter.
                  </td>
                </tr>
              ) : (
                alerts.map((a) => (
                  <tr key={a.id}>
                    <td>
                      <StatusBadge label={a.severity} />
                    </td>
                    <td className="whitespace-nowrap text-xs font-medium text-ink-secondary">
                      {RULE_LABELS[a.rule_type] || a.rule_type}
                    </td>
                    <td className="whitespace-nowrap">
                      <div className="font-mono text-xs font-semibold text-ink">{a.period}</div>
                      <div className="text-[11px] text-ink-muted">{a.site}</div>
                    </td>
                    <td className="max-w-[400px]">
                      <div className="font-semibold text-ink text-[12.5px]">{a.title}</div>
                      <div className="text-[11.5px] text-ink-secondary mt-0.5 leading-snug">{a.detail}</div>
                      {a.evidence_ref && (
                        <span className="inline-block mt-1 font-mono text-[10.5px] px-1.5 py-0.5 bg-subtle border border-line rounded-[2px] text-ink-secondary">
                          REF: {a.evidence_ref}
                        </span>
                      )}
                    </td>
                    <td className="whitespace-nowrap text-xs text-ink-secondary">{a.owner}</td>
                    <td>
                      <StatusBadge label={a.status} />
                    </td>
                    <td className="text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        {a.status === "Open" && (
                          <button
                            onClick={() => handleStatusChange(a.id, "Acknowledged")}
                            className="px-2 py-1 text-[11px] font-medium bg-subtle border border-line-strong hover:bg-canvas rounded-[2px]"
                          >
                            Acknowledge
                          </button>
                        )}
                        {a.status !== "Escalated" && a.status !== "Resolved" && (
                          <button
                            onClick={() => handleStatusChange(a.id, "Escalated")}
                            className="px-2 py-1 text-[11px] font-medium text-crimson bg-crimson-soft border border-crimson/25 hover:bg-crimson/10 rounded-[2px]"
                          >
                            Escalate
                          </button>
                        )}
                        {a.status !== "Resolved" && (
                          <button
                            onClick={() => handleStatusChange(a.id, "Resolved")}
                            className="px-2 py-1 text-[11px] font-medium text-emerald bg-emerald-soft border border-emerald/25 hover:bg-emerald/15 rounded-[2px]"
                          >
                            Resolve
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
