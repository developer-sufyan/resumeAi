"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowDown, ArrowUpRight, Bookmark, BriefcaseBusiness, FileText, Globe2, LoaderCircle,
  MapPin, Sparkles, UploadCloud } from "lucide-react";
import { useWorkspace } from "@/components/shared/workspace-provider";
import { useResume } from "@/hooks/use-resume";
import { salaryBounds } from "@/lib/search";
import { searchJobs } from "@/services/job-service";

const number = new Intl.NumberFormat("en-PK");
const PAGE_SIZE = 8;

function JobListing({ match, bookmarked, onSave }) {
  const { job } = match;
  const salary = salaryBounds(job);
  const pay = salary ? "PKR " + number.format(salary[0]) +
    (salary[1] === salary[0] ? "" : "–" + number.format(salary[1])) : "Salary not listed";
  return <article className="rph-listing">
    <div className="rph-company-mark" aria-hidden="true">{(job.company || job.title).slice(0, 1).toUpperCase()}</div>
    <div className="rph-job-copy">
      <h3>{job.title}</h3>
      <p>{job.company || "Company not listed"}{job.location && <><span aria-hidden="true"> · </span>{job.location}</>}</p>
      <div className="rph-tags">
        <span className="rph-source"><Globe2 size={13} /> {job.platform}</span>
        <span>{job.employment_type || "Type not listed"}</span>
        {job.experience_level && <span>{job.experience_level}</span>}
        <span>{pay}</span>
      </div>
    </div>
    <div className="rph-job-actions">
      <button className="rph-save" type="button" onClick={onSave} aria-pressed={bookmarked} aria-label={bookmarked ? "Remove saved job" : "Save job"}>
        <Bookmark size={18} fill={bookmarked ? "currentColor" : "none"} />
      </button>
      <a className="rph-apply" href={job.application_url || job.job_url || job.url} target="_blank" rel="noopener noreferrer">Apply now <ArrowUpRight size={16} /></a>
    </div>
  </article>;
}

