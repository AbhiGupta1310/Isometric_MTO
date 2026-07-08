import React from "react";
import { getImageUrl } from "@/lib/api";
import type { DrawingMeta } from "@/lib/types";

interface MetadataPanelProps {
  jobId: string;
  meta: DrawingMeta;
}

export default function MetadataPanel({ jobId, meta }: MetadataPanelProps) {
  const fields = [
    { label: "Drawing No.", value: meta.drawing_no },
    { label: "Revision", value: meta.revision },
    { label: "Line Number", value: meta.line_number },
    { label: "NPS", value: meta.nps },
    { label: "Material Class", value: meta.material_class },
    { label: "Service", value: meta.service },
    { label: "Design Pressure", value: meta.design_pressure },
    { label: "Design Temp.", value: meta.design_temperature },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-3 animate-fade-in-up animate-delay-100">
      {/* Drawing Preview */}
      <div className="glass-card overflow-hidden lg:col-span-1">
        <div className="border-b border-[var(--border-color)] px-5 py-3">
          <h3 className="text-sm font-semibold text-[var(--text-primary)]">Drawing Preview</h3>
        </div>
        <div className="p-4">
          <div className="relative aspect-[4/3] overflow-hidden rounded-lg bg-[var(--bg-secondary)]">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={getImageUrl(jobId)}
              alt="Uploaded isometric drawing"
              className="h-full w-full object-contain"
              onError={(e) => {
                (e.target as HTMLImageElement).style.display = "none";
              }}
            />
          </div>
        </div>
      </div>

      {/* Metadata */}
      <div className="glass-card lg:col-span-2">
        <div className="border-b border-[var(--border-color)] px-5 py-3">
          <h3 className="text-sm font-semibold text-[var(--text-primary)]">Drawing Metadata</h3>
        </div>
        <div className="grid grid-cols-2 gap-3 p-5 sm:grid-cols-4">
          {fields.map((field, idx) => (
            <div key={idx} className="rounded-lg bg-[var(--bg-secondary)] p-3">
              <p className="text-[10px] font-medium uppercase tracking-widest text-[var(--text-muted)]">
                {field.label}
              </p>
              <p className="mt-1 truncate text-sm font-semibold text-[var(--text-primary)]">
                {field.value || "—"}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
