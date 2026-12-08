"use client";

import { useEffect, useRef, useState } from "react";
import { PDF_LIMIT } from "@/lib/constants";
import { executeAgent } from "@/services/job-service";
import { analyzeResume } from "@/services/resume-service";
import { useWorkspace } from "@/components/shared/workspace-provider";

export function useResume() {
  const { ready, resumeId, setResume, setReport } = useWorkspace();
  const [task, setTask] = useState({ status: "idle", progress: 0, error: "" });
  const controller = useRef(null);

  useEffect(() => () => controller.current?.abort(), []);

  async function upload(file, { search = false } = {}) {
    if (!file || !ready || controller.current) return;
    if (file.size > PDF_LIMIT || file.size === 0 || !file.name.toLowerCase().endsWith(".pdf")) {
      setTask({ status: "error", progress: 0, error: "Choose a non-empty PDF no larger than 10 MB." });
      return;
    }
    const active = new AbortController();
    controller.current = active;
    setTask({ status: "validating", progress: 0, error: "" });
    try {
      const header = await file.slice(0, 5).text();
      if (header !== "%PDF-") throw new Error("This file does not have a valid PDF header.");
      if (active.signal.aborted) return;
      setTask({ status: "uploading", progress: 0, error: "" });
      const onProgress = (progress) => {
        if (!active.signal.aborted) {
          setTask({ status: progress === 100 ? "analyzing" : "uploading", progress, error: "" });
        }
      };
      let analysis, report;
      if (search) {
        const { resume_id, profile, ...results } = await executeAgent(file, active.signal, onProgress, resumeId);
        analysis = { resume_id, profile };
        report = results;
      } else {
        analysis = await analyzeResume(file, { signal: active.signal, onProgress, resumeId });
      }
      if (!active.signal.aborted) {
        setResume({ analysis, file, name: file.name, analyzedAt: new Date().toISOString() });
        if (report) setReport(report);
        setTask({ status: "success", progress: 100, error: "" });
        return analysis;
      }
    } catch (error) {
      if (!active.signal.aborted) setTask({ status: "error", progress: 0, error: error.message });
    } finally {
      controller.current = null;
    }
  }

  function reset() {
    controller.current?.abort();
    setTask({ status: "idle", progress: 0, error: "" });
  }

  return { task, upload, reset, pending: ["validating", "uploading", "analyzing"].includes(task.status) };
}
