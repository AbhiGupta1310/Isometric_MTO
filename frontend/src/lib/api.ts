/**
 * API client for communicating with the FastAPI backend.
 * Handles file uploads, job polling, and data retrieval.
 */

import { JobResponse } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Upload an isometric drawing file to the backend.
 * Returns immediately with a job_id for async polling.
 */
export async function uploadDrawing(
  file: File,
  onProgress?: (percent: number) => void
): Promise<JobResponse> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const formData = new FormData();
    formData.append("file", file);

    // Track upload progress
    xhr.upload.addEventListener("progress", (event) => {
      if (event.lengthComputable && onProgress) {
        const percent = Math.round((event.loaded / event.total) * 100);
        onProgress(percent);
      }
    });

    xhr.addEventListener("load", () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          const data: JobResponse = JSON.parse(xhr.responseText);
          resolve(data);
        } catch {
          reject(new Error("Failed to parse server response."));
        }
      } else {
        try {
          const errorData = JSON.parse(xhr.responseText);
          reject(new Error(errorData.detail || `Upload failed (${xhr.status})`));
        } catch {
          reject(new Error(`Upload failed with status ${xhr.status}`));
        }
      }
    });

    xhr.addEventListener("error", () => {
      reject(new Error("Network error. Please check if the backend is running."));
    });

    xhr.addEventListener("timeout", () => {
      reject(new Error("Upload timed out. Please try again."));
    });

    xhr.timeout = 300000; // 5 min timeout for large files + AI processing
    xhr.open("POST", `${API_BASE}/api/upload`);
    xhr.send(formData);
  });
}

/**
 * Poll for MTO extraction results.
 * Returns the current job status with results when completed.
 */
export async function getMTOResult(jobId: string): Promise<JobResponse> {
  const response = await fetch(`${API_BASE}/api/mto/${jobId}`);

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(
      errorData.detail || `Failed to fetch results (${response.status})`
    );
  }

  return response.json();
}

/**
 * Poll for job completion with retry logic.
 * Polls every 2 seconds until job is completed or failed.
 */
export async function pollForResults(
  jobId: string,
  onStatusUpdate?: (status: string) => void,
  maxAttempts: number = 90 // 3 minutes max
): Promise<JobResponse> {
  let attempts = 0;

  while (attempts < maxAttempts) {
    const result = await getMTOResult(jobId);

    if (onStatusUpdate) {
      onStatusUpdate(result.status);
    }

    if (result.status === "completed") {
      return result;
    }

    if (result.status === "failed") {
      throw new Error(result.error || "Extraction failed. Please try a different image.");
    }

    // Wait 2 seconds before next poll
    await new Promise((resolve) => setTimeout(resolve, 2000));
    attempts++;
  }

  throw new Error("Processing timed out. Please try again.");
}

/**
 * Get the CSV download URL for a completed job.
 */
export function getCSVDownloadUrl(jobId: string): string {
  return `${API_BASE}/api/mto/${jobId}/csv`;
}

/**
 * Get the Excel download URL for a completed job.
 */
export function getExcelDownloadUrl(jobId: string): string {
  return `${API_BASE}/api/mto/${jobId}/excel`;
}


/**
 * Get the uploaded image preview URL.
 */
export function getImageUrl(jobId: string): string {
  return `${API_BASE}/api/mto/${jobId}/image`;
}
