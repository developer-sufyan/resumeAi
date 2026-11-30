"use client";

import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { EMPLOYMENT, EXPERIENCE, WORK_MODES } from "@/lib/constants";

export function Choice({ id, label, value, choices, onChange, empty = "Any" }) {
  return <div className="min-w-0">
    <label id={`${id}-label`} htmlFor={id} className="mb-1.5 block text-xs font-semibold text-[#435473]">{label}</label>
    <Select value={value || "_any"} onValueChange={(next) => onChange(next === "_any" ? "" : next)}>
      <SelectTrigger aria-labelledby={`${id}-label`} id={id} className="w-full min-w-0"><SelectValue /></SelectTrigger>
      <SelectContent><SelectItem value="_any">{empty}</SelectItem>{choices.map((option) => {
        const [value, text] = Array.isArray(option) ? option : [option, option];
        return <SelectItem key={value} value={value}>{text}</SelectItem>;
      })}</SelectContent>
    </Select>
  </div>;
}

export function TextField({ id, label, ...props }) {
  return <div className="min-w-0"><label htmlFor={id} className="mb-1.5 block text-xs font-semibold text-[#435473]">{label}</label>
    <Input id={id} {...props} /></div>;
}

export function PreferenceFields({ prefix, value, onChange }) {
  const field = (name) => ({ id: `${prefix}-${name}`, value: value[name] ?? "" });
  const select = (name) => ({ ...field(name), onChange: (next) => onChange(name, next) });
  return <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
    <TextField {...field("location")} label="Location" placeholder="e.g. Karachi" maxLength={80} onChange={(event) => onChange("location", event.target.value)} />
    <TextField {...field("salaryMin")} label="Minimum salary (PKR)" placeholder="e.g. 80,000" type="number" min="1" step="1" inputMode="numeric" onChange={(event) => onChange("salaryMin", event.target.value)} />
    <TextField {...field("salaryMax")} label="Maximum salary (PKR)" placeholder="e.g. 150,000" type="number" min="1" step="1" inputMode="numeric" onChange={(event) => onChange("salaryMax", event.target.value)} />
    <Choice {...select("experience")} label="Experience level" choices={EXPERIENCE} />
    <Choice {...select("employment")} label="Employment type" choices={EMPLOYMENT} />
    <Choice {...select("mode")} label="Work arrangement" choices={WORK_MODES} />
  </div>;
}
