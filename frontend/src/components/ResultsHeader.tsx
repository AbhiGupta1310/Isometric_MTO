import React from "react";
import { getCSVDownloadUrl, getExcelDownloadUrl } from "@/lib/api";

interface ResultsHeaderProps {
  jobId: string;
  filename: string;
  itemCount: number;
  isMock: boolean;
  onBack: () => void;
}

export default function ResultsHeader({
  jobId,
  filename,
  itemCount,
  isMock,
  onBack,
}: ResultsHeaderProps) {
  return (
    <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between animate-fade-in-up">
      <div>
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
            className="rounded-lg p-1.5 text-[var(--text-muted)] transition-colors hover:bg-[var(--bg-card)] hover:text-[var(--text-primary)]"
          >
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="h-5 w-5">
              <path strokeLinecap="round" strokeLinejoin="round" d="M10.5 19.5 3 12m0 0 7.5-7.5M3 12h18" />
            </svg>
          </button>
          <h2 className="text-2xl font-bold text-[var(--text-primary)]">
            MTO Results
          </h2>
          {isMock && (
            <span className="rounded-full bg-amber-500/10 px-2.5 py-0.5 text-[10px] font-semibold text-amber-400 ring-1 ring-inset ring-amber-500/20">
              DEMO MODE
            </span>
          )}
        </div>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">
          {filename} · {itemCount} items extracted
        </p>
      </div>

      <div className="flex gap-2">
        <a
          href={getCSVDownloadUrl(jobId)}
          download
          className="inline-flex items-center gap-2 rounded-xl bg-[var(--accent-blue)] px-5 py-2.5 text-sm font-bold text-white shadow-lg shadow-blue-500/10 transition-all hover:brightness-105 hover:shadow-blue-500/25"
        >
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="h-4 w-4">
            <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5M16.5 12 12 16.5m0 0L7.5 12m4.5 4.5V3" />
          </svg>
          Export CSV
        </a>
        <a
          href={getExcelDownloadUrl(jobId)}
          download
          className="inline-flex items-center gap-2 rounded-xl bg-[var(--accent-emerald)] px-5 py-2.5 text-sm font-bold text-white shadow-lg shadow-emerald-500/10 transition-all hover:brightness-105 hover:shadow-emerald-500/25"
        >
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="h-4 w-4">
            <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5M16.5 12 12 16.5m0 0L7.5 12m4.5 4.5V3" />
          </svg>
          Export Excel
        </a>
        <button
          onClick={onBack}
          className="rounded-xl bg-[var(--bg-card)] px-5 py-2.5 text-sm font-medium text-[var(--text-primary)] ring-1 ring-[var(--border-color)] transition-colors hover:bg-[var(--bg-card-hover)]"
        >
          New Upload
        </button>
      </div>
    </div>
  );
}
