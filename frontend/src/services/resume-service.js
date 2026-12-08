import { request } from "../lib/api.js";
import { resumeSchema } from "../lib/contracts.js";

export function analyzeResume(file, { signal, onProgress, resumeId } = {}) {
  const data = new FormData();
  data.append("file", file);
  if (resumeId) data.append("resume_id", resumeId);
  return request("/resume/analyze", resumeSchema, {
    method: "POST", data, signal,
    onUploadProgress: ({ progress }) => {
      if (typeof progress === "number") onProgress?.(Math.round(progress * 100));
    },
  });
}

export function loadResume(resumeId, signal) {
  return request("/resume/" + encodeURIComponent(resumeId), resumeSchema, { signal, timeout: 8000 });
}

export function fetchResumeInformation(analysis) {
  return analysis ? resumeSchema.safeParse(analysis).data?.profile ?? null : null;
}
