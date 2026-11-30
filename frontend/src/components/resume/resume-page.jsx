"use client";

import Link from "next/link";
import { Check, FileText, LoaderCircle, Trash2, UploadCloud } from "lucide-react";
import { useRef, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Progress } from "@/components/ui/progress";
import { ErrorNotice, PageHeader, SectionTitle } from "@/components/shared/pieces";
import { useWorkspace } from "@/components/shared/workspace-provider";
import { ProfileSections } from "@/components/profile/profile-sections";
import { useResume } from "@/hooks/use-resume";
import { cn, formatDate } from "@/lib/utils";

export function ResumePage() {
  const { resume, setResume } = useWorkspace();
  const { task, upload, reset, pending } = useResume();
  const input = useRef(null);
  const [dragging, setDragging] = useState(false);
  const [removing, setRemoving] = useState(false);

  function drop(event) {
    event.preventDefault();
    setDragging(false);
    if (!pending) upload(event.dataTransfer.files[0]);
  }

  return <>
    <PageHeader title="My resume" description="Upload a PDF and review the profile extracted from your resume." />
    <div className="mb-6 grid items-start gap-4 lg:grid-cols-[1.3fr_1fr]">
      <section className="surface min-w-0 p-5 sm:p-6">
        <SectionTitle icon={UploadCloud} title={resume ? "Replace resume" : "Upload resume"} description="The resume agent uses the text in your PDF." />
        <div onDragOver={(event) => { event.preventDefault(); if (!pending) setDragging(true); }}
          onDragLeave={(event) => { if (!event.currentTarget.contains(event.relatedTarget)) setDragging(false); }}
          onDrop={drop}
          className={cn("mt-4 flex flex-col items-center rounded-xl border border-dashed border-[#cfdbef] bg-[#f8faff] p-6 text-center sm:p-9",
            dragging && "border-primary bg-[#ebf1ff]")}>
          <div className="grid size-11 place-items-center rounded-xl bg-[#e9efff] text-primary"><FileText size={22} /></div>
          <p className="mt-3 text-sm font-semibold">Drag and drop your PDF here</p>
          <p className="mt-1 text-xs text-muted-foreground">PDF only · Up to 10 MB</p>
          <input ref={input} type="file" accept=".pdf,application/pdf" className="hidden" aria-label="Resume PDF"
            onChange={(event) => { upload(event.target.files?.[0]); event.target.value = ""; }} />
          <Button type="button" disabled={pending} className="mt-4" onClick={() => input.current?.click()}>{resume ? "Choose replacement PDF" : "Browse files"}</Button>
        </div>
        {pending && <div className="mt-4 space-y-2" role="status" aria-live="polite">
          <div className="flex items-center gap-2 text-sm font-medium"><LoaderCircle className="size-4 animate-spin text-primary" />
            {task.status === "analyzing" ? "Analyzing your resume…" : task.status === "validating" ? "Checking PDF…" : `Uploading PDF… ${task.progress}%`}</div>
          {task.status === "uploading" && <Progress value={task.progress} aria-label="Resume upload progress" />}
        </div>}
        {task.error && <div className="mt-4"><ErrorNotice>{task.error}</ErrorNotice></div>}
        {task.status === "success" && <p className="mt-4 flex items-center gap-2 text-sm font-medium text-emerald-700" role="status"><Check size={16} /> Resume analyzed successfully.</p>}
      </section>
      <section className="surface min-w-0 p-5 sm:p-6">
        <SectionTitle icon={FileText} title="Current resume" />
        {resume ? <div className="mt-5">
          <Badge variant="secondary" className="bg-emerald-50 text-emerald-800"><Check size={13} />Analyzed</Badge>
          <p className="mt-3 text-sm font-semibold break-all">{resume.name}</p>
          <p className="mt-1 text-xs text-muted-foreground">Analyzed {formatDate(resume.analyzedAt) || "this session"}</p>
          <div className="mt-5 flex flex-wrap gap-2">
            <Button asChild size="sm" variant="outline"><Link href="/jobs">Find jobs</Link></Button>
            <Button size="sm" variant="ghost" disabled={pending} className="text-destructive" onClick={() => setRemoving(true)}><Trash2 size={14} /> Remove resume</Button>
          </div>
        </div> : <p className="mt-4 text-sm text-muted-foreground">No resume uploaded.</p>}
      </section>
    </div>
    {resume && <ProfileSections key={resume.analysis.resume_id} profile={resume.analysis.profile} />}
    <Dialog open={removing} onOpenChange={setRemoving}>
      <DialogContent><DialogHeader><DialogTitle>Remove this resume?</DialogTitle>
        <DialogDescription>Clear the active resume and its profile from this tab.</DialogDescription></DialogHeader>
        <DialogFooter><Button variant="outline" onClick={() => setRemoving(false)}>Cancel</Button>
          <Button variant="destructive" onClick={() => { reset(); setResume(null); setRemoving(false); }}>Remove resume</Button></DialogFooter>
      </DialogContent>
    </Dialog>
  </>;
}
