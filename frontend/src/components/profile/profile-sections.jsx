import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export function SkillList({ values, empty = "No skills listed", tone = "neutral" }) {
  if (!values?.length) return <p className="text-sm text-muted-foreground">{empty}</p>;
  const tones = {
    neutral: "border-[#e1e8f6] bg-[#f4f7ff] text-[#3e5586]",
    positive: "border-[#d5ecdf] bg-[#ecf9f2] text-[#24724f]",
    missing: "border-[#efdfce] bg-[#fff6eb] text-[#8a4a17]",
  };
  return <div className="flex flex-wrap gap-1.5">
    {[...new Set(values)].map((value) => <Badge key={value} variant="outline" className={`max-w-full rounded-md font-medium whitespace-normal break-words ${tones[tone]}`}>{value}</Badge>)}
  </div>;
}

function Panel({ name, children }) {
  return <Card className="surface gap-3.5 py-5"><CardHeader className="px-5"><CardTitle className="text-base">{name}</CardTitle></CardHeader>
    <CardContent className="px-5">{children}</CardContent></Card>;
}

function TextValue({ value, blank = "Not listed on resume" }) {
  return <p className="text-sm leading-6 break-words text-[#405171]">{value ?? blank}</p>;
}

function Items({ items, show }) {
  if (!items?.length) return <TextValue />;
  return items.map((item, index) => <div key={index}>
    {index > 0 && <Separator className="my-4" />}
    {show(item)}
  </div>);
}

export function ProfileSections({ profile }) {
  const personal = [
    ["Name", profile.full_name], ["Email", profile.email], ["Phone", profile.phone], ["Location", profile.location],
    ["Experience", profile.years_of_experience == null ? null : `${profile.years_of_experience} years`],
  ];
  const groups = [
    ["Skills", profile.skills], ["Programming languages", profile.programming_languages],
    ["Frameworks", profile.frameworks], ["Tools and technologies", profile.tools_and_technologies],
  ];
  return <Tabs defaultValue="overview" className="gap-4">
    <TabsList aria-label="Resume sections" className="h-auto max-w-full flex-wrap justify-start">
      <TabsTrigger value="overview">Overview</TabsTrigger>
      <TabsTrigger value="experience">Experience</TabsTrigger>
      <TabsTrigger value="education">Education & projects</TabsTrigger>
    </TabsList>
    <TabsContent value="overview" className="grid items-start gap-4 md:grid-cols-2">
      <Panel name="Personal information">
        <dl className="grid gap-3.5 sm:grid-cols-2">
          {personal.map(([label, value]) => <div key={label} className="min-w-0"><dt className="text-xs font-medium text-muted-foreground">{label}</dt>
            <dd><TextValue value={value} /></dd></div>)}
        </dl>
      </Panel>
      <Panel name="Professional summary"><TextValue value={profile.professional_summary} /></Panel>
      <div className="md:col-span-2">
        <Panel name="Technical skills"><div className="grid gap-4 md:grid-cols-2">
          {groups.map(([label, values]) => <div key={label}><p className="mb-2 text-xs font-semibold text-[#5b6980]">{label}</p><SkillList values={values} /></div>)}
        </div></Panel>
      </div>
    </TabsContent>
    <TabsContent value="experience">
      <Panel name="Work experience"><Items items={profile.experience} show={(role) => <>
        <p className="font-semibold">{role.title || role.company || "Work experience"}</p>
        <TextValue value={[role.title && role.company, [role.start, role.end].filter(Boolean).join(" to ")].filter(Boolean).join(" · ") || null} blank="Dates and company not listed" />
        {role.highlights.length > 0 && <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted-foreground">
          {role.highlights.map((item, index) => <li key={index}>{item}</li>)}
        </ul>}
      </>} /></Panel>
    </TabsContent>
    <TabsContent value="education" className="grid items-start gap-4 md:grid-cols-2">
      <Panel name="Education"><Items items={profile.education} show={(item) => <>
        <p className="font-semibold">{[item.degree, item.field].filter(Boolean).join(" · ") || "Education"}</p>
        <TextValue value={[item.institution, item.graduation_date].filter(Boolean).join(" · ") || null} />
      </>} /></Panel>
      <Panel name="Projects"><Items items={profile.projects} show={(item) => <>
        <p className="font-semibold">{item.name || "Project"}</p><TextValue value={item.description} />
        <div className="mt-2"><SkillList values={item.technologies} empty="No project technologies listed" /></div>
      </>} /></Panel>
      <Panel name="Certifications"><SkillList values={profile.certifications} empty="No certifications listed" /></Panel>
    </TabsContent>
  </Tabs>;
}
