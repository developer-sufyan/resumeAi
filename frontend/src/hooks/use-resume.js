"use client";

import { useEffect, useRef, useState } from "react";
import { PDF_LIMIT } from "@/lib/constants";
import { analyzeResume } from "@/services/resume-service";
import { useWorkspace } from "@/components/shared/workspace-provider";

export function useResume() {
  const { setResume } = useWorkspace();
  const [task, setTask] = useState({ status: "idle", progress: 0, error: "" });
  const controller = useRef(null);

  useEffect(() => () => controller.current?.abort(), []);

  async function upload(file) {
    if (!file || controller.current) return;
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
      const analysis = await analyzeResume(file, {
        signal: active.signal,
        onProgress: (progress) => {
          if (!active.signal.aborted) {
            setTask({ status: progress === 100 ? "analyzing" : "uploading", progress, error: "" });
          }
        },
      });
      if (!active.signal.aborted) {
        setResume({ analysis, file, name: file.name, analyzedAt: new Date().toISOString() });
        setTask({ status: "success", progress: 100, error: "" });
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
