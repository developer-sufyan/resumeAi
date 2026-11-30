"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowDownRight, ArrowRight, ArrowUpRight, Bookmark, BriefcaseBusiness, Building2, Check,
  FileText, Search, Sparkles, Target, Upload, Zap } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { useWorkspace } from "@/components/shared/workspace-provider";
import { SectionTitle } from "@/components/shared/pieces";
import { PLATFORMS, STRONG_MATCH, SUGGESTIONS } from "@/lib/constants";
import { formatDate } from "@/lib/utils";

const platformColors = [
  ["R", "#e9f8f2", "#087452"], ["M", "#fff2e7", "#a84c07"], ["i", "#edf0ff", "#3751aa"],
  ["in", "#e9f5fd", "#116393"], ["N", "#e9f6ed", "#237142"],
];

function HeroVisual() {
  return <div aria-hidden className="pointer-events-none absolute inset-0 -z-10 hidden sm:block">
    <div className="hero-grid" />
    <div className="absolute top-1/2 right-0 h-[235px] w-[340px] -translate-y-1/2 scale-75 opacity-85 origin-right md:right-4 md:scale-90 xl:right-12 xl:scale-100">
      <div className="hero-orbit outer" /><div className="hero-orbit" />
      <div className="hero-document">
        <div className="grid size-8 place-items-center rounded-[8px] bg-[#eef1ff] text-[#4f67d3]"><FileText size={17} /></div>
        <div className="mt-3.5 space-y-2.5"><div className="h-2 w-22 rounded-full bg-[#cbd6fb]" />
          <div className="h-1.5 w-27 rounded-full bg-[#e5eafb]" /><div className="h-1.5 w-20 rounded-full bg-[#e5eafb]" /></div>
        <div className="mt-4 flex gap-1.5"><span className="h-2.5 w-8 rounded-full bg-[#dce5ff]" /><span className="h-2.5 w-10 rounded-full bg-[#e8e1fc]" /></div>
      </div>
      <div className="hero-match">
        <div className="grid size-8 shrink-0 place-items-center rounded-full bg-[#e9f8ef] text-[#25835c]"><Check size={16} strokeWidth={2.5} /></div>
        <div className="flex-1 space-y-2"><div className="h-1.5 w-[76%] rounded-full bg-[#a6dabf]" /><div className="h-1.5 rounded-full bg-[#e6edf7]" /></div>
      </div>
      <Sparkles size={27} strokeWidth={1.5} className="absolute top-8 right-13 text-[#687ee5]" />
      <span className="absolute top-16 left-6 size-2 rounded-full bg-[#8396ec]" />
      <span className="absolute bottom-7 right-11 size-1.5 rounded-full bg-[#9b87e5]" />
    </div>
  </div>;
}

function Metric({ label, value, info, icon: Icon, tone }) {
  return <article className="surface min-w-0 px-4 py-[17px] sm:px-5">
    <div className="flex items-start justify-between gap-2">
      <div className="min-w-0"><p className="text-xs font-medium text-[#53637c]">{label}</p>
        <p className="mt-2 text-[18px] leading-6 sm:text-[23px] font-bold tracking-[-.04em] text-[#192b48]">{value}</p></div>
      <span className={`grid size-8 shrink-0 place-items-center rounded-[9px] sm:size-9 ${tone}`}><Icon size={17} strokeWidth={1.9} /></span>
    </div>
    <p className="mt-3 text-[11px] text-[#65738b]">{info}</p>
  </article>;
}

