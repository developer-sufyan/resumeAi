"use client";

import Link from "next/link";
import { Bookmark } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState, PageHeader } from "@/components/shared/pieces";
import { useWorkspace } from "@/components/shared/workspace-provider";
import { JobCard } from "./job-card";

export function SavedJobs() {
  const { ready, saved } = useWorkspace();
  return <>
    <PageHeader title="Saved jobs" description="Revisit job postings you bookmarked on this device." />
    {!ready ? <Skeleton className="h-44 rounded-xl" /> : saved.length
      ? <div className="space-y-4">{saved.map((match) => <JobCard key={match.job.url} match={match} />)}</div>
      : <EmptyState icon={Bookmark} title="No saved jobs yet" description="Save a job from your results to keep its application link and matching details here."
          action={<Button asChild><Link href="/jobs">Find jobs</Link></Button>} />}
  </>;
}
