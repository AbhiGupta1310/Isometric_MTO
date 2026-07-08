import React from "react";
import type { MTOSummary } from "@/lib/types";

interface SummaryGridProps {
  summary: MTOSummary;
}

export default function SummaryGrid({ summary }: SummaryGridProps) {
  const cards = [
    {
      label: "Pipe Length",
      value: `${summary.total_pipe_length_m.toFixed(2)} m`,
      color: "from-blue-500 to-blue-600",
      icon: "📏",
    },
    {
      label: "Fittings",
      value: summary.fittings.toString(),
      color: "from-cyan-500 to-cyan-600",
      icon: "🔧",
    },
    {
      label: "Flanges",
      value: summary.flanges.toString(),
      color: "from-violet-500 to-violet-600",
      icon: "⚙️",
    },
    {
      label: "Valves",
      value: summary.valves.toString(),
      color: "from-amber-500 to-amber-600",
      icon: "🔶",
    },
    {
      label: "Gaskets",
      value: summary.gaskets.toString(),
      color: "from-emerald-500 to-emerald-600",
      icon: "⭕",
    },
    {
      label: "Bolt Sets",
      value: summary.bolt_sets.toString(),
      color: "from-orange-500 to-orange-600",
      icon: "🔩",
    },
    {
      label: "Field Welds",
      value: summary.field_welds.toString(),
      color: "from-rose-500 to-rose-600",
      icon: "🔥",
    },
  ];

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-7 animate-fade-in-up animate-delay-200">
      {cards.map((card, idx) => (
        <div key={idx} className="glass-card p-4 transition-all duration-300 hover:scale-[1.03]">
          <div className="flex items-center gap-2">
            <span className="text-lg">{card.icon}</span>
            <p className="text-[10px] font-medium uppercase tracking-widest text-[var(--text-muted)]">
              {card.label}
            </p>
          </div>
          <p className={`mt-2 text-2xl font-extrabold bg-gradient-to-r ${card.color} bg-clip-text text-transparent`}>
            {card.value}
          </p>
        </div>
      ))}
    </div>
  );
}
