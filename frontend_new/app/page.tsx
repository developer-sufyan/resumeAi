"use client";

import { useEffect, useRef, useState } from "react";
import type { FormEvent, PointerEvent, ReactNode } from "react";
import dynamic from "next/dynamic";
import { MotionConfig, motion, useReducedMotion } from "motion/react";
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUpRight, Bell, Bookmark, ChevronDown, CircleUserRound, FileText, Heart, MapPin, MessageSquare, Search, SlidersHorizontal, Sparkles, Upload, X, Aperture, Orbit, Sprout } from "lucide-react";
import { formatDescription } from "./format-description";
import { Counter, Metrics, SalaryChart } from "./analytics";
import { external, preview, runApi, salary } from "./data";
import type { Match, Report } from "./data";

const Island = dynamic(() => import("./island"), {ssr: false, loading: () => <IslandPoster/>});
function IslandPoster() { return <div className="island-poster" aria-hidden="true"/>; }
const locations = ["Pakistan", "Karachi, Pakistan", "Lahore, Pakistan", "Islamabad, Pakistan", "Rawalpindi, Pakistan", "Remote, Pakistan"];
const filters = [
  ["date", "Posted", ["This week", "This month"]],
  ["work", "Work mode", ["Remote", "On-site"]],
  ["pay", "Salary range", ["PKR 75k+", "PKR 100k+", "PKR 150k+"]],
  ["type", "Employment", ["Full-time", "Part-time", "Internship", "Contract"]],
  ["level", "Experience", ["Internship", "Junior", "Middle", "Senior"]],
] as const;
type FilterKey = typeof filters[number][0];
type Tab = "notifications" | "messages" | "profile" | "details" | "filters";
const marks = [Aperture, Orbit, Sprout];

function Modal({title, children, close, footer}: {title: string; children: ReactNode; close: () => void; footer?: ReactNode}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { const node = ref.current; node?.showModal(); return () => node?.close(); }, []);
  return <dialog ref={ref} className="modal" aria-label={title} onCancel={close} onClick={event => {if (event.target === event.currentTarget) close();}}>
    <header><h2>{title}</h2><button className="icon" aria-label="Close dialog" onClick={close}><X size={18}/></button></header>
    <div className="modal-content">{children}</div>
    {footer && <footer>{footer}</footer>}
  </dialog>;
}
function JobDetails({match}: {match: Match}) {
  const {job} = match;
  const sections = formatDescription(job.description || "");
  return <div className="job-details">
    <p className="detail-meta">{[job.company, job.location, job.platform].filter(Boolean).join(" · ")}</p>
    <div className="tags">{[salary(job), job.employment_type, job.experience_level, job.remote === true ? "Remote" : null]
      .filter(Boolean).map((label, index) => <span key={index}>{label}</span>)}</div>
    <section className="job-description" aria-label="Job description">
      {sections.length ? sections.map(({heading, paragraphs, bullets}, index) => <div className="description-block" key={index}>
        {heading && <h3>{heading}</h3>}
        {bullets ? <ul>{paragraphs.map((line, n) => <li key={n}>{line}</li>)}</ul>
          : paragraphs.map((line, n) => <p key={n}>{line}</p>)}
      </div>) : <p>The source did not provide a description.</p>}
    </section>
    {(match.recommendation || Boolean(match.matching_skills?.length)) && <section className="match-details">
      <h3>Resume match</h3>
      {match.recommendation && <p>{match.recommendation}</p>}
      {Boolean(match.matching_skills?.length) && <div className="tags">{match.matching_skills?.map(skill => <span key={skill}>{skill}</span>)}</div>}
    </section>}
  </div>;
}

