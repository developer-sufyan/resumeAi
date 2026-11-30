
import { z } from "zod";

const cityPattern = /\b(?:Karachi|Lahore|Islamabad|Rawalpindi|Faisalabad|Peshawar|Quetta|Multan|Sialkot|Hyderabad|Gujranwala|Pakistan)\b/i;
const salaryPattern = /\b(minimum|at least|starting at|expected(?: salary)?(?: is)?|maximum|up to|under)\s+(?:salary(?:\s+of)?\s+)?(?:PKR\s*)?(\d[\d,]*(?:\.\d+)?)\s*(k\b|PKR\b|rs\.?\b)?/gi;
const optionalSalary = z.union([z.literal(""), z.coerce.number().int().min(1).max(100_000_000)]);
export const preferenceSchema = z.object({
  location: z.string().trim().max(80), salaryMin: optionalSalary, salaryMax: optionalSalary,
  experience: z.string(), employment: z.string(), mode: z.string(),
}).refine((values) => !values.salaryMin || !values.salaryMax || values.salaryMin <= values.salaryMax, {
  path: ["salaryMax"], message: "Maximum salary must be at least the minimum salary.",
});

export function prepareSearch(text, preferences) {
  let first = text.trim().split(/[\n.!?](?:\s|$)/, 1)[0];
  const city = first.match(cityPattern)?.[0];
  const prefs = { ...preferences };
  if (!prefs.mode && /\bremote\b/i.test(first)) prefs.mode = "Remote";
  if (!prefs.employment && /\binternship\b/i.test(first)) prefs.employment = "Internship";
  for (const [, qualifier, value, suffix] of text.matchAll(salaryPattern)) {
    const field = /maximum|up to|under/i.test(qualifier) ? "salaryMax" : "salaryMin";
    if (!prefs[field]) {
      prefs[field] = Number(value.replace(/,/g, "")) * (suffix?.toLowerCase() === "k" ? 1000 : 1);
    }
  }

  first = first
    .replace(/^(?:please\s+)?(?:find(?: me)?|show me|i (?:am|'m) looking for|i want|looking for)\s+/i, "")
    .replace(/\s+(?:with a |with |at a )?(?:minimum|maximum|at least|expected salary|salary of|paying)\b.*$/i, "")
    .replace(/\s+in\s+([^,]+)$/i, (phrase, place) => cityPattern.test(place) ? "" : phrase)
    .replace(/\b(remote\s+)?(?:jobs?|roles?|positions?|opportunities)\b/gi, "")
    .replace(/\s+/g, " ").trim().replace(/[,.]+$/, "");
  const keywords = first.length > 100 ? first.slice(0, 101).replace(/\s+\S*$/, "").trim().slice(0, 100) : first;
  return {
    queries: keywords ? [{ keywords, location: prefs.location || city || "Pakistan" }] : [],
    filters: prefs,
  };
}

const lower = (value) => (value ?? "").toLowerCase().trim();

export function salaryBounds(job) {
  if (job.salary_currency?.toUpperCase() !== "PKR") return null;
  if (job.salary_min == null && job.salary_max == null) return null;
  return [job.salary_min ?? job.salary_max, job.salary_max ?? job.salary_min];
}

export function matchesFilters(match, filters) {
  const job = match.job;
  const salary = salaryBounds(job);
  const mode = job.work_mode || (job.remote === true ? "Remote" : "");
  if (filters.minScore && match.score < Number(filters.minScore)) return false;
  if (filters.platform && job.platform !== filters.platform) return false;
  if (filters.location && !lower(job.location).includes(lower(filters.location))) return false;
  if (filters.employment && lower(job.employment_type) !== lower(filters.employment)) return false;
  if (filters.experience && lower(job.experience_level) !== lower(filters.experience)) return false;
  if (filters.mode && lower(mode) !== lower(filters.mode)) return false;
  if (filters.salaryMin && (!salary || salary[1] < Number(filters.salaryMin))) return false;
  if (filters.salaryMax && (!salary || salary[0] > Number(filters.salaryMax))) return false;
  return true;
}

export function sortMatches(matches, sort) {
  return [...matches].sort((a, b) => {
    const available = sort === "latest"
      ? (Date.parse(b.job.posted_at) || 0) - (Date.parse(a.job.posted_at) || 0)
      : sort === "salary"
        ? (salaryBounds(b.job)?.[1] ?? -1) - (salaryBounds(a.job)?.[1] ?? -1) : 0;
    return available || b.score - a.score;
  });
}
