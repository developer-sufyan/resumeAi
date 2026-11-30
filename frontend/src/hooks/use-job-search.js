"use client";

import { useEffect, useRef, useState } from "react";
import { executeAgent, fetchLatestResults, searchJobs } from "@/services/job-service";
import { useWorkspace } from "@/components/shared/workspace-provider";

export function useJobSearch() {
  const { resume, setReport } = useWorkspace();
  const [pending, setPending] = useState(null);
  const [error, setError] = useState("");
  const active = useRef(null);
  useEffect(() => () => active.current?.abort(), []);

  async function run(mode, queries, filters) {
    if (active.current) return;
    const controller = new AbortController();
    active.current = controller;
    setPending(mode);
    setError("");
    try {
      let report;
      if (mode === "latest") report = await fetchLatestResults(controller.signal);
      else if (mode === "agent") report = await executeAgent(resume.file, controller.signal);
      else report = await searchJobs({ analysis: resume.analysis, queries }, controller.signal);
      if (!controller.signal.aborted) {
        const { profile, ...searchReport } = report;
        setReport({ ...searchReport, filters });
      }
    } catch (error) {
      if (!controller.signal.aborted) {
        setError(error.status === 404 && mode === "latest" ? "There are no recent results on the server yet." : error.message);
      }
    } finally {
      active.current = null;
      if (!controller.signal.aborted) setPending(null);
    }
  }

  return { pending, error, run };
}