function JobCard({match, index, saved, save, dismiss, details}: {match: Match; index: number; saved: boolean; save: () => void; dismiss: () => void; details: () => void}) {
  const {job, score} = match;
  const Mark = marks[index % marks.length];
  const apply = external(job.application_url || job.job_url || job.url);
  const scoreLabel = score >= 80 ? "Strong match" : score >= 65 ? "Good match" : score >= 50 ? "Potential match" : "Low match";
  return <article className="job-card">
    <div className="job-main">
      <div className="job-heading"><span className="job-mark"><Mark size={23}/></span><div>
        <button className="job-title" onClick={details}>{job.title}</button>
        <small>{[job.company, job.posted_at && new Intl.DateTimeFormat("en-PK", {dateStyle: "medium"}).format(new Date(job.posted_at))].filter(Boolean).join(" · ")}</small>
      </div></div>
      <div className="tags">{[salary(job),job.employment_type,job.experience_level,job.location,job.remote === true ? "Remote" : null].filter(Boolean).map((label,i) => <span key={i}>{label}</span>)}</div>
      <div className="job-footer"><small>{job.platform}</small>{apply && <a href={apply} target="_blank" rel="noopener noreferrer">{job.application_url ? "Apply now" : "View job"} <ArrowUpRight size={13}/></a>}</div>
    </div>
    <div className="job-side"><div className="job-actions">
      <button className="icon" aria-label={saved ? "Unsave job" : "Save job"} aria-pressed={saved} onClick={save}><Heart size={14} fill={saved ? "currentColor" : "none"}/></button>
      <button className="icon" aria-label="Dismiss job" onClick={dismiss}><X size={14}/></button>
    </div><div className="match-ring" aria-label={scoreLabel + " " + score + " percent"}>
      <svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="43" className="ring-track"/>
        <motion.circle cx="50" cy="50" r="43" className="ring-value" initial={{pathLength:0}} animate={{pathLength:score/100}} transition={{duration:.85}}/></svg>
      <div><strong><Counter value={score}/>%</strong><small>{scoreLabel}</small></div>
    </div></div>
  </article>;
}

