export type Job = {
  title: string; company?: string; location?: string; platform: string; description?: string;
  employment_type?: string; experience_level?: string; remote?: boolean; posted_at?: string;
  salary_min?: number; salary_max?: number; salary_currency?: string;
  url: string; job_url?: string; application_url?: string;
};
export type Match = {job: Job; score: number; recommendation?: string; matching_skills?: string[]; missing_skills?: string[]};
export type Report = {
  matches: Match[]; resume_id?: string; warnings?: string[];
  platforms?: {platform: string; status: string; message?: string; links: {url: string; query: {keywords: string}}[]}[];
};
const titles = ["Brand Designer", "Web Designer", "UI Engineer", "Product Designer", "Frontend Developer"];
const studios = ["Forma Studio", "Made by Field", "Linear Works", "Studio Grove", "Contour Lab"];
export const preview: Match[] = titles.map((title, index) => ({
  score: [80,91,87,78,83][index],
  job: {title, company: studios[index], location: ["Lahore, Pakistan","Karachi, Pakistan","Islamabad, Pakistan"][index % 3],
    platform: "Design preview", url: "preview-" + index, employment_type: "Full-time",
    experience_level: ["Middle", "Junior", "Senior"][index % 3], remote: index % 2 === 0,
    salary_min: 75000 + index * 22000, salary_max: 110000 + index * 28000, salary_currency: "PKR",
    description: "An illustrative job card showing how ResumeAi presents opportunities. Run a search or upload a resume to find live job postings."},
}));
export function external(value?: string) {
  if (!value) return undefined;
  try { const url = new URL(value); return /^https?:$/.test(url.protocol) ? url.href : undefined; } catch { return undefined; }
}
export function salary(job: Job) {
  const min = job.salary_min, max = job.salary_max;
  if (min == null && max == null) return "Salary unlisted";
  const format = new Intl.NumberFormat("en-PK", {notation: "compact", maximumFractionDigits: 1});
  return (job.salary_currency ? job.salary_currency + " " : "") + (min != null && max != null && max !== min
    ? format.format(min) + "–" + format.format(max) : format.format(min ?? max ?? 0));
}
export async function runApi(path: string, body: BodyInit, signal: AbortSignal) {
  const response = await fetch("/backend/" + path, {
    method: "POST", body, signal,
    headers: typeof body === "string" ? {"content-type": "application/json"} : undefined,
  });
  const result = await response.json().catch(() => null);
  if (!response.ok || !result) {
    throw new Error(typeof result?.detail === "string" ? result.detail : "Job search is unavailable. Check that the RolePilot backend is running.");
  }
  return result as Report;
}
