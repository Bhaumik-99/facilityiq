import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Upload,
} from "lucide-react";
import { api } from "../api/client";
import type { IngestionBatch } from "../types";
import { StatusBadge } from "../components/StatusBadge";

interface IngestionPageProps {
  onDataCommitted: (affectedPeriods: string[]) => void;
}

export const IngestionPage: React.FC<IngestionPageProps> = ({ onDataCommitted }) => {
  const [batches, setBatches] = useState<IngestionBatch[]>([]);
  const [selectedBatch, setSelectedBatch] = useState<IngestionBatch | null>(null);
  const [uploading, setUploading] = useState(false);
  const [committing, setCommitting] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const loadBatches = async () => {
    try {
      const res = await api.listBatches();
      setBatches(res.batches);
      if (!selectedBatch && res.batches.length > 0) {
        setSelectedBatch(res.batches[0]);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load ingestion batches");
    }
  };

  useEffect(() => {
    loadBatches();
  }, []);

  const handleFiles = async (fileList: FileList | File[]) => {
    const arr = Array.from(fileList);
    if (!arr.length) return;
    setError(null);
    setNotice(null);
    setUploading(true);
    try {
      const res = await api.uploadFiles(arr);
      await loadBatches();
      if (res.batches.length > 0) {
        setSelectedBatch(res.batches[0]);
        setNotice(
          `Validated ${res.batches.length} file(s). Review audit findings below and click Approve & Commit to consolidate clean records.`
        );
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleCommit = async (batchId: string) => {
    setError(null);
    setNotice(null);
    setCommitting(true);
    try {
      const res = await api.commitBatch(batchId);
      setSelectedBatch(res);
      await loadBatches();
      const periods = res.affected_periods ?? [];
      setNotice(
        `Committed ${res.valid_rows} clean record(s) into operational database${
          periods.length ? ` (periods: ${periods.join(", ")})` : ""
        }. Triggered ${res.alerts_triggered ?? 0} workflow alert(s).`
      );
      onDataCommitted(periods);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Commit failed");
    } finally {
      setCommitting(false);
    }
  };

  return (
    <div className="space-y-5">
      {/* Top 2-Column Upload + Sample Pack */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragOver(false);
            handleFiles(e.dataTransfer.files);
          }}
          className={`panel p-6 lg:col-span-7 flex flex-col justify-between transition-colors ${
            dragOver ? "border-crimson bg-crimson-soft/40" : ""
          }`}
        >
          <div>
            <div className="flex items-center justify-between">
              <h2 className="text-[14px] font-bold text-ink">Upload Operational Spreadsheets & Reports</h2>
              <span className="font-mono text-[11px] text-ink-muted">.XLSX · .CSV · .PDF</span>
            </div>
            <p className="text-[12.5px] text-ink-secondary mt-1">
              Drop one or multiple facility spreadsheets (complaints, maintenance expenses, energy logs) or site
              inspection PDFs. FacilityIQ auto-detects schema, flags anomalies, and stages clean records before commit.
            </p>
          </div>

          <div className="mt-5 border border-dashed border-line-strong bg-subtle rounded-[3px] p-6 text-center">
            <Upload className="w-6 h-6 text-ink-muted mx-auto mb-2" />
            <div className="text-[13px] font-semibold text-ink">
              {uploading ? "Running deterministic validation pipeline..." : "Drop Excel, CSV, or PDF files here"}
            </div>
            <div className="text-[11.5px] text-ink-muted mt-1">
              Supports multi-file upload (e.g., 3 Excel sheets simultaneously)
            </div>
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept=".xlsx,.xls,.csv,.pdf"
              className="hidden"
              onChange={(e) => e.target.files && handleFiles(e.target.files)}
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="btn-primary mt-4"
            >
              Select Files to Validate
            </button>
          </div>
        </div>

        {/* Sample Demo Files Pack */}
        <div className="panel p-5 lg:col-span-5 flex flex-col justify-between">
          <div>
            <div className="text-[10.5px] font-semibold uppercase tracking-[0.08em] text-crimson">
              Live Demo Dataset Pack
            </div>
            <h2 className="text-[14px] font-bold text-ink mt-1">
              Download Sample Jan 2026 Excel Files
            </h2>
            <p className="text-[12px] text-ink-secondary mt-1 leading-relaxed">
              Test the end-to-end ingestion workflow immediately. These spreadsheets include realistic{" "}
              <span className="font-mono font-medium text-ink">2026-01</span> records plus deliberate data defects
              (duplicate ticket ID, missing vendor, SLA flag mismatch, negative invoice) so you can inspect validation
              catching them in real time.
            </p>

            <div className="mt-4 space-y-2">
              {[
                { key: "complaints" as const, title: "complaints_jan2026.xlsx", sub: "7 rows · includes 1 duplicate, 1 missing vendor, 1 SLA mismatch" },
                { key: "expenses" as const, title: "expenses_jan2026.xlsx", sub: "6 rows · includes 1 emergency HVAC spike & 1 negative invoice" },
                { key: "energy" as const, title: "energy_jan2026.xlsx", sub: "4 rows · APAC property electricity, water & occupancy logs" },
              ].map((s) => (
                <a
                  key={s.key}
                  href={api.sampleFileUrl(s.key)}
                  download
                  className="flex items-center justify-between gap-3 px-3 py-2.5 bg-subtle border border-line hover:border-line-strong rounded-[3px] transition-colors"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <FileSpreadsheet className="w-4 h-4 text-emerald shrink-0" />
                    <div className="min-w-0">
                      <div className="font-mono text-[12px] font-semibold text-ink truncate">{s.title}</div>
                      <div className="text-[11px] text-ink-muted truncate">{s.sub}</div>
                    </div>
                  </div>
                  <Download className="w-3.5 h-3.5 text-ink-secondary shrink-0" />
                </a>
              ))}
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-line text-[11.5px] text-ink-muted">
            Demo flow: Download all 3 → Upload together → Commit clean rows → Switch period to{" "}
            <span className="font-mono text-ink font-medium">2026-01</span> → Generate MBR.
          </div>
        </div>
      </div>

      {error && (
        <div className="px-4 py-3 bg-crimson-soft border border-crimson/25 rounded-[3px] text-[12.5px] text-crimson font-medium">
          {error}
        </div>
      )}
      {notice && (
        <div className="px-4 py-3 bg-emerald-soft border border-emerald/25 rounded-[3px] text-[12.5px] text-emerald font-medium flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Validation Audit Inspector */}
      {selectedBatch && (
        <div className="panel overflow-hidden">
          <div className="px-5 py-3.5 border-b border-line flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="flex items-center gap-2.5">
                <span className="font-mono text-xs font-semibold text-ink-muted">{selectedBatch.batch_id}</span>
                <h3 className="text-[14px] font-bold text-ink">{selectedBatch.filename}</h3>
                <StatusBadge label={selectedBatch.dataset_type.toUpperCase()} tone="info" />
                <StatusBadge label={selectedBatch.status} />
              </div>
              <p className="text-[11.5px] text-ink-muted mt-0.5">
                Deterministic schema validation, deduplication, and anomaly audit report
              </p>
            </div>

            {selectedBatch.status === "Validated" && selectedBatch.valid_rows > 0 && (
              <button
                onClick={() => handleCommit(selectedBatch.batch_id)}
                disabled={committing}
                className="btn-primary"
              >
                <CheckCircle2 className="w-3.5 h-3.5" />
                {committing ? "Committing..." : `Approve & Commit ${selectedBatch.valid_rows} Clean Rows`}
              </button>
            )}
          </div>

          {/* Summary Counters */}
          <div className="grid grid-cols-2 sm:grid-cols-5 border-b border-line bg-subtle divide-x divide-line">
            {[
              { label: "Total Rows", value: selectedBatch.total_rows, cls: "text-ink" },
              { label: "Clean Valid", value: selectedBatch.valid_rows, cls: "text-emerald" },
              { label: "Duplicates Caught", value: selectedBatch.duplicate_rows, cls: "text-amber" },
              { label: "Warnings Cleaned", value: selectedBatch.warning_rows, cls: "text-amber" },
              { label: "Errors Rejected", value: selectedBatch.error_rows, cls: "text-crimson" },
            ].map((m) => (
              <div key={m.label} className="px-4 py-3">
                <div className="text-[10.5px] font-semibold uppercase tracking-[0.06em] text-ink-muted">{m.label}</div>
                <div className={`font-mono text-xl font-semibold tabular-nums mt-0.5 ${m.cls}`}>{m.value}</div>
              </div>
            ))}
          </div>

          {/* Row-level Validation Issues */}
          <div className="p-4">
            <h4 className="text-[12px] font-bold uppercase tracking-[0.06em] text-ink-secondary mb-2.5 flex items-center gap-1.5">
              <AlertTriangle className="w-3.5 h-3.5 text-amber" />
              Validation Findings ({selectedBatch.issues.length})
            </h4>
            {selectedBatch.issues.length === 0 ? (
              <div className="text-[12.5px] text-emerald bg-emerald-soft/60 border border-emerald/20 px-3.5 py-2.5 rounded-[3px]">
                Zero schema defects, duplicates, or anomalies detected in this batch.
              </div>
            ) : (
              <div className="overflow-x-auto border border-line rounded-[3px]">
                <table className="w-full data-table">
                  <thead>
                    <tr>
                      <th>Row</th>
                      <th>Field</th>
                      <th>Severity</th>
                      <th>Audit Finding & Remediation</th>
                    </tr>
                  </thead>
                  <tbody>
                    {selectedBatch.issues.map((iss, i) => (
                      <tr key={i}>
                        <td className="font-mono text-xs tabular-nums">#{iss.row}</td>
                        <td className="font-mono text-xs font-medium text-ink">{iss.field}</td>
                        <td>
                          <StatusBadge label={iss.severity} />
                        </td>
                        <td className="text-ink-secondary">{iss.message}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Ingestion Audit Log */}
      <div className="panel overflow-hidden">
        <div className="px-4 py-3 border-b border-line">
          <h3 className="text-[13px] font-bold text-ink">Ingestion History & Audit Log</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full data-table">
            <thead>
              <tr>
                <th>Batch ID</th>
                <th>Filename</th>
                <th>Dataset</th>
                <th className="text-right">Total</th>
                <th className="text-right">Valid</th>
                <th className="text-right">Dup / Err</th>
                <th>Status</th>
                <th className="text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {batches.map((b) => (
                <tr
                  key={b.batch_id}
                  onClick={() => setSelectedBatch(b)}
                  className={`cursor-pointer ${selectedBatch?.batch_id === b.batch_id ? "bg-subtle" : ""}`}
                >
                  <td className="font-mono text-xs font-semibold">{b.batch_id}</td>
                  <td className="font-medium text-ink">{b.filename}</td>
                  <td className="font-mono text-xs text-ink-secondary uppercase">{b.dataset_type}</td>
                  <td className="text-right font-mono tabular-nums">{b.total_rows}</td>
                  <td className="text-right font-mono tabular-nums text-emerald font-medium">{b.valid_rows}</td>
                  <td className="text-right font-mono tabular-nums text-ink-secondary">
                    {b.duplicate_rows} / {b.error_rows}
                  </td>
                  <td>
                    <StatusBadge label={b.status} />
                  </td>
                  <td className="text-right">
                    {b.status === "Validated" && b.valid_rows > 0 ? (
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleCommit(b.batch_id);
                        }}
                        disabled={committing}
                        className="text-xs font-semibold text-crimson hover:underline"
                      >
                        Commit
                      </button>
                    ) : (
                      <span className="text-xs text-ink-muted">Inspect</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
