import { z } from "zod";

const strings = z.array(z.string()).default([]);
const optionalText = z.string().nullable().optional();
const positive = z.number().finite().nonnegative().nullable().optional();
const httpUrl = z.url({ protocol: /^https?$/ });
const experience = z.object({
  title: optionalText, company: optionalText, start: optionalText, end: optionalText,
  highlights: strings,
});
const education = z.object({
  degree: optionalText, institution: optionalText, field: optionalText, graduation_date: optionalText,
});
const project = z.object({ name: optionalText, description: optionalText, technologies: strings });
const preferences = z.object({
  job_titles: strings, locations: strings, remote: z.boolean().nullable().optional(),
  employment_types: strings,
});
export const profileSchema = z.object({
  full_name: optionalText, email: optionalText, phone: optionalText, location: optionalText,
  professional_summary: optionalText, years_of_experience: positive,
  skills: strings, programming_languages: strings, frameworks: strings, tools_and_technologies: strings,
  experience: z.array(experience).default([]), education: z.array(education).default([]),
  projects: z.array(project).default([]), certifications: strings, preferences: preferences.optional(),
});
export const resumeSchema = z.object({ resume_id: z.uuid(), profile: profileSchema, filename: optionalText });
export const healthSchema = z.object({ status: z.string(), llm_configured: z.boolean() });
const query = z.object({ keywords: z.string(), location: z.string() });
const job = z.object({
  platform: z.string(), title: z.string(), url: httpUrl, company: optionalText, location: optionalText,
  description: z.string().default(""), required_skills: strings, preferred_skills: strings,
  min_years: positive, education_requirement: optionalText, remote: z.boolean().nullable().optional(),
  source: z.enum(["live", "cached", "manual", "fixture"]),
}).extend({
  job_url: httpUrl.nullable().optional(), application_url: httpUrl.nullable().optional(),
  salary_min: positive, salary_max: positive, salary_currency: optionalText,
  employment_type: optionalText, experience_level: optionalText, posted_at: optionalText,
  work_mode: optionalText,
});
export const matchSchema = z.object({
  job, score: z.number().min(0).max(100), classification: optionalText, matching_skills: strings, missing_skills: strings,
  relevant_experience: strings, concerns: strings, recommendation: z.string(),
  factors: z.record(z.string(), z.number()).default({}),
});
const platform = z.object({
  platform: z.string(), status: z.enum(["live", "cached", "manual", "error"]),
  links: z.array(z.object({ query, url: httpUrl, label: optionalText })), message: optionalText,
});
export const reportSchema = z.object({
  created_at: z.iso.datetime({ offset: true }), queries: z.array(query),
  platforms: z.array(platform), matches: z.array(matchSchema), warnings: strings,
});
export const agentSchema = reportSchema.extend({ profile: profileSchema, resume_id: z.uuid() });
