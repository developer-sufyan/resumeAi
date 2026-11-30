"use client";

import { ArrowUpRight, Building2, CircleAlert, ListFilter, SearchX } from "lucide-react";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { EmptyState } from "@/components/shared/pieces";
import { Choice, PreferenceFields } from "@/components/search/preferences";
import { EMPTY_PREFERENCES } from "@/lib/constants";
import { matchesFilters, sortMatches } from "@/lib/search";
import { JobCard } from "./job-card";

const status = { manual: "Manual search", live: "Live", cached: "Cached", error: "Unavailable" };
const initial = { ...EMPTY_PREFERENCES, minScore: "", platform: "" };

function PlatformResults({ items, queries }) {
  if (!items.length) return null;
  return <section className="surface space-y-3 p-4 sm:p-5">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h3 className="flex items-center gap-2 text-sm font-semibold"><Building2 size={17} className="text-primary" /> Platform activity</h3>
      {queries.length > 0 && <p className="text-xs text-muted-foreground">{queries.length} {queries.length === 1 ? "query" : "queries"} prepared</p>}
    </div>
    {queries.length > 0 && <ul className="flex flex-wrap gap-1.5" aria-label="Search queries">
      {queries.map((query, index) => <li key={index}><Badge variant="secondary" className="max-w-full font-normal whitespace-normal">{query.keywords} · {query.location}</Badge></li>)}
    </ul>}
    <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
      {items.map((item) => {
        const links = [...new Map(item.links.map((link) => [link.url, link])).values()];
        return <article key={item.platform} className="min-w-0 rounded-lg border bg-[#fafbfe] p-3">
          <div className="flex flex-wrap items-center gap-2"><p className="text-sm font-semibold">{item.platform}</p>
            <Badge variant="outline" className="rounded-md text-[10px]">{status[item.status]}</Badge></div>
          {item.message && <p className="mt-1.5 text-xs leading-5 text-muted-foreground">{item.message}</p>}
          {links.map((link) => <a key={link.url} href={link.url} target="_blank" rel="noopener noreferrer"
            className="mt-2 flex items-center gap-1.5 text-xs font-semibold text-primary hover:underline">
            <span className="min-w-0 break-words">{links.length > 1 ? link.query.keywords : `Open ${item.platform}`}</span><ArrowUpRight className="size-3.5 shrink-0" />
          </a>)}
        </article>;
      })}
    </div>
  </section>;
}

export function Results({ report }) {
  const [filters, setFilters] = useState({ ...initial, ...report.filters });
  const [sort, setSort] = useState("match");
  const [expanded, setExpanded] = useState(false);
  const platforms = [...new Set(report.matches.map(({ job }) => job.platform))].sort();
  const visible = sortMatches(report.matches.filter((match) => matchesFilters(match, filters)), sort);
  const change = (key, value) => setFilters((current) => ({ ...current, [key]: value }));
  const hasFilters = Object.values(filters).some(Boolean);

  return <section className="space-y-4" aria-label="Job search results">
    {report.warnings.map((warning, index) => <Alert key={index}><CircleAlert size={16} /><AlertDescription>{warning}</AlertDescription></Alert>)}
    <div className="flex flex-wrap items-end justify-between gap-3">
      <div><h2 className="text-xl font-bold tracking-tight">Job recommendations</h2>
        <p aria-live="polite" className="mt-1 text-sm text-muted-foreground">{visible.length} of {report.matches.length} listings shown</p></div>
      {report.matches.length > 0 && <div className="flex items-end gap-2">
        <Choice id="job-sort" label="Sort by" value={sort} empty="Best match" onChange={(value) => setSort(value || "match")} choices={[["match", "Best match"], ["latest", "Latest jobs"], ["salary", "Highest salary"]]} />
        <Button type="button" variant="outline" aria-expanded={expanded} aria-controls="result-filters" onClick={() => setExpanded(!expanded)}><ListFilter size={16} /> Filters{hasFilters && " •"}</Button>
      </div>}
    </div>
    {expanded && <div id="result-filters" className="surface space-y-3 p-4">
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        <Choice id="min-score" label="Minimum match score" value={filters.minScore} choices={[["60", "60% and above"], ["80", "80% and above"], ["90", "90% and above"]]} onChange={(value) => change("minScore", value)} />
        <Choice id="platform-filter" label="Platform" value={filters.platform} choices={platforms} onChange={(value) => change("platform", value)} />
      </div>
      <PreferenceFields prefix="result" value={filters} onChange={change} />
      <p className="text-xs text-muted-foreground">Filtering by a field hides listings where that information is unavailable.</p>
      <Button type="button" variant="outline" size="sm" onClick={() => setFilters(initial)}>Clear filters</Button>
    </div>}
    {visible.map((match) => <JobCard key={match.job.url} match={match} />)}
    {!visible.length && <EmptyState icon={SearchX} title={report.matches.length ? "No jobs match these filters" : "No ranked listings returned"}
      description={report.matches.length ? "Clear filters to see the original results." :
        report.platforms.some((platform) => platform.status === "manual") ? "Use the manual links below to browse platforms directly." : "Try a different role or location and search again."}
      action={report.matches.length > 0 && <Button variant="outline" onClick={() => setFilters(initial)}>Clear filters</Button>} />}
    <PlatformResults items={report.platforms} queries={report.queries} />
  </section>;
}
