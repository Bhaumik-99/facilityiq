import React from "react";
import {
  Activity,
  Bell,
  Building2,
  Calendar,
  FileSpreadsheet,
  FileText,
  MessageSquareText,
  RotateCcw,
} from "lucide-react";
import type { NavTab } from "../types";

interface LayoutProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  periods: string[];
  selectedPeriod: string;
  onPeriodChange: (p: string) => void;
  sites: string[];
  selectedSite: string;
  onSiteChange: (s: string) => void;
  openAlertsCount: number;
  apiOnline: boolean;
  onQuickGenerateMbr: () => void;
  onResetDemo: () => void;
  generatingQuickMbr: boolean;
  children: React.ReactNode;
}

const NAV_ITEMS: Array<{ id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: "overview", label: "Operations Overview", icon: Activity },
  { id: "ingestion", label: "Data Ingestion", icon: FileSpreadsheet },
  { id: "agent", label: "Operations Assistant", icon: MessageSquareText },
  { id: "reviews", label: "MBR / QBR Reviews", icon: FileText },
  { id: "alerts", label: "Workflow Alerts", icon: Bell },
];

const HEADER_META: Record<NavTab, { title: string; subtitle: string }> = {
  overview: {
    title: "Operations Overview",
    subtitle: "Deterministic KPIs, OpEx budget variance, vendor SLA governance & QBR benchmarking",
  },
  ingestion: {
    title: "Data Ingestion & Validation",
    subtitle: "Upload Excel, CSV, and PDF facility reports with automated schema & anomaly auditing",
  },
  agent: {
    title: "Operations Assistant",
    subtitle: "Tool-calling operational analyst backed by deterministic database queries & RAG evidence",
  },
  reviews: {
    title: "Business Review Automation",
    subtitle: "Generate MBR/QBR executive decks (PPTX & PDF) with manager review and sign-off",
  },
  alerts: {
    title: "Workflow Automation & Alerts",
    subtitle: "Rule-based escalation queue for SLA breaches, overdue high-priority work orders & cost spikes",
  },
};

