import React, { useEffect, useState } from "react";
import {
  ChevronDown,
  ChevronRight,
  Database,
  FileSearch,
  Send,
  Terminal,
} from "lucide-react";
import { api } from "../api/client";
import type { AgentResponse } from "../types";

interface AgentPageProps {
  selectedPeriod: string;
  selectedSite: string;
  initialPrompt?: string | null;
  onConsumeInitialPrompt?: () => void;
}

interface ChatTurn {
  id: string;
  question: string;
  response: AgentResponse;
}

const SUGGESTED_QUERIES = [
  "What were the major operational issues this month?",
  "Why did maintenance expenditure increase in December?",
  "Which vendors are breaching SLA targets and have open backlogs?",
  "Compare Q4 2025 vs Q3 2025 operational performance and OpEx.",
];

const REGISTERED_TOOLS = [
  { name: "get_monthly_kpis", desc: "Deterministic Pandas KPI, SLA & MoM engine" },
  { name: "get_breached_and_open_tickets", desc: "Overdue & SLA-breached work order lookup" },
  { name: "get_expense_analysis", desc: "Category OpEx variance & outlier invoices" },
  { name: "get_vendor_performance", desc: "Contractor SLA adherence & resolution speed" },
  { name: "compare_quarters", desc: "QBR QoQ metrics & discipline cost bridge" },
  { name: "search_operational_notes", desc: "TF-IDF RAG over ingested PDF RCAs & audits" },
];

