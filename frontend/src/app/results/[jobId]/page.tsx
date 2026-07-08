"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { getMTOResult } from "@/lib/api";
import type { JobResponse } from "@/lib/types";

import ResultsHeader from "@/components/ResultsHeader";
import MetadataPanel from "@/components/MetadataPanel";
import SummaryGrid from "@/components/SummaryGrid";
import MTOTable from "@/components/MTOTable";

export default function ResultsPage() {
  const params = useParams();
  const router = useRouter();
  const jobId = params.jobId as string;

  const [data, setData] = useState<JobResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout>;

    async function fetchData() {
      try {
        const result = await getMTOResult(jobId);
        if (cancelled) return;

        setData(result);

        if (result.status === "pending" || result.status === "processing") {
          // Keep polling
          timer = setTimeout(fetchData, 2000);
        } else {
          setLoading(false);
        }
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Failed to load results.");
        setLoading(false);
      }
    }

    fetchData();

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [jobId]);

  // Loading / Processing state
  if (loading || (data && (data.status === "pending" || data.status === "processing"))) {
    return (
      <div className="flex flex-col items-center justify-center gap-6 py-24">
        <div className="relative flex h-20 w-20 items-center justify-center rounded-2xl bg-violet-500/10 animate-pulse-glow">
          <svg className="h-12 w-12 animate-spin-slow" viewBox="0 0 50 50">
            <circle cx="25" cy="25" r="20" fill="none" stroke="rgba(139, 92, 246, 0.2)" strokeWidth="3" />
            <circle cx="25" cy="25" r="20" fill="none" stroke="url(#g2)" strokeWidth="3" strokeDasharray="80 126" strokeLinecap="round" />
            <defs>
              <linearGradient id="g2" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stopColor="#8b5cf6" />
                <stop offset="100%" stopColor="#06b6d4" />
              </linearGradient>
            </defs>
          </svg>
        </div>
        <div className="text-center">
          <p className="text-lg font-semibold text-[var(--text-primary)]">Analyzing Drawing...</p>
          <p className="mt-2 text-sm text-[var(--text-secondary)]">
            AI pipeline is extracting components. This may take 15-30 seconds.
          </p>
        </div>
      </div>
    );
  }

  // Error state
  if (error || data?.status === "failed") {
    return (
      <div className="flex flex-col items-center justify-center gap-6 py-24">
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-rose-500/10">
          <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="h-8 w-8 text-rose-400">
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m9-.75a9 9 0 1 1-18 0 9 9 0 0 1 18 0Zm-9 3.75h.008v.008H12v-.008Z" />
          </svg>
        </div>
        <div className="text-center">
          <p className="text-lg font-semibold text-rose-400">Extraction Failed</p>
          <p className="mt-2 max-w-md text-sm text-[var(--text-secondary)]">
            {error || data?.error || "An unexpected error occurred."}
          </p>
        </div>
        <button
          onClick={() => router.push("/")}
          className="rounded-xl bg-[var(--bg-card)] px-6 py-2.5 text-sm font-medium text-[var(--text-primary)] ring-1 ring-[var(--border-color)] transition-colors hover:bg-[var(--bg-card-hover)]"
        >
          ← Try Another Drawing
        </button>
      </div>
    );
  }

  if (!data?.result) return null;

  const { drawing_meta: meta, items, summary } = data.result;

  return (
    <div className="space-y-6">
      <ResultsHeader
        jobId={jobId}
        filename={data.filename}
        itemCount={items?.length || 0}
        isMock={data.is_mock}
        onBack={() => router.push("/")}
      />

      <MetadataPanel jobId={jobId} meta={meta} />

      <SummaryGrid summary={summary} />

      <MTOTable jobId={jobId} items={items} />
    </div>
  );
}
