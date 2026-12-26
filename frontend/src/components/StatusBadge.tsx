import React from "react";

interface StatusBadgeProps {
  label: string;
  tone?: "neutral" | "positive" | "warning" | "danger" | "info";
}

const TONE_CLASSES: Record<NonNullable<StatusBadgeProps["tone"]>, string> = {
  neutral: "bg-subtle text-ink-secondary border-line-strong",
  positive: "bg-emerald-soft text-emerald border-emerald/25",
  warning: "bg-amber-soft text-amber border-amber/25",
  danger: "bg-crimson-soft text-crimson border-crimson/25",
  info: "bg-[#EFF4FF] text-[#1D4ED8] border-[#1D4ED8]/25",
};

export function inferTone(status: string): NonNullable<StatusBadgeProps["tone"]> {
  const s = status.toLowerCase();
  if (["approved", "on target", "resolved", "committed", "low"].includes(s)) return "positive";
  if (["at risk", "critical", "breached", "escalated", "error", "rejected", "changes requested"].includes(s)) return "danger";
  if (["watch", "high", "warning", "in review", "open", "acknowledged", "in progress"].includes(s)) return "warning";
  if (["validated", "qbr", "mbr"].includes(s)) return "info";
  return "neutral";
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label, tone }) => {
  const resolved = tone ?? inferTone(label);
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 text-[11px] font-semibold tracking-tight border rounded-[2px] whitespace-nowrap ${TONE_CLASSES[resolved]}`}
    >
      {label}
    </span>
  );
};