export const AgentPage: React.FC<AgentPageProps> = ({
  selectedPeriod,
  selectedSite,
  initialPrompt,
  onConsumeInitialPrompt,
}) => {
  const [input, setInput] = useState("");
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expandedTrace, setExpandedTrace] = useState<Record<string, boolean>>({});

  const submitQuestion = async (qText: string) => {
    const trimmed = qText.trim();
    if (!trimmed || loading) return;
    setError(null);
    setLoading(true);
    setInput("");
    try {
      const res = await api.queryAgent(trimmed, selectedPeriod, selectedSite);
      setTurns((prev) => [...prev, { id: String(Date.now()), question: trimmed, response: res }]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Agent query failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (initialPrompt) {
      submitQuestion(initialPrompt);
      onConsumeInitialPrompt?.();
    }
  }, [initialPrompt]);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
      {/* Main Operations Console */}
      <div className="lg:col-span-8 flex flex-col gap-4">
        {/* Prompt Bar & Quick Queries */}
        <div className="panel p-4">
          <div className="flex items-center justify-between mb-2.5">
            <span className="text-[11px] font-semibold uppercase tracking-[0.07em] text-ink-secondary">
              Natural Language Operational Query
            </span>
            <span className="font-mono text-[11px] text-ink-muted">
              Scope: {selectedPeriod} · {selectedSite}
            </span>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              submitQuestion(input);
            }}
            className="flex gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about SLA breaches, OpEx spikes, vendor backlogs, or QBR trends..."
              className="flex-1 px-3 py-2 text-[13px] bg-subtle border border-line-strong rounded-[3px] focus:outline-none focus:border-ink"
            />
            <button type="submit" disabled={loading || !input.trim()} className="btn-primary px-4">
              <Send className="w-3.5 h-3.5" />
              {loading ? "Running..." : "Query"}
            </button>
          </form>

          <div className="mt-3 flex flex-wrap gap-1.5">
            {SUGGESTED_QUERIES.map((q) => (
              <button
                key={q}
                type="button"
                disabled={loading}
                onClick={() => submitQuestion(q)}
                className="text-[11.5px] px-2.5 py-1 bg-subtle hover:bg-canvas border border-line rounded-[2px] text-ink-secondary hover:text-ink transition-colors text-left"
              >
                {q}
              </button>
            ))}
          </div>
        </div>

        {error && (
          <div className="px-4 py-3 bg-crimson-soft border border-crimson/25 rounded-[3px] text-[12.5px] text-crimson">
            {error}
          </div>
        )}

        {/* Empty State */}
        {turns.length === 0 && !loading && (
          <div className="panel p-8 text-center">
            <Database className="w-6 h-6 text-ink-muted mx-auto mb-2.5" />
            <div className="text-[14px] font-bold text-ink">Deterministic Operations Intelligence</div>
            <p className="text-[12.5px] text-ink-secondary max-w-lg mx-auto mt-1.5 leading-relaxed">
              Every financial figure, complaint count, and SLA percentage is computed directly by Python database tools
              — never fabricated. Click a prompt above to inspect live numbers, cited work orders, and RAG engineering
              notes.
            </p>
          </div>
        )}

        {/* Conversation Transcript */}
        <div className="space-y-4">
          {turns.map((turn) => {
            const isOpen = !!expandedTrace[turn.id];
            return (
              <div key={turn.id} className="panel overflow-hidden">
                {/* User Query Header */}
                <div className="px-4 py-3 bg-subtle border-b border-line flex items-center justify-between gap-3">
                  <div className="text-[13px] font-bold text-ink">{turn.question}</div>
                  <span className="font-mono text-[10.5px] text-ink-muted shrink-0">
                    {turn.response.period} · {turn.response.site}
                  </span>
                </div>

                {/* Grounded Answer */}
                <div className="p-4 space-y-4">
                  <div className="text-[13px] text-ink leading-relaxed whitespace-pre-line font-normal">
                    {turn.response.answer}
                  </div>

                  {/* Recommended Actions */}
                  {turn.response.recommended_actions.length > 0 && (
                    <div className="bg-subtle border-l-2 border-crimson px-3.5 py-2.5">
                      <div className="text-[10.5px] font-bold uppercase tracking-[0.07em] text-crimson mb-1.5">
                        Recommended Actions
                      </div>
                      <ul className="space-y-1 text-[12.5px] text-ink">
                        {turn.response.recommended_actions.map((act, idx) => (
                          <li key={idx} className="flex gap-2">
                            <span className="font-mono text-xs text-ink-muted">{idx + 1}.</span>
                            <span>{act}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Evidence Citations */}
                  {turn.response.evidence.length > 0 && (
                    <div>
                      <div className="text-[10.5px] font-bold uppercase tracking-[0.07em] text-ink-secondary mb-2 flex items-center gap-1.5">
                        <FileSearch className="w-3.5 h-3.5 text-ink-muted" />
                        Cited Operational Evidence ({turn.response.evidence.length})
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                        {turn.response.evidence.map((ev, idx) => (
                          <div
                            key={idx}
                            className="px-2.5 py-2 bg-subtle border border-line rounded-[2px] text-[11.5px]"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-mono font-semibold text-ink truncate">{ev.ref}</span>
                              <span className="text-[10px] font-semibold uppercase text-ink-muted shrink-0">
                                {ev.type}
                              </span>
                            </div>
                            <div className="text-ink-secondary mt-0.5 truncate" title={ev.detail}>
                              {ev.detail}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Tool Execution Trace */}
                  <div className="pt-2 border-t border-line">
                    <button
                      type="button"
                      onClick={() =>
                        setExpandedTrace((prev) => ({ ...prev, [turn.id]: !prev[turn.id] }))
                      }
                      className="flex items-center justify-between w-full text-[11.5px] font-mono text-ink-secondary hover:text-ink"
                    >
                      <span className="inline-flex items-center gap-1.5">
                        {isOpen ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
                        <Terminal className="w-3.5 h-3.5 text-crimson" />
                        <span>
                          Tool Execution Trace ({turn.response.tool_trace.length} calls · {turn.response.mode})
                        </span>
                      </span>
                      <span className="text-ink-muted">
                        {turn.response.tool_trace
                          .reduce((acc, t) => acc + t.duration_ms, 0)
                          .toFixed(1)}{" "}
                        ms
                      </span>
                    </button>

                    {isOpen && (
                      <div className="mt-2.5 space-y-2">
                        {turn.response.tool_trace.map((tr, i) => (
                          <div
                            key={i}
                            className="bg-[#15181C] text-[#E6E8EC] p-3 rounded-[3px] font-mono text-[11px] overflow-x-auto"
                          >
                            <div className="flex items-center justify-between text-[#9AA2AE] mb-1">
                              <span className="text-white font-semibold">
                                {tr.tool}({JSON.stringify(tr.args)})
                              </span>
                              <span>{tr.duration_ms} ms</span>
                            </div>
                            <pre className="text-[10.5px] text-[#C5CCD6] whitespace-pre-wrap max-h-48 overflow-y-auto">
                              {JSON.stringify(tr.result_preview, null, 2)}
                            </pre>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Right Sidebar: Tool Architecture Reference */}
      <aside className="lg:col-span-4 space-y-4">
        <div className="panel p-4">
          <div className="text-[10.5px] font-bold uppercase tracking-[0.08em] text-crimson">
            Deterministic Architecture
          </div>
          <h3 className="text-[13.5px] font-bold text-ink mt-1">Registered Python & RAG Tools</h3>
          <p className="text-[12px] text-ink-secondary mt-1 leading-relaxed">
            Calculations run deterministically via Pandas and SQLAlchemy. The agent selects tools and synthesizes
            evidence rather than guessing financial or SLA figures.
          </p>

          <div className="mt-3.5 divide-y divide-line border-t border-line">
            {REGISTERED_TOOLS.map((t) => (
              <div key={t.name} className="py-2.5">
                <div className="font-mono text-[11.5px] font-semibold text-ink">{t.name}()</div>
                <div className="text-[11.5px] text-ink-muted mt-0.5">{t.desc}</div>
              </div>
            ))}
          </div>
        </div>
      </aside>
    </div>
  );
};
