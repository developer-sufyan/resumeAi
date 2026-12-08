"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { toast } from "sonner";
import { EMPTY_PREFERENCES } from "@/lib/constants";
import { matchSchema, resumeSchema } from "@/lib/contracts";
import { loadResume } from "@/services/resume-service";

const Workspace = createContext(null);
const keys = {
  resume: "rolepilot.resume.v1",
  resumeId: "rolepilot.resume-id.v1",
  saved: "rolepilot.saved.v1",
  preferences: "rolepilot.preferences.v1",
};

function read(storage, key, fallback) {
  try {
    return JSON.parse(storage.getItem(key)) ?? fallback;
  } catch {
    return fallback;
  }
}

function write(storage, key, data) {
  try {
    if (data === null) storage.removeItem(key);
    else storage.setItem(key, JSON.stringify(data));
  } catch {
    // In-memory state remains usable when a browser disables storage.
  }
}

export function WorkspaceProvider({ children }) {
  const [ready, setReady] = useState(false);
  const [resume, updateResume] = useState(null);
  const [resumeId, updateResumeId] = useState(null);
  const [saved, updateSaved] = useState([]);
  const [preferences, updatePreferences] = useState(EMPTY_PREFERENCES);
  const [report, setReport] = useState(null);
  const [draft, setDraft] = useState("");

  useEffect(() => {
    const cached = read(sessionStorage, keys.resume, null);
    const parsed = resumeSchema.safeParse(cached?.analysis);
    const identifier = read(localStorage, keys.resumeId, null) || parsed.data?.resume_id;
    const controller = new AbortController();
    if (parsed.success && typeof cached.name === "string") updateResume({ ...cached, analysis: parsed.data });
    if (typeof identifier === "string") {
      updateResumeId(identifier);
      loadResume(identifier, controller.signal).then((analysis) => {
        if (!controller.signal.aborted) {
          updateResume({ analysis, name: analysis.filename || cached?.name || "Saved resume" });
        }
      }).catch((error) => {
        if (error.status === 404 && !controller.signal.aborted && !parsed.success) {
          write(localStorage, keys.resumeId, null);
          updateResumeId(null);
        }
      }).finally(() => {
        if (!controller.signal.aborted) setReady(true);
      });
    } else {
      setReady(true);
    }
    const localSaved = read(localStorage, keys.saved, []);
    if (Array.isArray(localSaved)) {
      updateSaved(localSaved.flatMap((entry) => {
        const match = matchSchema.safeParse(entry);
        return match.success ? [match.data] : [];
      }));
    }
    const localPreferences = read(localStorage, keys.preferences, {});
    updatePreferences(Object.fromEntries(Object.entries(EMPTY_PREFERENCES).map(([key, fallback]) => [
      key, typeof localPreferences[key] === "string" ? localPreferences[key] : fallback,
    ])));
    return () => controller.abort();
  }, []);

  useEffect(() => { if (ready) write(localStorage, keys.saved, saved); }, [ready, saved]);
  useEffect(() => { if (ready) write(localStorage, keys.preferences, preferences); }, [ready, preferences]);

  function setResume(value) {
    updateResume(value);
    setReport(null);
    updateResumeId(value?.analysis.resume_id ?? null);
    write(localStorage, keys.resumeId, value?.analysis.resume_id ?? null);
    if (!value) write(sessionStorage, keys.resume, null);
    else {
      const { file, ...metadata } = value;
      write(sessionStorage, keys.resume, metadata);
    }
  }

  function toggleSaved(match) {
    const exists = saved.some((item) => item.job.url === match.job.url);
    updateSaved((current) => exists ? current.filter((item) => item.job.url !== match.job.url)
      : [match, ...current.filter((item) => item.job.url !== match.job.url)]);
    toast(exists ? "Job removed from saved jobs" : "Job saved");
  }

  function endSession() {
    setResume(null);
    setDraft("");
    toast("Local session ended");
  }

  return <Workspace.Provider value={{
    ready, resume, resumeId, setResume, report, setReport, draft, setDraft, saved, toggleSaved,
    clearSaved: () => updateSaved([]), preferences, setPreferences: updatePreferences, endSession,
  }}>{children}</Workspace.Provider>;
}

export function useWorkspace() {
  return useContext(Workspace);
}