export const Layout: React.FC<LayoutProps> = ({
  activeTab,
  onSelectTab,
  periods,
  selectedPeriod,
  onPeriodChange,
  sites,
  selectedSite,
  onSiteChange,
  openAlertsCount,
  apiOnline,
  onQuickGenerateMbr,
  onResetDemo,
  generatingQuickMbr,
  children,
}) => {
  const meta = HEADER_META[activeTab];

  return (
    <div className="min-h-screen flex bg-canvas text-ink">
      {/* Left Navigation Rail */}
      <aside className="w-[236px] shrink-0 bg-surface border-r border-line flex flex-col justify-between sticky top-0 h-screen">
        <div>
          {/* Brand Block */}
          <div className="px-5 h-14 border-b border-line flex items-center gap-2.5">
            <div className="w-6 h-6 bg-crimson flex items-center justify-center rounded-[2px] shrink-0">
              <span className="font-mono text-[11px] font-bold text-white tracking-tighter">FQ</span>
            </div>
            <div className="leading-tight">
              <div className="text-[14px] font-bold tracking-tight text-ink">FacilityIQ</div>
              <div className="text-[10px] font-semibold uppercase tracking-[0.08em] text-ink-muted">
                IFM Ops Suite
              </div>
            </div>
          </div>

          {/* Navigation */}
          <nav className="py-4 px-2.5 space-y-0.5">
            <div className="px-2.5 pb-2 text-[10px] font-semibold uppercase tracking-[0.08em] text-ink-muted">
              Modules
            </div>
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const active = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => onSelectTab(item.id)}
                  className={`w-full flex items-center justify-between px-2.5 py-2 text-[13px] rounded-[3px] transition-colors relative ${
                    active
                      ? "bg-subtle text-ink font-semibold"
                      : "text-ink-secondary hover:bg-subtle/70 hover:text-ink font-medium"
                  }`}
                >
                  {active && (
                    <span className="absolute left-0 top-1.5 bottom-1.5 w-[2.5px] bg-crimson rounded-r" />
                  )}
                  <span className="flex items-center gap-2.5">
                    <Icon className={`w-4 h-4 ${active ? "text-crimson" : "text-ink-muted"}`} />
                    <span>{item.label}</span>
                  </span>
                  {item.id === "alerts" && openAlertsCount > 0 && (
                    <span className="font-mono text-[10.5px] font-semibold px-1.5 py-0.2 bg-crimson-soft text-crimson border border-crimson/20 rounded-[2px]">
                      {openAlertsCount}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* Portfolio Info */}
          <div className="mx-3 mt-4 p-3 bg-subtle border border-line rounded-[3px]">
            <div className="text-[10px] font-semibold uppercase tracking-[0.08em] text-ink-muted">
              Active Portfolio
            </div>
            <div className="text-[12.5px] font-semibold text-ink mt-1">APAC Commercial CRE</div>
            <div className="text-[11px] text-ink-secondary mt-0.5">
              4 Flagship Assets · SG / MY / PH
            </div>
          </div>
        </div>

        {/* Footer Health & Reset */}
        <div className="p-3.5 border-t border-line space-y-2.5">
          <div className="flex items-center justify-between text-[11px]">
            <span className="text-ink-secondary font-medium">Engine Status</span>
            <span className="inline-flex items-center gap-1.5 font-mono text-[11px]">
              <span
                className={`w-1.5 h-1.5 rounded-full ${apiOnline ? "bg-emerald" : "bg-crimson"}`}
              />
              <span className={apiOnline ? "text-emerald" : "text-crimson"}>
                {apiOnline ? "ONLINE" : "OFFLINE"}
              </span>
            </span>
          </div>
          <button
            onClick={onResetDemo}
            className="w-full btn-secondary text-[11.5px] py-1.5 justify-center"
            title="Restore synthetic baseline dataset"
          >
            <RotateCcw className="w-3.5 h-3.5 text-ink-muted" />
            Reset Demo Dataset
          </button>
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Top Utility Header */}
        <header className="h-14 bg-surface border-b border-line px-6 flex items-center justify-between gap-4 sticky top-0 z-20">
          <div className="min-w-0">
            <h1 className="text-[15px] font-bold tracking-tight text-ink truncate">{meta.title}</h1>
            <p className="text-[11.5px] text-ink-muted truncate hidden md:block">{meta.subtitle}</p>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            {/* Period Selector */}
            <label className="flex items-center gap-1.5 px-2.5 py-1.5 bg-subtle border border-line rounded-[3px] text-xs">
              <Calendar className="w-3.5 h-3.5 text-ink-muted" />
              <select
                value={selectedPeriod}
                onChange={(e) => onPeriodChange(e.target.value)}
                className="bg-transparent font-mono text-[12px] font-medium text-ink focus:outline-none cursor-pointer"
                aria-label="Reporting period"
              >
                {periods.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </label>

            {/* Site Selector */}
            <label className="flex items-center gap-1.5 px-2.5 py-1.5 bg-subtle border border-line rounded-[3px] text-xs">
              <Building2 className="w-3.5 h-3.5 text-ink-muted" />
              <select
                value={selectedSite}
                onChange={(e) => onSiteChange(e.target.value)}
                className="bg-transparent text-[12px] font-medium text-ink focus:outline-none cursor-pointer"
                aria-label="Property site filter"
              >
                {sites.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </label>

            <button
              onClick={onQuickGenerateMbr}
              disabled={generatingQuickMbr}
              className="btn-primary whitespace-nowrap"
            >
              <FileText className="w-3.5 h-3.5" />
              {generatingQuickMbr ? "Generating..." : "Generate MBR"}
            </button>
          </div>
        </header>

        {/* Page Content */}
        <main className="p-6 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