export default function Page() {
  const [level,setLevel] = useState(0);
  const [title,setTitle] = useState("");
  const [location,setLocation] = useState("Pakistan");
  const [report,setReport] = useState<Report | null>(null);
  const [resume,setResume] = useState<{id: string; name: string}>();
  const [busy,setBusy] = useState(false);
  const [status,setStatus] = useState("");
  const [error,setError] = useState("");
  const [modal,setModal] = useState<Tab>();
  const [selected,setSelected] = useState<Match>();
  const [saved,setSaved] = useState<Record<string, Match>>({});
  const [dismissed,setDismissed] = useState<string[]>([]);
  const [showSaved,setShowSaved] = useState(false);
  const [options,setOptions] = useState<Partial<Record<FilterKey,string>>>({});
  const [slide,setSlide] = useState(0);
  const fileRef = useRef<HTMLInputElement>(null);
  const rail = useRef<HTMLDivElement>(null);
  const request = useRef<AbortController | null>(null);
  const reduce = useReducedMotion();
  const drag = useRef<{x: number; left: number; time: number; active: boolean} | null>(null);

  useEffect(() => {
    try {
      const stored = localStorage.getItem("nova.saved");
      const storedResume = localStorage.getItem("nova.resume");
      if (stored) setSaved(JSON.parse(stored));
      if (storedResume) setResume(JSON.parse(storedResume));
    } catch {}
    return () => request.current?.abort();
  }, []);

  async function run(path: string, body: BodyInit, filename?: string) {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setBusy(true); setError(""); setStatus(filename ? "Reading your resume and searching live sources…" : "Searching live sources…");
    try {
      const result = await runApi(path, body, controller.signal);
      if (controller.signal.aborted) return;
      setReport(result); setOptions({}); setDismissed([]); setShowSaved(false);
      if (result.resume_id && filename) {
        const current = {id: result.resume_id, name: filename};
        setResume(current);
        try { localStorage.setItem("nova.resume", JSON.stringify(current)); } catch {}
      }
      setStatus(result.matches.length ? `${result.matches.length} live matches` : "No live matches for this search.");
      rail.current?.scrollTo({left:0});
      document.getElementById("jobs")?.scrollIntoView({behavior: reduce ? "instant" : "smooth", block:"start"});
    } catch (err) {
      if (!controller.signal.aborted) {
        setStatus("");
        setError(err instanceof Error ? err.message : "Could not complete the search.");
      }
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  function search(event: FormEvent) {
    event.preventDefault();
    const keywords = title.trim();
    if (!keywords && !resume) { setError("Enter a job title or upload a resume."); return; }
    const queries = keywords ? [{keywords, location}] : [];
    void run("jobs/search", JSON.stringify(resume ? {resume_id: resume.id, queries} : {profile: {}, queries}));
  }
  function useResume(file?: File) {
    if (!file) return;
    if (!/\.pdf$/i.test(file.name) || file.size > 5 * 1024 * 1024) {setError("Choose a PDF under 5 MB."); return;}
    const data = new FormData(); data.append("file",file);
    if (resume) data.append("resume_id",resume.id);
    void run("agent/run",data,file.name);
  }
  function toggleSaved(match: Match) {
    const key = match.job.url;
    const next = {...saved};
    if (next[key]) delete next[key]; else next[key] = match;
    setSaved(next);
    try {localStorage.setItem("nova.saved",JSON.stringify(next));} catch {}
  }
  const items = (showSaved ? Object.values(saved) : report?.matches || preview).filter(({job}) => {
    if (!showSaved && dismissed.includes(job.url)) return false;
    if (options.work && job.remote !== (options.work === "Remote")) return false;
    if (options.pay && (job.salary_currency !== "PKR" || (job.salary_max ?? job.salary_min ?? 0) < Number(options.pay.match(/\d+/)?.[0]) * 1000)) return false;
    if (options.type && !(job.employment_type || "").toLowerCase().replaceAll("-"," ").includes(options.type.toLowerCase().replaceAll("-"," "))) return false;
    const experience = (job.experience_level || "").toLowerCase();
    if (options.level && !(options.level === "Junior" ? /junior|entry|graduate/.test(experience) : experience.includes(options.level.toLowerCase()))) return false;
    if (options.date && (!job.posted_at || Date.parse(job.posted_at) < Date.now() - (options.date === "This week" ? 7 : 30) * 86400000)) return false;
    return true;
  });
  function step(direction: number) {
    const node = rail.current;
    const card = node?.querySelector<HTMLElement>(".job-card");
    if (node && card) node.scrollBy({left:direction*(card.offsetWidth+14), behavior: reduce ? "instant" : "smooth"});
  }
  function beginDrag(event: PointerEvent<HTMLDivElement>) {
    if (event.pointerType !== "mouse" || event.button !== 0 || (event.target as HTMLElement).closest("button,a")) return;
    drag.current = {x:event.clientX,left:event.currentTarget.scrollLeft,time:performance.now(),active:false};
    event.currentTarget.setPointerCapture(event.pointerId);
  }
  function moveDrag(event: PointerEvent<HTMLDivElement>) {
    const data = drag.current;
    if (!data) return;
    const distance = event.clientX-data.x;
    if (Math.abs(distance)>5) data.active=true;
    if (data.active) {event.currentTarget.style.scrollSnapType="none";event.currentTarget.scrollLeft=data.left-distance;}
  }
  function finishDrag(event: PointerEvent<HTMLDivElement>) {
    const data = drag.current;
    if (!data) return;
    const node = event.currentTarget;
    node.style.scrollSnapType="";
    drag.current=null;
    if (data.active && event.type !== "pointercancel") {
      const velocity=(event.clientX-data.x)/Math.max(45,performance.now()-data.time);
      node.scrollBy({left:Math.max(-260,Math.min(260,-velocity*100)),behavior:reduce ? "instant" : "smooth"});
    }
  }
  const selectedLink = selected && external(selected.job.application_url || selected.job.job_url || selected.job.url);
  const sources = report?.platforms?.filter(source => source.links.length || source.message) || [];
  return <MotionConfig reducedMotion="user"><main className="shell">
    <section className="hero">
      <header className="nav">
        <a href="#" className="brand" aria-label="ResumeAi home"><Aperture size={25}/> ResumeAi<span>.</span></a>
        <form className="search" onSubmit={search}>
          <label><Search size={16}/><input aria-label="Job title" value={title} onChange={event => setTitle(event.target.value)} placeholder="Role or skill" list="roles" maxLength={100}/><ChevronDown size={12}/>
            <datalist id="roles">{["Software Engineer","Python Developer","Web Designer","Purchasing Assistant","Data Analyst"].map(role => <option key={role} value={role}/>)}</datalist></label>
          <label><MapPin size={15}/><select aria-label="Search location" value={location} onChange={event => setLocation(event.target.value)}>{locations.map(place => <option key={place}>{place}</option>)}</select><ChevronDown size={12}/></label>
          <motion.button whileHover={{scale:1.04}} whileTap={{scale:.96}} disabled={busy}>{busy ? "Searching…" : "Search"}</motion.button>
        </form>
        <div className="nav-actions"><button className="icon alert-icon" aria-label="Notifications" onClick={() => setModal("notifications")}><Bell size={17}/>{report && <i/>}</button>
          <button className="icon" aria-label="Messages" onClick={() => setModal("messages")}><MessageSquare size={17}/></button>
          <button className="icon avatar" aria-label="Your workspace" onClick={() => setModal("profile")}><CircleUserRound size={21}/></button></div>
      </header>
      <div className="hero-grid">
        <div className="hero-copy entrance"><h1>YOUR <span className="ai"><Sparkles size={12}/> AI-powered</span><br/>JOB MATCH<span className="headline-dot">.</span></h1>
          <SalaryChart level={level} setLevel={setLevel}/>
        </div>
        <div className="hero-center"><Island/><span className="spin"><i/> HOVER TO SPIN FASTER</span></div>
        <Metrics level={level} setLevel={setLevel}/>
      </div>
      <div className="resume-bar">
        <input type="file" accept=".pdf,application/pdf" ref={fileRef} hidden onChange={event => {useResume(event.target.files?.[0]);event.target.value="";}}/>
        <div className="resume-actions"><motion.button whileHover={{y:-2}} whileTap={{scale:.97}} className="resume-button" disabled={busy} onClick={() => fileRef.current?.click()}><Upload size={15}/>{resume ? "Replace PDF" : "Upload resume"}</motion.button>
          {resume && <><span className="resume-name"><FileText size={13}/> {resume.name}</span><button className="resume-button outline" disabled={busy} onClick={() => void run("jobs/search",JSON.stringify({resume_id:resume.id,queries:[]}))}>Find my matches</button></>}</div>
        <span role={error ? "alert" : "status"} className={error ? "search-status error" : "search-status"}>{error || status || "Resume matching · All Pakistan"}</span>
        <a href="#jobs" className="down icon" aria-label="Jump to jobs"><ArrowDown size={16}/></a>
      </div>
    </section>
    <section id="jobs" className="discovery" aria-label="Jobs for you">
      <div className="discovery-top"><div><h2>{showSaved ? "Saved jobs" : "Jobs for you"}</h2><span>{showSaved ? `${items.length} saved` : report ? `${items.length} listings` : "Design preview"}</span></div>
      <button className="saved-toggle" aria-pressed={showSaved} onClick={() => {setShowSaved(!showSaved);setOptions({});setSlide(0);rail.current?.scrollTo({left:0});}}><Bookmark size={15}/> Saved <b>{Object.keys(saved).length}</b></button></div>
      <div className="toolbar">
        <div className="filters">{filters.map(([key,label,entries]) => <label key={key} className="filter">
          <select aria-label={label} value={options[key] || ""} onChange={event => {setOptions({...options,[key]:event.target.value});setSlide(0);rail.current?.scrollTo({left:0});}}>
            <option value="">{label}</option>{entries.map(entry => <option key={entry}>{entry}</option>)}
          </select><ChevronDown size={13}/></label>)}<button className="icon refine" aria-label="Filter settings" onClick={() => setModal("filters")}><SlidersHorizontal size={16}/></button></div>
        <div className="carousel-controls"><button className="icon" onClick={() => step(-1)} aria-label="Previous jobs"><ArrowLeft size={16}/></button>
          <span>{String(items.length ? Math.min(slide+1,items.length) : 0).padStart(2,"0")} <small>/ {String(items.length).padStart(2,"0")}</small></span>
          <button className="icon" onClick={() => step(1)} aria-label="Next jobs"><ArrowRight size={16}/></button></div>
      </div>
      {items.length ? <div className="job-rail" ref={rail} tabIndex={0} aria-label="Job carousel"
        onScroll={event => {const node=event.currentTarget;const card=node.querySelector<HTMLElement>(".job-card");if (card) setSlide(Math.round(node.scrollLeft/(card.offsetWidth+14)));}}
        onPointerDown={beginDrag} onPointerMove={moveDrag} onPointerUp={finishDrag} onPointerCancel={finishDrag}>
        {items.map((match,index) => <JobCard key={match.job.url} match={match} index={index} saved={Boolean(saved[match.job.url])} save={() => toggleSaved(match)}
          dismiss={() => {if (showSaved) toggleSaved(match); else setDismissed([...dismissed,match.job.url]);}} details={() => {setSelected(match);setModal("details");}}/>)}
      </div> : <div className="empty">{showSaved ? "You haven’t saved any matching jobs." : "No jobs match the current search and filters."}
        {Object.values(options).some(Boolean) && <button onClick={() => setOptions({})}>Clear filters</button>}
        {dismissed.length > 0 && <button onClick={() => setDismissed([])}>Restore dismissed</button>}</div>}
      {items.length > 0 && dismissed.length > 0 && !showSaved && <button className="restore" onClick={() => setDismissed([])}>Restore dismissed</button>}
      {sources.length > 0 && <details className="sources"><summary>Platform activity</summary><div>{sources.map(source => <article key={source.platform}><strong>{source.platform}</strong><p>{source.message}</p>{source.links.slice(0,4).map(link => {const url=external(link.url);return url && <a key={url} href={url} target="_blank" rel="noopener noreferrer">{link.query.keywords} <ArrowUpRight size={12}/></a>;})}</article>)}</div></details>}
    </section>
    {modal && <Modal title={{details:selected?.job.title || "Job details", filters:"Search filters",profile:"Your workspace",messages:"Messages",notifications:"Notifications"}[modal]} close={() => setModal(undefined)}
      footer={modal === "details" && selectedLink && <a className="modal-apply" href={selectedLink} target="_blank" rel="noopener noreferrer">
        {selected?.job.application_url ? "Apply now" : "View job"} <ArrowUpRight size={15}/>
      </a>}>
      {modal==="details" && selected && <JobDetails match={selected}/>}
      {modal==="filters" && <><p>{Object.values(options).filter(Boolean).length} active filters.</p><button className="resume-button" onClick={() => {setOptions({});setModal(undefined);}}>Reset filters</button></>}
      {modal==="profile" && <><p>{resume?.name || "Upload a resume to personalize your matches."}</p><button className="resume-button" onClick={() => {setModal(undefined);fileRef.current?.click();}}>{resume ? "Replace PDF" : "Upload resume"}</button></>}
      {modal==="messages" && <p>No messages.</p>}
      {modal==="notifications" && <>{report?.warnings?.length ? report.warnings.map((warning,i) => <p key={i}>{warning}</p>) : <p>{status || "No new notifications."}</p>}</>}
    </Modal>}
  </main></MotionConfig>;
}
