"use client";

import { useEffect, useState } from "react";
import { RotateCw, Server, SlidersHorizontal, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { PreferenceFields } from "@/components/search/preferences";
import { fetchHealth } from "@/lib/api";
import { EMPTY_PREFERENCES } from "@/lib/constants";
import { preferenceSchema } from "@/lib/search";
import { useWorkspace } from "./workspace-provider";
import { ErrorNotice, PageHeader, SectionTitle } from "./pieces";

export function Settings() {
  const { preferences, setPreferences, saved, clearSaved } = useWorkspace();
  const [changes, setChanges] = useState({});
  const [error, setError] = useState("");
  const [check, setCheck] = useState(0);
  const [connection, setConnection] = useState({ status: "pending" });
  const [confirm, setConfirm] = useState(false);
  const current = { ...preferences, ...changes };

  useEffect(() => {
    const controller = new AbortController();
    fetchHealth(controller.signal).then((health) => {
      if (!controller.signal.aborted) setConnection({ status: "connected", health });
    }).catch((error) => {
      if (!controller.signal.aborted) setConnection({ status: "error", message: error.message });
    });
    return () => controller.abort();
  }, [check]);

  function save(event) {
    event.preventDefault();
    const result = preferenceSchema.safeParse(current);
    if (!result.success) { setError(result.error.issues[0].message); return; }
    setError("");
    setPreferences(Object.fromEntries(Object.entries(result.data).map(([key, value]) => [key, String(value)])));
    setChanges({});
    toast("Search preferences saved");
  }

  return <>
    <PageHeader title="Settings" description="Manage search defaults, connection status, and data stored on this device." />
    <div className="grid items-start gap-4 lg:grid-cols-[1.4fr_1fr]">
      <section className="surface p-5 sm:p-6">
        <SectionTitle icon={SlidersHorizontal} title="Default search preferences" description="These defaults will prefill job searches in this browser." />
        <form className="mt-4 space-y-4" onSubmit={save}>
          <PreferenceFields prefix="defaults" value={current} onChange={(key, value) => setChanges((state) => ({ ...state, [key]: value }))} />
          {error && <ErrorNotice>{error}</ErrorNotice>}
          <div className="flex flex-wrap gap-2"><Button type="submit">Save preferences</Button>
            <Button type="button" variant="outline" onClick={() => { setChanges(EMPTY_PREFERENCES); setError(""); }}>Reset values</Button></div>
        </form>
      </section>
      <div className="space-y-4">
        <section className="surface p-5">
          <SectionTitle icon={Server} title="Backend connection" />
          <div className="mt-3 flex flex-wrap gap-2" role="status">
            <Badge variant="outline">{connection.status === "connected" ? "Connected" : connection.status === "pending" ? "Checking…" : "Unavailable"}</Badge>
            {connection.health && <Badge variant="secondary">{connection.health.llm_configured ? "OpenRouter configured" : "OpenRouter setup needed"}</Badge>}
          </div>
          {connection.message && <p className="mt-2 text-sm leading-6 text-muted-foreground">{connection.message}</p>}
          <Button size="sm" variant="outline" className="mt-3" disabled={connection.status === "pending"}
            onClick={() => { setConnection({ status: "pending" }); setCheck(check + 1); }}><RotateCw size={14} /> Check connection</Button>
        </section>
        <section className="surface p-5">
          <SectionTitle icon={Trash2} title="Saved job data" description="Bookmarks are stored in this browser." />
          <Button size="sm" variant="outline" className="mt-4" disabled={!saved.length} onClick={() => setConfirm(true)}>Clear saved jobs</Button>
        </section>
      </div>
    </div>
    <Dialog open={confirm} onOpenChange={setConfirm}>
      <DialogContent><DialogHeader><DialogTitle>Clear saved jobs?</DialogTitle>
        <DialogDescription>Remove all bookmarked jobs from this browser.</DialogDescription></DialogHeader>
        <DialogFooter><Button variant="outline" onClick={() => setConfirm(false)}>Cancel</Button>
          <Button variant="destructive" onClick={() => { clearSaved(); setConfirm(false); toast("Saved jobs cleared"); }}>Clear saved jobs</Button></DialogFooter>
      </DialogContent>
    </Dialog>
  </>;
}
