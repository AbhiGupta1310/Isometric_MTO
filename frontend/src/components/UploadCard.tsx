import React from "react";

type UploadState = "idle" | "selected" | "uploading" | "processing" | "error";

interface UploadCardProps {
  state: UploadState;
  file: File | null;
  uploadProgress: number;
  processingStatus: string;
  error: string;
  isDragOver: boolean;
  fileInputRef: React.RefObject<HTMLInputElement | null>;
  handleDrop: (e: React.DragEvent) => void;
  handleDragOver: (e: React.DragEvent) => void;
  handleDragLeave: (e: React.DragEvent) => void;
  handleInputChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
  handleUpload: () => void;
  handleReset: () => void;
}

export default function UploadCard({
  state,
  file,
  uploadProgress,
  processingStatus,
  error,
  isDragOver,
  fileInputRef,
  handleDrop,
  handleDragOver,
  handleDragLeave,
  handleInputChange,
  handleUpload,
  handleReset,
}: UploadCardProps) {
  return (
    <div className="w-full max-w-2xl animate-fade-in-up animate-delay-200">
      <div className="glass-card glow-blue p-8">
        {/* Drag & Drop Zone */}
        {(state === "idle" || state === "error") && (
          <div
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onClick={() => fileInputRef.current?.click()}
            className={`
              group cursor-pointer rounded-xl border-2 border-dashed p-12 text-center
              transition-all duration-300 ease-out
              ${isDragOver
                ? "border-blue-400 bg-blue-500/10 scale-[1.02]"
                : "border-[var(--border-color)] hover:border-blue-500/50 hover:bg-[var(--bg-card)]"
              }
            `}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".png,.jpg,.jpeg,.pdf"
              onChange={handleInputChange}
              className="hidden"
            />

            <div className={`
              mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl
              transition-all duration-300
              ${isDragOver
                ? "bg-blue-500/20 scale-110"
                : "bg-[var(--bg-card)] group-hover:bg-blue-500/10"
              }
            `}>
              <svg
                xmlns="http://www.w3.org/2000/svg"
                fill="none"
                viewBox="0 0 24 24"
                strokeWidth={1.5}
                stroke="currentColor"
                className={`h-8 w-8 transition-colors ${isDragOver ? "text-blue-400" : "text-[var(--text-muted)] group-hover:text-blue-400"}`}
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-13.5-9L12 3m0 0 4.5 4.5M12 3v13.5"
                />
              </svg>
            </div>

            <p className="text-base font-semibold text-[var(--text-primary)]">
              {isDragOver ? "Drop your drawing here" : "Drop isometric drawing here"}
            </p>
            <p className="mt-1 text-sm text-[var(--text-secondary)]">
              or click to browse files
            </p>
            <p className="mt-3 text-xs text-[var(--text-muted)]">
              PNG, JPG, or PDF · Max 20 MB
            </p>
          </div>
        )}

        {/* File Selected */}
        {state === "selected" && file && (
          <div className="space-y-6">
            <div className="flex items-center gap-4 rounded-xl bg-[var(--bg-secondary)] p-4">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg bg-blue-50">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="h-6 w-6 text-blue-600">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z" />
                </svg>
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate font-medium text-[var(--text-primary)]">
                  {file.name}
                </p>
                <p className="text-sm text-[var(--text-muted)]">
                  {(file.size / (1024 * 1024)).toFixed(2)} MB ·{" "}
                  {file.type.split("/")[1].toUpperCase()}
                </p>
              </div>
              <button
                onClick={handleReset}
                className="rounded-lg p-2 text-[var(--text-muted)] transition-colors hover:bg-[var(--bg-card)] hover:text-[var(--text-primary)]"
              >
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="h-5 w-5">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 18 18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <button
              onClick={handleUpload}
              className="w-full rounded-xl bg-[var(--accent-blue)] px-6 py-3.5 text-sm font-bold text-white shadow-lg shadow-blue-500/10 transition-all hover:brightness-105 hover:shadow-blue-500/25 active:scale-[0.98]"
            >
              Extract MTO with AI
            </button>
          </div>
        )}

        {/* Uploading */}
        {state === "uploading" && (
          <div className="space-y-6 text-center">
            <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-50 animate-pulse-glow">
              <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="h-8 w-8 text-blue-600 animate-bounce">
                <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-13.5-9L12 3m0 0 4.5 4.5M12 3v13.5" />
              </svg>
            </div>
            <div>
              <p className="font-semibold text-[var(--text-primary)]">Uploading...</p>
              <p className="mt-1 text-sm text-[var(--text-secondary)]">
                {uploadProgress}% complete
              </p>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-[var(--bg-secondary)]">
              <div
                className="h-full rounded-full bg-gradient-to-r from-blue-500 to-cyan-500 transition-all duration-300"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
          </div>
        )}

        {/* Processing */}
        {state === "processing" && (
          <div className="space-y-6 text-center py-4">
            <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-2xl bg-violet-500/10 animate-pulse-glow">
              <div className="relative">
                <svg className="h-12 w-12 animate-spin-slow" viewBox="0 0 50 50">
                  <circle
                    cx="25" cy="25" r="20"
                    fill="none"
                    stroke="rgba(139, 92, 246, 0.2)"
                    strokeWidth="3"
                  />
                  <circle
                    cx="25" cy="25" r="20"
                    fill="none"
                    stroke="url(#gradient)"
                    strokeWidth="3"
                    strokeDasharray="80 126"
                    strokeLinecap="round"
                  />
                  <defs>
                    <linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="100%">
                      <stop offset="0%" stopColor="#8b5cf6" />
                      <stop offset="100%" stopColor="#06b6d4" />
                    </linearGradient>
                  </defs>
                </svg>
                <div className="absolute inset-0 flex items-center justify-center">
                  <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="h-5 w-5 text-violet-400">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904 9 18.75l-.813-2.846a4.5 4.5 0 0 0-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 0 0 3.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 0 0 3.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 0 0-3.09 3.09ZM18.259 8.715 18 9.75l-.259-1.035a3.375 3.375 0 0 0-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 0 0 2.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 0 0 2.455 2.456L21.75 6l-1.036.259a3.375 3.375 0 0 0-2.455 2.456ZM16.894 20.567 16.5 21.75l-.394-1.183a2.25 2.25 0 0 0-1.423-1.423L13.5 18.75l1.183-.394a2.25 2.25 0 0 0 1.423-1.423l.394-1.183.394 1.183a2.25 2.25 0 0 0 1.423 1.423l1.183.394-1.183.394a2.25 2.25 0 0 0-1.423 1.423Z" />
                  </svg>
                </div>
              </div>
            </div>
            <div>
              <p className="text-lg font-semibold text-[var(--text-primary)]">
                AI Pipeline Running
              </p>
              <p className="mt-2 text-sm text-[var(--text-secondary)]">
                {processingStatus}
              </p>
            </div>
            <div className="flex justify-center gap-6 text-xs text-[var(--text-muted)]">
              <span className="flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-600" />
                Pre-processing
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-violet-600 animate-pulse" />
                Vision Analysis
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-[var(--text-muted)]" />
                Validation
              </span>
            </div>
          </div>
        )}

        {/* Error */}
        {state === "error" && error && (
          <div className="mt-4 flex items-start gap-3 rounded-xl bg-rose-50 p-4 ring-1 ring-inset ring-rose-200">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="mt-0.5 h-5 w-5 shrink-0 text-rose-600">
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126ZM12 15.75h.007v.008H12v-.008Z" />
            </svg>
            <div className="flex-1">
              <p className="text-sm font-medium text-rose-600">{error}</p>
              <button
                onClick={handleReset}
                className="mt-2 text-xs font-medium text-rose-600 underline underline-offset-4 transition-colors hover:text-rose-700"
              >
                Try again
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
