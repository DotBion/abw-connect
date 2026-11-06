import type { ChatResponse, Claim, Note } from "@/services/api";

/** Notes that are safety-critical and must stay on the primary answer card. */
export const SAFETY_NOTE_KINDS = new Set(["unresolved_contradiction", "official_over_alumni"]);

const MONTH_DATE =
  /\b(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.?\s+\d{1,2}(?:st|nd|rd|th)?(?:,\s*\d{4})?\b/gi;

export type HealthInfo = {
  mock: boolean;
  retriever: string;
  documents: number;
  default_generator?: string | null;
  knowledge_base?: boolean;
};

export function isRefusalLike(answer: Pick<ChatResponse, "refused" | "kind">): boolean {
  return (
    Boolean(answer.refused) ||
    answer.kind === "greeting" ||
    answer.kind === "off_topic" ||
    answer.kind === "task_request"
  );
}

export function uniqueClaimTexts(claims: Claim[] | undefined): string[] {
  const out: string[] = [];
  for (const c of claims || []) {
    const t = (c.text || "").trim();
    if (!t) continue;
    if (out.includes(t)) continue;
    out.push(t);
  }
  return out;
}

export function dateMentions(...texts: string[]): string[] {
  const found: string[] = [];
  const seen = new Set<string>();
  for (const t of texts) {
    const re = new RegExp(MONTH_DATE.source, MONTH_DATE.flags);
    let m: RegExpExecArray | null;
    while ((m = re.exec(t || ""))) {
      const raw = m[0].replace(/\s+/g, " ").trim();
      const key = raw.toLowerCase().replace(/\.$/, "");
      if (seen.has(key)) continue;
      seen.add(key);
      found.push(raw);
    }
  }
  return found;
}

function dayNumber(phrase: string): number | null {
  const m = phrase.match(/\d{1,2}/);
  return m ? Number(m[0]) : null;
}

/** One phrase per distinct day-of-month, sorted by day — never by retrieval score. */
export function conflictingDatePhrases(claims: Claim[] | undefined): string[] {
  const list = claims || [];
  const official = list.filter((c) => !c.alumni_experience);
  const pool = official.length ? official : list;
  const mentions = dateMentions(...pool.map((c) => `${c.text || ""} ${c.quote || ""}`));
  const byDay = new Map<number, string>();
  for (const phrase of mentions) {
    const day = dayNumber(phrase);
    if (day === null || byDay.has(day)) continue;
    byDay.set(day, phrase);
  }
  return [...byDay.keys()].sort((a, b) => a - b).map((d) => byDay.get(d) as string);
}

export function conflictLead(answer: ChatResponse): string {
  const phrases = conflictingDatePhrases(answer.claims);
  if (phrases.length >= 2) {
    return (
      `The official sources disagree: one says ${phrases[0]} and the other says ${phrases[1]}. ` +
      "Please confirm with AWS event support before relying on either date."
    );
  }
  const note = (answer.notes || []).find((n) => n.kind === "unresolved_contradiction");
  if (note?.text) return note.text;
  return (
    "The official sources disagree and neither overrides the other. " +
    "Please confirm with AWS event support before relying on either value."
  );
}

/**
 * Readable primary answer from already-verified fields only.
 * Unresolved contradictions always lead with disagreement and every cited value.
 * A one-sided LLM summary is never shown as the answer in that case.
 */
export function composePrimaryAnswer(answer: ChatResponse): string {
  if (isRefusalLike(answer)) {
    return (answer.message || answer.refusal || "").trim();
  }
  if (answer.outcome_key === "unresolved_contradiction") {
    return conflictLead(answer);
  }
  const summary = (answer.summary || "").trim();
  if (summary) return summary;
  return uniqueClaimTexts(answer.claims).join("\n\n");
}

export function safetyNotes(notes: Note[] | undefined): Note[] {
  return (notes || []).filter((n) => SAFETY_NOTE_KINDS.has(n.kind));
}

export function detailNotes(notes: Note[] | undefined): Note[] {
  return (notes || []).filter((n) => !SAFETY_NOTE_KINDS.has(n.kind));
}

export function hasTraceDetails(answer: ChatResponse): boolean {
  return Boolean(
    (answer.claims && answer.claims.length) ||
      (answer.notes && answer.notes.length) ||
      answer.generator ||
      answer.outcome ||
      typeof answer.latency_ms === "number" ||
      (answer.passages && answer.passages.length) ||
      (answer.dropped && answer.dropped.length) ||
      answer.interpreted_as ||
      answer.generator_error,
  );
}

export function shortGenerator(name: string | null | undefined): string {
  if (!name) return "";
  if (name === "extractive") return "extractive";
  const m = name.match(/nova[^\s:]*/i);
  if (m) return m[0];
  const last = name.split(":").filter(Boolean).pop();
  return last || name;
}

/**
 * Status-bar label. In AWS/Bedrock mode the local lexical index is unused, so
 * `documents` is often 0 and must not be shown as "0 docs".
 */
export function formatHealthStatus(h: HealthInfo): string {
  const gen = shortGenerator(h.default_generator);
  const kb = h.knowledge_base === true || (!h.mock && h.retriever === "bedrock");
  if (kb) {
    return gen ? `Knowledge base · Bedrock Retrieve · ${gen}` : "Knowledge base · Bedrock Retrieve";
  }
  const docs = `${h.documents} local doc${h.documents === 1 ? "" : "s"}`;
  const mock = h.mock ? "mock" : h.retriever;
  return gen ? `${docs} · ${mock} · ${gen}` : `${docs} · ${mock}`;
}
