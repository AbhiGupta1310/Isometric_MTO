import React from "react";

export default function HeroSection() {
  return (
    <div className="mt-8 text-center animate-fade-in-up">
      <div className="mb-4 inline-flex items-center gap-2 rounded-full bg-blue-50 px-4 py-1.5 text-xs font-semibold text-blue-600 ring-1 ring-inset ring-blue-200">
        <span className="relative flex h-2 w-2">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-blue-600 opacity-75" />
          <span className="relative inline-flex h-2 w-2 rounded-full bg-blue-600" />
        </span>
        Powered by Gemini Vision AI
      </div>
      <h2 className="text-4xl font-extrabold tracking-tight sm:text-5xl">
        Isometric to{" "}
        <span className="bg-gradient-to-r from-blue-600 via-cyan-600 to-emerald-600 bg-clip-text text-transparent">
          MTO
        </span>
      </h2>
      <p className="mx-auto mt-4 max-w-xl text-base text-[var(--text-secondary)]">
        Upload a piping isometric drawing and let AI extract a complete
        Material Take-Off — pipes, fittings, flanges, valves, gaskets & bolts.
      </p>
    </div>
  );
}