export function Overview() {
  const router = useRouter();
  const { resume, report, saved, draft, setDraft } = useWorkspace();
  const profile = resume?.analysis.profile;
  const skills = profile ? new Set([...profile.skills, ...profile.programming_languages, ...profile.frameworks, ...profile.tools_and_technologies]
    .map((skill) => skill.toLowerCase())).size : 0;
  const stats = [
    ["Jobs discovered", report?.matches.length ?? "—", report ? "Latest search" : "No searches yet", BriefcaseBusiness, "bg-[#eaf1ff] text-[#345cd4]"],
    ["Strong matches", report ? report.matches.filter((item) => item.score >= STRONG_MATCH).length : "—", "Match score of 80% or higher", Target, "bg-[#e8f8f0] text-[#208560]"],
    ["Saved jobs", saved.length, "Saved on this device", Bookmark, "bg-[#f2ebff] text-[#7852c5]"],
    ["Resume status", resume ? "Analyzed" : "Not uploaded", resume ? `${skills} extracted skills` : "PDF required", FileText, "bg-[#fff1e5] text-[#a65511]"],
  ];

  function search(event) {
    event.preventDefault();
    router.push("/jobs");
  }

  return <div className="space-y-5 sm:space-y-6">
    <section className="hero flex min-h-[238px] items-center px-5 py-7 sm:px-8 sm:py-8 xl:px-9">
      <HeroVisual />
      <div className="max-w-[480px] sm:max-w-[55%] lg:max-w-[53%]">
        <div className="mb-3 flex items-center gap-1.5 text-[11px] font-semibold tracking-[.09em] text-[#3656bd] uppercase"><Sparkles size={14} /> AI career workspace</div>
        <h1 className="text-[30px] leading-[1.12] font-bold tracking-[-.055em] text-[#172849] md:text-[38px]">Find your next<br className="hidden xl:block" /> opportunity with AI.</h1>
        <p className="mt-2.5 max-w-[380px] text-[13px] leading-[1.65] text-[#4b5c7d] sm:text-sm">Discover roles in Pakistan based on your resume, skills, and career preferences.</p>
        <Button asChild size="sm" className="mt-[17px] gap-1.5 bg-[#3058db] px-3.5 text-xs font-semibold">
          <Link href="/resume">{resume ? "View my resume" : "Upload my resume"}<ArrowRight size={15} /></Link>
        </Button>
      </div>
    </section>
    <section aria-label="Workspace statistics" className="grid gap-3 min-[380px]:grid-cols-2 lg:grid-cols-4 lg:gap-3.5">
      {stats.map(([label, value, info, icon, tone]) => <Metric key={label} {...{ label, value, info, icon, tone }} />)}
    </section>
    <div className="grid items-stretch gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(255px,.56fr)]">
      <section className="surface min-w-0 p-5 sm:p-[22px]">
        <SectionTitle icon={Sparkles} title="Quick job search" description="Describe the role you want and refine your search on the next screen." />
        <form onSubmit={search} className="mt-4 overflow-hidden rounded-xl border border-[#dce4f3] bg-[#fafbfe] focus-within:border-ring">
          <label htmlFor="quick-query" className="sr-only">Describe the job you're looking for</label>
          <Textarea id="quick-query" value={draft} onChange={(event) => setDraft(event.target.value)}
            maxLength={600} placeholder="Describe the job you're looking for..."
            className="min-h-[62px] resize-none rounded-none border-0 bg-transparent px-3.5 pt-3 text-sm shadow-none focus-visible:ring-0 focus-visible:outline-none" />
          <div className="flex items-center justify-end px-2.5 pb-2.5">
            <Button type="submit" size="sm" className="gap-1.5 px-3.5 text-xs"><Search size={15} />Search jobs</Button>
          </div>
        </form>
        <p className="mt-4 mb-2 flex items-center gap-1.5 text-[11px] font-semibold text-[#566684]"><Zap size={13} className="text-[#5f73c5]" /> Suggested queries</p>
        <div className="flex flex-wrap gap-2">
          {SUGGESTIONS.map((query) => <button key={query} type="button" onClick={() => setDraft(query)}
            className="inline-flex items-center gap-1.5 rounded-full border border-[#e0e6f1] bg-white px-2.5 py-1.5 text-left text-[11px] leading-4 text-[#425371] hover:border-[#9fb1ef] hover:bg-[#f4f7ff] hover:text-primary">
            {query}<ArrowDownRight size={12} className="shrink-0 text-[#697da7]" />
          </button>)}
        </div>
      </section>
      <section className="surface flex min-w-0 flex-col p-5 sm:p-[22px]">
        <SectionTitle icon={FileText} title="Resume status" description="Your resume gives each match context." />
        <div className="mt-4 flex min-w-0 flex-1 flex-col justify-center rounded-xl border border-dashed border-[#d9e3f4] bg-[#f9fbff] px-4 py-4">
          <div className="flex min-w-0 flex-wrap items-center gap-2">
            <Badge variant={resume ? "secondary" : "outline"} className="gap-1.5 border-[#e1e8f3] bg-white font-medium text-[#4e607e]">
              <span className={`size-1.5 rounded-full ${resume ? "bg-emerald-600" : "bg-[#8d9bb2]"}`} />{resume ? "Analyzed" : "Awaiting upload"}
            </Badge>
          </div>
          <p className="mt-2 truncate text-sm font-semibold text-[#243655]" title={resume?.name}>{resume?.name ?? "No resume uploaded"}</p>
          <p className="mt-1 text-xs leading-5 text-muted-foreground">{resume ? `Analyzed ${formatDate(resume.analyzedAt) ?? "this session"} · ${skills} skills` : "Upload a PDF to extract your skills and experience."}</p>
        </div>
        <Button variant="outline" asChild size="sm" className="mt-3.5 h-9 w-full font-semibold text-[#3454a9]">
          <Link href="/resume"><Upload size={15} />{resume ? "Analyze or replace resume" : "Upload resume"}</Link>
        </Button>
      </section>
    </div>
    <section className="surface px-5 py-4 sm:px-[22px]">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-[13px] font-semibold text-[#283956]"><Building2 size={16} className="text-[#576fba]" /> Job platforms</div>
        <Link href="/jobs" className="inline-flex items-center gap-1 text-xs font-semibold text-primary">Explore platforms <ArrowUpRight size={13} /></Link>
      </div>
      <div className="mt-3 flex flex-wrap gap-x-5 gap-y-2">
        {PLATFORMS.map((platform, index) => <span key={platform} className="inline-flex items-center gap-1.5 text-xs font-medium text-[#4c5e79]">
          <span aria-hidden className="grid size-6 place-items-center rounded-md text-[11px] font-bold" style={{ background: platformColors[index][1], color: platformColors[index][2] }}>{platformColors[index][0]}</span>
          {platform}
        </span>)}
      </div>
    </section>
  </div>;
}
