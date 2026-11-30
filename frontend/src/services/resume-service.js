import { request } from "../lib/api.js";
import { resumeSchema } from "../lib/contracts.js";

export function analyzeResume(file, { signal, onProgress } = {}) {
  const data = new FormData();
  data.append("file", file);
  return request("/resume/analyze", resumeSchema, {
    method: "POST", data, signal,
    onUploadProgress: ({ progress }) => {
      if (typeof progress === "number") onProgress?.(Math.round(progress * 100));
    },
  });
}

export function fetchResumeInformation(analysis) {
  // The current API returns the profile on analyze and exposes no resume read endpoint.
  return analysis ? resumeSchema.safeParse(analysis).data?.profile ?? null : null;
}
