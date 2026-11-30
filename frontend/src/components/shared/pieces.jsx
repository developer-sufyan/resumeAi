import { CircleAlert, Search } from "lucide-react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { cn } from "@/lib/utils";

export function PageHeader({ title, description, action }) {
  return <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
    <div><h1 className="text-[27px] leading-tight font-bold tracking-[-.045em] text-[#172642] sm:text-[31px]">{title}</h1>
      <p className="mt-1.5 max-w-2xl text-sm leading-6 text-muted-foreground">{description}</p></div>
    {action}
  </div>;
}

export function EmptyState({ title, description, action, icon: Icon = Search, className }) {
  return <div className={cn("surface grid justify-items-center gap-2 px-5 py-12 text-center", className)}>
    <div className="mb-2 grid size-12 place-items-center rounded-xl bg-[#edf2ff] text-primary"><Icon size={22} /></div>
    <h2 className="text-base font-semibold">{title}</h2>
    <p className="max-w-md text-sm leading-6 text-muted-foreground">{description}</p>
    {action && <div className="mt-3">{action}</div>}
  </div>;
}

export function ErrorNotice({ children }) {
  return <Alert variant="destructive" className="border-[#f1c6cf] bg-[#fff7f8]">
    <CircleAlert size={16} /><AlertDescription className="text-[#9d263d]">{children}</AlertDescription>
  </Alert>;
}

export function SectionTitle({ icon: Icon, title, description }) {
  return <div className="flex items-start gap-3">
    {Icon && <span className="grid size-10 shrink-0 place-items-center rounded-[10px] bg-[#edf2ff] text-primary"><Icon size={19} /></span>}
    <div className="min-w-0"><h2 className="text-[16px] font-semibold tracking-[-.025em] text-[#1a2b48]">{title}</h2>
      {description && <p className="mt-0.5 text-[13px] leading-5 text-muted-foreground">{description}</p>}</div>
  </div>;
}
