"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Bell, Bookmark, BriefcaseBusiness, ChevronDown, ChevronRight, FileText, LayoutDashboard,
  LogOut, Menu, Settings2, Sparkles, UserRound } from "lucide-react";
import { useState } from "react";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel,
  DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Sheet, SheetContent, SheetDescription, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { useWorkspace } from "@/components/shared/workspace-provider";
import { cn } from "@/lib/utils";

const primary = [
  ["/", "Overview", LayoutDashboard],
  ["/jobs", "Find Jobs", BriefcaseBusiness],
  ["/resume", "My Resume", FileText],
  ["/saved-jobs", "Saved Jobs", Bookmark],
];
const account = [
  ["/profile", "Profile", UserRound],
  ["/settings", "Settings", Settings2],
];

function Brand({ onNavigate }) {
  return (
    <Link href="/" onClick={onNavigate} className="inline-flex items-center gap-2.5 rounded-lg">
      <span className="grid size-9 place-items-center rounded-[11px] bg-primary text-white shadow-sm"><Sparkles size={19} /></span>
      <span className="text-[20px] font-bold tracking-[-.06em] text-[#14223d]">Role<span className="text-primary">Pilot</span></span>
    </Link>
  );
}

function Identity({ name }) {
  const initials = name?.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
  return <Avatar className="size-8 shrink-0"><AvatarFallback className="bg-[#e8eeff] text-xs font-semibold text-[#3657bb]">
    {initials || <UserRound size={15} aria-hidden />}
  </AvatarFallback></Avatar>;
}

function Navigation({ path, onNavigate, onEnd }) {
  const { resume } = useWorkspace();
  const name = resume?.analysis.profile.full_name;
  const email = resume?.analysis.profile.email;
  return (
    <div className="flex h-full min-h-0 flex-col bg-white">
      <div className="flex h-[72px] shrink-0 items-center border-b px-[23px]"><Brand onNavigate={onNavigate} /></div>
      <nav aria-label="Main navigation" className="flex-1 space-y-7 overflow-y-auto px-3.5 py-7">
        {[[primary, "Workspace"], [account, "Account"]].map(([items, label]) => <div key={label}>
          <p className="mb-2 px-3 text-[10px] font-bold tracking-[.13em] text-[#6c7a92] uppercase">{label}</p>
          <ul className="space-y-1">
            {items.map(([href, title, Icon]) => {
              const current = href === path || (href === "/" && path === "/dashboard");
              return <li key={href}><Link href={href} onClick={onNavigate} aria-current={current ? "page" : undefined}
                className={cn("relative flex min-h-11 items-center gap-3 rounded-[9px] px-3 text-[13px] font-medium text-[#526179] hover:bg-[#f3f6fb] hover:text-[#23385f]",
                  current && "bg-[#edf2ff] font-semibold text-[#294fc6] hover:bg-[#edf2ff] hover:text-[#294fc6]")}>
                <Icon size={17} strokeWidth={current ? 2.15 : 1.8} />{title}
              </Link></li>;
            })}
          </ul>
        </div>)}
      </nav>
      <div className="border-t p-3.5">
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="h-auto w-full justify-start gap-2.5 rounded-lg p-2 text-left" aria-label="Workspace account">
              <Identity name={name} />
              <span className="min-w-0 flex-1">
                <span className="block truncate text-xs font-semibold text-[#253653]">{name || "My workspace"}</span>
                <span className="block truncate text-[11px] font-normal text-muted-foreground">{email || "Local account"}</span>
              </span>
              <ChevronDown className="size-3.5 text-muted-foreground" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start" className="w-48">
            <DropdownMenuLabel>Workspace account</DropdownMenuLabel>
            <DropdownMenuItem asChild><Link href="/profile" onClick={onNavigate}><UserRound />Profile</Link></DropdownMenuItem>
            <DropdownMenuItem asChild><Link href="/settings" onClick={onNavigate}><Settings2 />Settings</Link></DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem onSelect={() => { onNavigate?.(); onEnd(); }}><LogOut />End local session</DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </div>
  );
}

export function AppShell({ children }) {
  const path = usePathname();
  const router = useRouter();
  const { resume, endSession } = useWorkspace();
  const [menu, setMenu] = useState(false);
  const [ending, setEnding] = useState(false);
  const name = resume?.analysis.profile.full_name;
  const page = [...primary, ...account].find(([href]) => href === path)?.[1] ?? "Overview";
  const openEnd = () => setEnding(true);
  if (path === "/" || path === "/dashboard") return children;
  return (
    <div className="min-h-dvh">
      <a href="#main-content" className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded focus:bg-white focus:p-3">Skip to content</a>
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[224px] border-r lg:block">
        <Navigation path={path} onEnd={openEnd} />
      </aside>
      <div className="lg:pl-[224px]">
        <header className="sticky top-0 z-20 border-b bg-white">
          <div className="mx-auto flex h-[71px] max-w-[1584px] items-center justify-between gap-4 px-4 sm:px-7 xl:px-10">
            <div className="flex min-w-0 items-center gap-3">
              <Sheet open={menu} onOpenChange={setMenu}>
                <SheetTrigger asChild><Button variant="ghost" size="icon" className="lg:hidden" aria-label="Open navigation"><Menu size={21} /></Button></SheetTrigger>
                <SheetContent side="left" className="w-[265px] gap-0 p-0 [&>button]:top-[24px]">
                  <SheetTitle className="sr-only">Workspace navigation</SheetTitle>
                  <SheetDescription className="sr-only">Go to a workspace page.</SheetDescription>
                  <Navigation path={path} onNavigate={() => setMenu(false)} onEnd={openEnd} />
                </SheetContent>
              </Sheet>
              <nav aria-label="Breadcrumb" className="flex min-w-0 items-center gap-2 text-[13px]">
                <Link href="/" className="hidden text-[#62728b] hover:text-primary sm:block">Workspace</Link>
                <ChevronRight size={13} className="hidden text-[#8291a7] sm:block" />
                <span aria-current="page" className="truncate font-semibold text-[#1d2d49]">{page}</span>
              </nav>
            </div>
            <div className="flex items-center gap-3 sm:gap-4">
              <DropdownMenu>
                <DropdownMenuTrigger asChild><Button variant="ghost" size="icon" className="rounded-full text-[#53637c]" aria-label="Notifications"><Bell size={18} /></Button></DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-56"><DropdownMenuLabel>Notifications</DropdownMenuLabel>
                  <DropdownMenuSeparator /><p className="px-2 py-2 text-xs text-muted-foreground">No new notifications.</p>
                </DropdownMenuContent>
              </DropdownMenu>
              <span className="h-6 w-px bg-border" />
              <Link href="/profile" className="rounded-full" aria-label="Open candidate profile"><Identity name={name} /></Link>
            </div>
          </div>
        </header>
        <main id="main-content" className="mx-auto max-w-[1584px] px-4 pt-7 pb-11 sm:px-7 sm:pt-8 xl:px-10">{children}</main>
      </div>
      <Dialog open={ending} onOpenChange={setEnding}>
        <DialogContent>
          <DialogHeader><DialogTitle>End local session?</DialogTitle>
            <DialogDescription>Clear the active resume and search from this tab. Saved jobs and preferences stay on this device.</DialogDescription>
          </DialogHeader>
          <DialogFooter><Button variant="outline" onClick={() => setEnding(false)}>Cancel</Button>
            <Button onClick={() => { endSession(); setEnding(false); router.push("/"); }}>End session</Button></DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