export function JobHome() {
  const { ready: workspaceReady, resume, report, setReport, saved, toggleSaved } = useWorkspace();
  const { task, upload, pending: uploading } = useResume();
  const [tab, setTab] = useState("jobs");
  const [page, setPage] = useState(1);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const input = useRef(null);
  const request = useRef(null);
  const busy = !workspaceReady || uploading || searching;

  useEffect(() => () => request.current?.abort(), []);

  async function find(analysis) {
    if (request.current) return;
    const controller = new AbortController();
    request.current = controller;
    setTab("jobs");
    setSearching(true);
    setError("");
    try {
      const result = await searchJobs({ analysis, queries: [] }, controller.signal);
      if (!controller.signal.aborted) {
        setPage(1);
        setReport(result);
      }
    } catch (failure) {
      if (!controller.signal.aborted) setError(failure.message);
    } finally {
      request.current = null;
      if (!controller.signal.aborted) setSearching(false);
    }
  }

  async function choose(file) {
    if (!file || busy) return;
    setError("");
    setTab("jobs");
    if (await upload(file, { search: true })) setPage(1);
  }

  function showJobs() {
    if (tab !== "jobs") setPage(1);
    setTab("jobs");
  }

  function findFromResume() {
    if (!resume) {
      input.current?.click();
      return;
    }
    find(resume.analysis);
  }

  function openSaved() {
    if (tab !== "saved") setPage(1);
    setTab("saved");
    document.getElementById("job-list")?.scrollIntoView();
  }

  const matches = tab === "saved" ? saved : report?.matches || [];
  const pageCount = Math.max(1, Math.ceil(matches.length / PAGE_SIZE));
  const currentPage = Math.min(page, pageCount);
  const first = (currentPage - 1) * PAGE_SIZE;
  const visibleMatches = matches.slice(first, first + PAGE_SIZE);
  const ready = tab === "saved" || Boolean(report);
  const linkOnly = Boolean(report?.platforms.length) &&
    report.platforms.every((platform) => platform.status === "manual" || platform.status === "error");

  function goToPage(next) {
    setPage(next);
    document.getElementById("job-list")?.scrollIntoView();
  }
  const locating = !workspaceReady ? "Loading your saved resume…" : uploading ? (task.status === "uploading" ? "Uploading PDF… " + task.progress + "%" : "Reading your resume and searching job boards…") :
    searching ? "Searching employer career boards…" : "";

  return <div className="rph">
    <header className="rph-nav ">
      <a className="rph-brand" href="/" aria-label="RolePilot home">RolePilot</a>
      <nav aria-label="Site navigation">
        <a href="#job-list" onClick={showJobs}>Find jobs</a>
        <button type="button" onClick={openSaved}><Bookmark size={15} /> Saved<span className="rph-saved-count">{saved.length}</span></button>
      </nav>
    </header>
    <main>
      <section className="rph-hero">
        <div className="rph-orbits" aria-hidden="true"><i /><i /><i /></div>
        <div className="rph-hero-inner">
          <p className="rph-eyebrow"><MapPin size={14} /> Jobs in Pakistan</p>
          <h1>Find work that<br className="rph-mobile-break" /> fits <em>you.</em></h1>
          <p className="rph-intro">Drop your resume to find internships and early-career roles that match your experience.</p>
          <div id="resume-upload" className={"rph-drop" + (dragging ? " rph-dragging" : "")}
            onDragOver={(event) => { event.preventDefault(); if (!busy) setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={(event) => { event.preventDefault(); setDragging(false); choose(event.dataTransfer.files[0]); }}>
            <span className="rph-upload-icon">{resume ? <FileText size={23} /> : <UploadCloud size={23} />}</span>
            <div className="rph-drop-copy">
              <strong>{resume ? resume.name : "Drop your resume here"}</strong>
              <span>{locating || (resume ? "Resume ready for matching" : "PDF file · up to 5 MiB by default")}</span>
            </div>
            <input ref={input} type="file" accept=".pdf,application/pdf" hidden aria-label="Resume PDF"
              onChange={(event) => { choose(event.target.files[0]); event.target.value = ""; }} />
            <button className="rph-upload" type="button" disabled={busy} onClick={() => input.current?.click()}>
              {uploading ? <LoaderCircle size={17} className="animate-spin" /> : null}
              {resume ? "Replace PDF" : "Choose PDF"}
            </button>
          </div>
          <button className="rph-resume-search" type="button" onClick={findFromResume} disabled={busy}>
            <FileText size={16} /> Find jobs from my resume
          </button>
          {(error || task.error) && <p role="alert" className="rph-error">{error || task.error}</p>}
        </div>
      </section>
      <section id="job-list" className="rph-results">
        <div className="rph-results-heading">
          <div><p className="rph-result-label"><BriefcaseBusiness size={15} /> CAREER OPPORTUNITIES</p>
            <h2>{tab === "saved" ? "Saved jobs" : resume ? "Jobs for you" : "Explore jobs"}</h2></div>
          <div className="rph-result-tabs" aria-label="Results view">
            <button type="button" aria-pressed={tab === "jobs"} onClick={showJobs}>Results</button>
            <button type="button" aria-pressed={tab === "saved"} onClick={openSaved}>Saved</button>
          </div>
        </div>
        {tab === "jobs" && !busy && report?.queries.length > 0 && <details className="rph-sources">
          <summary>Search criteria</summary>
          <ul>{report.queries.map(({ keywords, location }) =>
            <li key={keywords + "|" + location}>{keywords} · {location}</li>)}</ul>
        </details>}
        {busy && tab === "jobs" ? <div className="rph-empty" role="status"><LoaderCircle size={22} className="animate-spin" />{locating}</div> :
          matches.length ? <>
            <p className="rph-result-count" aria-live="polite">
              {pageCount > 1 ? "Showing " + (first + 1) + "–" + (first + visibleMatches.length) + " of " : ""}
              {matches.length} {matches.length === 1 ? "job" : "jobs"}
            </p>
            <div className="rph-list">{visibleMatches.map((match) => <JobListing key={match.job.url} match={match}
              bookmarked={saved.some((item) => item.job.url === match.job.url)} onSave={() => toggleSaved(match)} />)}</div>
            {pageCount > 1 && <nav className="rph-pagination" aria-label="Job results pagination">
              <button type="button" disabled={currentPage === 1} onClick={() => goToPage(currentPage - 1)}>Previous</button>
              <span>Page {currentPage} of {pageCount}</span>
              <button type="button" disabled={currentPage === pageCount} onClick={() => goToPage(currentPage + 1)}>Next</button>
            </nav>}
          </> : <div className="rph-empty">
            <span><ArrowDown size={21} /></span>
            <h3>{tab === "saved" ? "No saved jobs yet" : ready ? (linkOnly ? "Individual listings unavailable" : "No matching jobs found") : "Your next role starts here"}</h3>
            <p>{tab === "saved" ? "Bookmark jobs to come back to them later." : ready ? (linkOnly ? "No enabled source returned individual listings. Review the source status below." : "Try a resume that includes your target role, skills, or preferred location.") : "Upload a PDF to see matching jobs here."}</p>
          </div>}
        {tab === "jobs" && !busy && report && <details className="rph-sources">
          <summary>Sources and manual searches</summary>
          {report.warnings.map((warning, index) => <p key={index}>{warning}</p>)}
          <div className="rph-source-grid">{report.platforms.map((source) => <section key={source.platform}>
            <h3>{source.platform} · {source.status}</h3>
            {source.message && <p>{source.message}</p>}
            {source.links.map((link, index) => <a key={link.url + "|" + index} href={link.url} target="_blank" rel="noopener noreferrer">
              {link.label || (link.query.keywords + " · " + link.query.location)} <ArrowUpRight size={13} />
            </a>)}
          </section>)}</div>
        </details>}
      </section>
    </main>
    <footer className="rph-footer"><span>RolePilot</span><a href="#resume-upload">Back to resume ↑</a></footer>
  </div>;
}
