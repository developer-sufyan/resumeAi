"use client";

import Link from "next/link";
import { BriefcaseBusiness, FileText, LoaderCircle, Search, Sparkles } from "lucide-react";
import { Controller, useForm } from "react-hook-form";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState, ErrorNotice, PageHeader, SectionTitle } from "@/components/shared/pieces";
import { useWorkspace } from "@/components/shared/workspace-provider";
import { Results } from "@/components/jobs/results";
import { useJobSearch } from "@/hooks/use-job-search";
import { preferenceSchema, prepareSearch } from "@/lib/search";
import { EMPTY_PREFERENCES } from "@/lib/constants";
import { PreferenceFields } from "./preferences";

export function JobSearch() {
  const { ready, resume, report, draft, setDraft, preferences } = useWorkspace();
  const { pending, error, run } = useJobSearch();
  const { control, handleSubmit } = useForm({ defaultValues: { query: draft } });
  const [changes, setChanges] = useState({});
  const [notice, setNotice] = useState("");
  const prefs = { ...preferences, ...changes };

  async function submit({ query }) {
    if (!resume) { setNotice("Analyze a resume before starting a search."); return; }
    const validated = preferenceSchema.safeParse(prefs);
    if (!validated.success) { setNotice(validated.error.issues[0].message); return; }
    const { queries, filters } = prepareSearch(query, validated.data);
    const criteria = preferenceSchema.safeParse(filters);
    if (!criteria.success) { setNotice(criteria.error.issues[0].message); return; }
    if (!queries.length && query.trim()) { setNotice("Include a job title or skill in your query."); return; }
    if (!queries.length && !resume.file) {
      setNotice("Enter a job query, or reselect the PDF to run a search generated from your resume.");
      return;
    }
    const { location, ...listingFilters } = criteria.data;
    setNotice("");
    await run(queries.length ? "query" : "agent", queries, {
      ...listingFilters, location: queries.length ? "" : location,
    });
  }

  return <div className="space-y-6">
    <PageHeader title="Find jobs" description="Describe your next role and search with your analyzed resume."
      action={<Button variant="outline" disabled={!!pending} onClick={() => { setNotice(""); run("latest", [], EMPTY_PREFERENCES); }}>Load latest results</Button>} />
    <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,1fr)_285px]">
      <section className="surface min-w-0 p-5 sm:p-6">
        <SectionTitle icon={Sparkles} title="What are you looking for?" description="Use a role, city, or skill to narrow your search." />
        <form onSubmit={handleSubmit(submit)} className="mt-4 space-y-5">
          <div>
            <label htmlFor="job-query" className="mb-1.5 block text-xs font-semibold text-[#435473]">Job search query</label>
            <Controller name="query" control={control} render={({ field }) => <>
              <Textarea {...field} id="job-query" value={field.value} maxLength={600}
                placeholder="Tell AI what kind of job you're looking for..."
                className="min-h-[100px] resize-y bg-[#fafbfe]"
                onChange={(event) => { field.onChange(event); setDraft(event.target.value); }} />
              <div className="mt-1.5 flex justify-between gap-3 text-xs text-muted-foreground">
                <span>Example: Find junior Python developer jobs in Karachi.</span><span>{field.value.length}/600</span>
              </div>
            </>} />
          </div>
          <fieldset className="space-y-3 border-t pt-4">
            <legend className="pr-2 text-sm font-semibold">Search preferences</legend>
            <PreferenceFields prefix="search" value={prefs} onChange={(key, value) => setChanges((current) => ({ ...current, [key]: value }))} />
            <p className="text-xs leading-5 text-muted-foreground">Location guides explicit queries. Salary, experience, employment, and work mode filter returned listings when those fields are provided.</p>
          </fieldset>
          <div className="flex flex-wrap gap-2">
            <Button type="submit" disabled={!ready || !!pending} className="h-10 font-semibold">
              {pending === "query" || pending === "agent" ? <LoaderCircle className="size-4 animate-spin" /> : <Search size={17} />}Find matching jobs
            </Button>
            {resume?.file && <Button type="button" variant="outline" disabled={!!pending}
              onClick={() => {
                const filters = preferenceSchema.safeParse(prefs);
                if (!filters.success) { setNotice(filters.error.issues[0].message); return; }
                setNotice(""); run("agent", [], filters.data);
              }}>Generate from resume</Button>}
          </div>
          {(notice || error) && <ErrorNotice>{notice || error}</ErrorNotice>}
        </form>
      </section>
      <section className="surface min-w-0 p-5">
        <SectionTitle icon={FileText} title="Resume context" />
        {resume ? <div className="mt-4 rounded-xl bg-[#f5f8ff] p-3">
          <Badge variant="secondary" className="bg-emerald-50 text-emerald-800">Analyzed</Badge>
          <p className="mt-2 text-sm font-semibold break-all">{resume.name}</p>
          <Link href="/resume" className="mt-2 inline-flex text-xs font-semibold text-primary hover:underline">View resume</Link>
        </div> : <>
          <p className="mt-3 text-sm leading-6 text-muted-foreground">Upload a resume to compare your experience and skills with job postings.</p>
          <Button asChild variant="outline" size="sm" className="mt-3"><Link href="/resume">Upload resume</Link></Button>
        </>}
        <p className="mt-4 border-t pt-3 text-xs leading-5 text-muted-foreground">
          {resume?.file ? "To let the agent generate queries from the selected PDF, choose Generate from resume." :
            "Custom searches use the analyzed profile. A resume-generated run also needs the original PDF."}
        </p>
      </section>
    </div>
    {pending ? <div role="status" className="space-y-3">
      <p className="flex items-center gap-2 text-sm font-semibold"><LoaderCircle className="size-4 animate-spin text-primary" />
        {pending === "latest" ? "Loading the latest results…" : "Waiting for the job agent…"}
      </p><Skeleton className="h-40 rounded-xl" />
    </div> : report ? <Results key={report.created_at} report={report} /> :
      <EmptyState icon={BriefcaseBusiness} title="Your job results will appear here" description="Run a search to see available ranked postings and platform search links." />}
  </div>;
}
