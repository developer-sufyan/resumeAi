"use client";

import Link from "next/link";
import { ArrowUpRight, UserRound } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { EmptyState, PageHeader } from "@/components/shared/pieces";
import { useWorkspace } from "@/components/shared/workspace-provider";
import { fetchResumeInformation } from "@/services/resume-service";
import { ProfileSections } from "./profile-sections";

export function CandidatePage() {
  const { resume, ready } = useWorkspace();
  const profile = fetchResumeInformation(resume?.analysis);
  return <>
    <PageHeader title="Candidate profile" description="Review the information extracted by the resume agent."
      action={<Button variant="outline" asChild><Link href="/resume">Manage resume <ArrowUpRight size={15} /></Link></Button>} />
    {!ready ? <Skeleton className="h-48 rounded-xl" /> : profile ? <ProfileSections profile={profile} /> :
      <EmptyState icon={UserRound} title="Your profile is empty" description="Analyze a resume to populate your profile with your experience and skills."
        action={<Button asChild><Link href="/resume">Upload a resume</Link></Button>} />}
  </>;
}
