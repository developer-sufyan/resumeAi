import { request } from "../lib/api.js";
import { agentSchema, reportSchema } from "../lib/contracts.js";

export async function searchJobs({ analysis, queries }, signal) {
  if (!analysis) {
    return request("/jobs/search", reportSchema, {
      method: "POST", data: { profile: {}, queries }, signal,
    });
  }
  const data = { resume_id: analysis.resume_id, queries };
  try {
    return await request("/jobs/search", reportSchema, { method: "POST", data, signal });
  } catch (error) {
    if (error.status !== 404) throw error;
    return request("/jobs/search", reportSchema, {
      method: "POST", data: { profile: analysis.profile, queries }, signal,
    });
  }
}

export function executeAgent(file, signal, onProgress, resumeId) {
  const data = new FormData();
  data.append("file", file);
  if (resumeId) data.append("resume_id", resumeId);
  return request("/agent/run", agentSchema, {
    method: "POST", data, signal,
    onUploadProgress: ({ progress }) => {
      if (typeof progress === "number") onProgress?.(Math.round(progress * 100));
    },
  });
}

export function fetchLatestResults(signal) {
  return request("/jobs/results", reportSchema, { signal });
}
