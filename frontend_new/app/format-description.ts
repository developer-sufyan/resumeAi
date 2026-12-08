type Section = { heading?: string; paragraphs: string[]; bullets: boolean };

const headings = /\b(Role Overview|About the Role|Job Description|Key Responsibilities|Responsibilities|Technical Skills|Required Skills|Preferred Skills|Minimum Qualifications|Preferred Qualifications|Qualifications|Requirements|Communication|Additional Information|What We Offer|Benefits)(?=\s*(?::|\n|\s+[A-Z]))/gi;
const actions = /(?=\s+(?:Work with|Develop|Write|Collaborate|Debug|Participate|Contribute|Design|Build|Maintain|Implement|Manage|Support|Proficiency in|Experience with|Working knowledge of|Familiarity with|Strong understanding of|Minimum \d|Excellent communication)\b)/;

function bodyBlocks(content: string, heading?: string): Pick<Section, "paragraphs" | "bullets"> {
  const lines = content.split(/\n+/).map(line => line.trim()).filter(Boolean);
  if (lines.length > 1 && lines.every(line => /^[-•*]\s/.test(line))) {
    return { paragraphs: lines.map(line => line.replace(/^[-•*]\s+/, "")), bullets: true };
  }
  if (lines.length === 1 && /^(?:key responsibilities|responsibilities|technical skills|required skills|preferred skills|qualifications|requirements)$/i.test(heading || "")) {
    const items = lines[0].split(actions).map(line => line.trim()).filter(Boolean);
    if (items.length >= 3) return { paragraphs: items, bullets: true };
  }
  return { paragraphs: lines, bullets: false };
}

export function formatDescription(text: string): Section[] {
  const content = text.replace(/\r\n?/g, "\n").trim();
  if (!content) return [];
  // Existing API reports can contain flattened text. Recover common labels
  // only when they begin a line or appear in their original title case.
  const markers = [...content.matchAll(headings)].filter(match => {
    const index = match.index;
    const label = match[0];
    return index === 0 || content[index - 1] === "\n" ||
      (/\s/.test(content[index - 1]) && /^[A-Z]/.test(label) && /^\s*(?::|[A-Z])/.test(content.slice(index + label.length)));
  });
  if (!markers.length) return [bodyBlocks(content)];
  const sections: Section[] = [];
  const introduction = content.slice(0, markers[0].index).trim();
  if (introduction) sections.push(bodyBlocks(introduction));
  for (const [index, marker] of markers.entries()) {
    const title = marker[0];
    const body = content.slice(marker.index + title.length, markers[index + 1]?.index)
      .replace(/^\s*:?\s*/, "").trim();
    if (body) sections.push({ heading: title, ...bodyBlocks(body, title) });
  }
  return sections.length ? sections : [bodyBlocks(content)];
}
