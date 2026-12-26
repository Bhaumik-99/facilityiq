import React from "react";

interface KpiCardProps {
  label: string;
  value: string;
  delta?: string;
  deltaTone?: "positive" | "danger" | "neutral";
  footnote: string;
}

export const KpiCard: React.FC<KpiCardProps> = ({
  label,
  value,
  delta,
  deltaTone = "neutral",
  footnote,
}) => {
  const deltaColor =
    deltaTone === "positive"
      ? "text-emerald"
      : deltaTone === "danger"
      ? "text-crimson"
      : "text-ink-secondary";

  return (
    <div className="panel px-4 py-3.5 flex flex-col justify-between min-h-[108px]">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] font-semibold uppercase tracking-[0.07em] text-ink-secondary">
          {label}
        </span>
        {delta && (
          <span className={`font-mono text-[11px] font-semibold tabular-nums ${deltaColor}`}>
            {delta}
          </span>
        )}
      </div>
      <div className="font-mono text-[26px] font-semibold leading-none tracking-tight text-ink tabular-nums my-2">
        {value}
      </div>
      <div className="text-[11.5px] text-ink-muted truncate">{footnote}</div>
    </div>
  );
};
