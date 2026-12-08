"use client";

import { ArrowUpRight, Bookmark, BriefcaseBusiness, Building2, CalendarDays, MapPin } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Progress } from "@/components/ui/progress";
import { Separator } from "@/components/ui/separator";
import { SkillList } from "@/components/profile/profile-sections";
import { useWorkspace } from "@/components/shared/workspace-provider";
import { salaryBounds } from "@/lib/search";
import { cn, formatDate, scoreLabel } from "@/lib/utils";

const sourceLabels = { live: "Live listing", cached: "Cached listing", manual: "Submitted listing", fixture: "Demo listing" };

function Salary({ job }) {
  const salary = salaryBounds(job);
  if (!salary) return <span>Salary unavailable</span>;
  const amount = new Intl.NumberFormat("en-PK");
  return <span>PKR {amount.format(salary[0])}{salary[1] !== salary[0] && `–${amount.format(salary[1])}`}</span>;
}

function Score({ value, classification }) {
  const title = classification || scoreLabel(value);
  return <div className="w-full min-w-24 max-w-40 space-y-1.5 sm:w-[131px]">
    <div className="flex items-center justify-between gap-2 text-xs"><span className="font-semibold text-[#364e7f]">{title}</span>
      <strong className="text-base text-primary">{value}%</strong></div>
    <Progress aria-label={`Match score ${value} percent`} value={value} className="h-[6px]" />
  </div>;
}

function Apply({ link }) {
  return <Button asChild size="sm"><a href={link} target="_blank" rel="noopener noreferrer">Apply now <ArrowUpRight size={15} /></a></Button>;
}

function JobDetails({ match }) {
  const job = match.job;
  return <Dialog>
    <DialogTrigger asChild><Button size="sm" variant="outline">View details</Button></DialogTrigger>
    <DialogContent className="max-h-[88dvh] overflow-y-auto sm:max-w-[620px]">
      <DialogHeader><DialogTitle>{job.title}</DialogTitle>
        <DialogDescription>{[job.company, job.location, job.platform].filter(Boolean).join(" · ")}</DialogDescription></DialogHeader>
      <Score value={match.score} classification={match.classification} />
      <Separator />
      <section><h3 className="mb-1 text-sm font-semibold">Job description</h3>
        <p className="text-sm leading-6 break-words whitespace-pre-wrap text-muted-foreground">{job.description || "Description unavailable from the source."}</p></section>
      <section><h3 className="mb-1 text-sm font-semibold">Company and role</h3>
        <p className="text-sm leading-6 text-muted-foreground">{job.company || "Company unavailable"} · {job.employment_type || "Employment type unavailable"} · <Salary job={job} /></p></section>
      <section><h3 className="mb-2 text-sm font-semibold">Requirements</h3><SkillList values={job.required_skills} empty="Required skills unavailable" />
        {job.preferred_skills.length > 0 && <div className="mt-2"><p className="mb-1.5 text-xs text-muted-foreground">Preferred skills</p><SkillList values={job.preferred_skills} /></div>}
        <p className="mt-2 text-sm text-muted-foreground">{job.min_years == null ? "Required experience unavailable" : `Minimum experience: ${job.min_years} years`}
          {job.education_requirement && ` · ${job.education_requirement}`}</p></section>
      <section><h3 className="mb-1 text-sm font-semibold">Resume match</h3>
        <p className="text-sm leading-6 text-muted-foreground">{match.recommendation}</p>
        {match.relevant_experience.length > 0 && <ul className="mb-2 list-disc space-y-1 pl-4 text-sm text-muted-foreground">
          {match.relevant_experience.map((item, index) => <li key={index}>{item}</li>)}</ul>}
        <div className="mt-2 grid gap-3 sm:grid-cols-2">
          <div><p className="mb-1.5 text-xs font-semibold">Matching skills</p><SkillList values={match.matching_skills} tone="positive" empty="No matching skills reported" /></div>
          <div><p className="mb-1.5 text-xs font-semibold">Missing skills</p><SkillList values={match.missing_skills} tone="missing" empty="No missing skills reported" /></div>
        </div>
        {match.concerns.length > 0 && <ul className="mt-3 list-disc space-y-1 pl-4 text-sm text-muted-foreground">
          {match.concerns.map((item, index) => <li key={index}>{item}</li>)}
        </ul>}
      </section>
      <section><h3 className="mb-1 text-sm font-semibold">Application URL</h3>
        <a href={job.url} target="_blank" rel="noopener noreferrer" className="text-sm break-all text-primary underline">{job.url}</a></section>
      <DialogFooter><Apply link={job.application_url || job.job_url || job.url} /></DialogFooter>
    </DialogContent>
  </Dialog>;
}

export function JobCard({ match }) {
  const { saved, toggleSaved } = useWorkspace();
  const job = match.job;
  const isSaved = saved.some((item) => item.job.url === job.url);
  const posted = formatDate(job.posted_at);
  return <Card className="surface gap-0 py-0">
    <CardContent className="min-w-0 px-4 py-5 sm:px-5">
      <div className="flex min-w-0 flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-3">
          <span className="grid size-10 shrink-0 place-items-center rounded-[10px] bg-[#edf2ff] text-primary"><Building2 size={19} /></span>
          <div className="min-w-0">
            <h3 className="text-base font-semibold break-words text-[#1d2e4c]">{job.title}</h3>
            <p className="text-sm break-words text-muted-foreground">{job.company || "Company unavailable"}</p>
          </div>
        </div>
        <Score value={match.score} classification={match.classification} />
      </div>
      <div className="mt-4 flex flex-wrap gap-x-4 gap-y-2 text-xs text-[#526380]">
        <span className="inline-flex items-center gap-1"><MapPin size={13} />{job.location || "Location unavailable"}</span>
        <span className="inline-flex items-center gap-1"><BriefcaseBusiness size={13} />{job.employment_type || "Employment type unavailable"}</span>
        <Salary job={job} />
        {posted && <span className="inline-flex items-center gap-1"><CalendarDays size={13} />{posted}</span>}
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5">
        <Badge variant="secondary">{job.platform}</Badge><Badge variant="outline">{sourceLabels[job.source]}</Badge>
      </div>
      <p className="mt-3 text-sm leading-6 break-words text-[#465776]">{match.recommendation}</p>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <div><p className="mb-1.5 text-xs font-semibold text-[#4c5e79]">Matching skills</p><SkillList tone="positive" values={match.matching_skills} empty="None reported" /></div>
        <div><p className="mb-1.5 text-xs font-semibold text-[#4c5e79]">Missing skills</p><SkillList tone="missing" values={match.missing_skills} empty="None reported" /></div>
      </div>
      <Separator className="my-4" />
      <div className="flex flex-wrap gap-2">
        <JobDetails match={match} /><Apply link={job.application_url || job.job_url || job.url} />
        <Button type="button" variant="ghost" size="sm" onClick={() => toggleSaved(match)} aria-pressed={isSaved}
          className={cn("sm:ml-auto", isSaved && "text-primary")}><Bookmark size={15} className={isSaved ? "fill-current" : ""} />{isSaved ? "Saved" : "Save job"}</Button>
      </div>
    </CardContent>
  </Card>;
}
