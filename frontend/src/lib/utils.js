import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export const cn = (...inputs) => twMerge(clsx(inputs));

export function formatDate(date, options = { dateStyle: "medium" }) {
  if (!date || Number.isNaN(new Date(date).getTime())) return null;
  return new Intl.DateTimeFormat("en-PK", { ...options, timeZone: "Asia/Karachi" }).format(new Date(date));
}

export function scoreLabel(score) {
  if (score >= 80) return "Strong match";
  if (score >= 60) return "Good match";
  return "Limited match";
}
