"use client";

import { useState, useCallback, useRef } from "react";
import { useRouter } from "next/navigation";
import { uploadDrawing, pollForResults } from "@/lib/api";
import HeroSection from "@/components/HeroSection";
import UploadCard from "@/components/UploadCard";
import FeatureCards from "@/components/FeatureCards";

const ALLOWED_TYPES = [
  "image/png",
  "image/jpeg",
  "image/jpg",
  "application/pdf",
];
const MAX_FILE_SIZE = 20 * 1024 * 1024; // 20 MB

type UploadState = "idle" | "selected" | "uploading" | "processing" | "error";

export default function HomePage() {
  const router = useRouter();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [state, setState] = useState<UploadState>("idle");
  const [file, setFile] = useState<File | null>(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [processingStatus, setProcessingStatus] = useState("");
  const [error, setError] = useState("");
  const [isDragOver, setIsDragOver] = useState(false);

  const validateFile = (f: File): string | null => {
    if (!ALLOWED_TYPES.includes(f.type)) {
      return `Unsupported file type "${f.type}". Please upload a PNG, JPG, or PDF file.`;
    }
    if (f.size > MAX_FILE_SIZE) {
      return `File size (${(f.size / (1024 * 1024)).toFixed(1)} MB) exceeds the 20 MB limit.`;
    }
    return null;
  };

  const handleFileSelect = useCallback((f: File) => {
    const validationError = validateFile(f);
    if (validationError) {
      setError(validationError);
      setState("error");
      return;
    }
    setFile(f);
    setError("");
    setState("selected");
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragOver(false);
      const droppedFile = e.dataTransfer.files[0];
      if (droppedFile) handleFileSelect(droppedFile);
    },
    [handleFileSelect]
  );

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
  }, []);

  const handleInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const f = e.target.files?.[0];
      if (f) handleFileSelect(f);
    },
    [handleFileSelect]
  );

  const handleUpload = async () => {
    if (!file) return;

    try {
      // Upload phase
      setState("uploading");
      setUploadProgress(0);

      const jobResponse = await uploadDrawing(file, (percent) => {
        setUploadProgress(percent);
      });

      // Processing phase
      setState("processing");
      setProcessingStatus("AI pipeline analyzing drawing...");

      const result = await pollForResults(jobResponse.job_id, (status) => {
        if (status === "processing") {
          setProcessingStatus("Extracting components from isometric...");
        }
      });

      // Navigate to results
      if (result.status === "completed") {
        router.push(`/results/${result.job_id}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
      setState("error");
    }
  };

  const handleReset = () => {
    setFile(null);
    setState("idle");
    setError("");
    setUploadProgress(0);
    setProcessingStatus("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  return (
    <div className="flex flex-col items-center gap-12">
      <HeroSection />

      <UploadCard
        state={state}
        file={file}
        uploadProgress={uploadProgress}
        processingStatus={processingStatus}
        error={error}
        isDragOver={isDragOver}
        fileInputRef={fileInputRef}
        handleDrop={handleDrop}
        handleDragOver={handleDragOver}
        handleDragLeave={handleDragLeave}
        handleInputChange={handleInputChange}
        handleUpload={handleUpload}
        handleReset={handleReset}
      />

      <FeatureCards />
    </div>
  );
}
