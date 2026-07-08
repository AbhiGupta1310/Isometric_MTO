import React from "react";
import { getCSVDownloadUrl, getExcelDownloadUrl } from "@/lib/api";
import type { MTOItem, ComponentCategory } from "@/lib/types";

interface MTOTableProps {
  jobId: string;
  items: MTOItem[];
}

function getConfidenceColor(confidence: number | null): string {
  if (confidence === null) return "text-[var(--text-muted)]";
  if (confidence >= 0.8) return "confidence-high";
  if (confidence >= 0.5) return "confidence-medium";
  return "confidence-low";
}

function getConfidenceBg(confidence: number | null): string {
  if (confidence === null) return "bg-gray-500/10";
  if (confidence >= 0.8) return "bg-emerald-500/10";
  if (confidence >= 0.5) return "bg-amber-500/10";
  return "bg-rose-500/10";
}

const CATEGORY_STYLES: Record<ComponentCategory, { color: string; bg: string; label: string }> = {
  PIPE: { color: "text-blue-700", bg: "bg-blue-50", label: "Pipe" },
  FITTING: { color: "text-cyan-700", bg: "bg-cyan-50", label: "Fitting" },
  FLANGE: { color: "text-violet-700", bg: "bg-violet-50", label: "Flange" },
  VALVE: { color: "text-amber-700", bg: "bg-amber-50", label: "Valve" },
  GASKET: { color: "text-emerald-700", bg: "bg-emerald-50", label: "Gasket" },
  BOLT: { color: "text-orange-700", bg: "bg-orange-50", label: "Bolt" },
  SUPPORT: { color: "text-pink-700", bg: "bg-pink-50", label: "Support" },
};

export default function MTOTable({ jobId, items }: MTOTableProps) {
  const headers = [
    "#",
    "Category",
    "Description",
    "Size (NPS)",
    "Schedule/Rating",
    "Material",
    "End Type",
    "Qty",
    "Unit",
    "Length (m)",
    "Confidence",
    "Remarks",
  ];

  return (
    <div className="glass-card overflow-hidden animate-fade-in-up animate-delay-300">
      <div className="flex items-center justify-between border-b border-[var(--border-color)] px-5 py-3">
        <h3 className="text-sm font-semibold text-[var(--text-primary)]">
          Material Take-Off ({items?.length || 0} items)
        </h3>
        <div className="flex gap-2">
          <a
            href={getCSVDownloadUrl(jobId)}
            download
            className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--bg-secondary)] px-3 py-1.5 text-xs font-medium text-[var(--text-secondary)] ring-1 ring-[var(--border-color)] transition-colors hover:text-[var(--text-primary)]"
          >
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="h-3.5 w-3.5">
              <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5M16.5 12 12 16.5m0 0L7.5 12m4.5 4.5V3" />
            </svg>
            CSV
          </a>
          <a
            href={getExcelDownloadUrl(jobId)}
            download
            className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--bg-secondary)] px-3 py-1.5 text-xs font-medium text-[var(--text-secondary)] ring-1 ring-[var(--border-color)] transition-colors hover:text-[var(--text-primary)] hover:text-emerald-600"
          >
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="h-3.5 w-3.5 text-emerald-600">
              <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5M16.5 12 12 16.5m0 0L7.5 12m4.5 4.5V3" />
            </svg>
            Excel
          </a>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="mto-table w-full">
          <thead>
            <tr className="border-b border-[var(--border-color)] bg-[var(--bg-secondary)]">
              {headers.map((header) => (
                <th
                  key={header}
                  className="px-3 py-2.5 text-left text-[10px] font-semibold uppercase tracking-widest text-[var(--text-muted)]"
                >
                  {header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {items.map((item: MTOItem, idx: number) => {
              const style = CATEGORY_STYLES[item.category] || CATEGORY_STYLES.PIPE;
              return (
                <tr
                  key={idx}
                  className="border-b border-[var(--border-color)]/50 transition-colors hover:bg-[var(--bg-card)]"
                >
                  <td className="px-3 py-2.5 text-[var(--text-muted)]">
                    {item.item_no}
                  </td>
                  <td className="px-3 py-2.5">
                    <span className={`inline-flex items-center rounded-md px-2 py-0.5 text-[10px] font-semibold ${style.color} ${style.bg} ring-1 ring-inset ring-current/10`}>
                      {style.label}
                    </span>
                  </td>
                  <td className="max-w-[200px] truncate px-3 py-2.5 text-[var(--text-primary)]" title={item.description}>
                    {item.description}
                  </td>
                  <td className="px-3 py-2.5 font-semibold text-[var(--text-primary)]">
                    {item.size_nps}
                  </td>
                  <td className="px-3 py-2.5 text-[var(--text-secondary)]">
                    {item.schedule_rating || "—"}
                  </td>
                  <td className="max-w-[120px] truncate px-3 py-2.5 text-[var(--text-secondary)]" title={item.material_spec || ""}>
                    {item.material_spec || "—"}
                  </td>
                  <td className="px-3 py-2.5 text-[var(--text-secondary)]">
                    {item.end_type || "—"}
                  </td>
                  <td className="px-3 py-2.5 font-semibold text-[var(--text-primary)]">
                    {item.quantity}
                  </td>
                  <td className="px-3 py-2.5 text-[var(--text-muted)]">
                    {item.unit}
                  </td>
                  <td className="px-3 py-2.5 text-[var(--text-secondary)]">
                    {item.length_m !== null ? item.length_m.toFixed(2) : "—"}
                  </td>
                  <td className="px-3 py-2.5">
                    {item.confidence !== null ? (
                      <div className="flex items-center gap-1.5">
                        <div className={`h-5 w-12 overflow-hidden rounded-full ${getConfidenceBg(item.confidence)}`}>
                          <div
                            className={`h-full rounded-full transition-all ${
                              item.confidence >= 0.8
                                ? "bg-emerald-500"
                                : item.confidence >= 0.5
                                ? "bg-amber-500"
                                : "bg-rose-500"
                            }`}
                            style={{ width: `${item.confidence * 100}%` }}
                          />
                        </div>
                        <span className={`text-[10px] font-mono ${getConfidenceColor(item.confidence)}`}>
                          {(item.confidence * 100).toFixed(0)}%
                        </span>
                      </div>
                    ) : (
                      <span className="text-[var(--text-muted)]">—</span>
                    )}
                  </td>
                  <td className="max-w-[100px] truncate px-3 py-2.5 text-[var(--text-muted)]" title={item.remarks || ""}>
                    {item.remarks || "—"}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
