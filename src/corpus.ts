import { readFileSync } from "node:fs";

export type Passage = {
  id: string;
  sectionId: string;
  section: string;
  part: string | null;
  page: number; // the number printed on the page
  kind: "text" | "table"; // tables are transcribed by hand, so they are not word-for-word quotes
  text: string;
};

type Corpus = {
  document: string; version: string; dated: string; publisher: string;
  url: string; sha256: string; retrieved: string; licence: string; passages: Passage[];
};

type MarkingRule = { fact: string; question: string; source: string; rule: string; passageId: string; quote: string };
type Marking = {
  appliesFrom: string; checked: string;
  sources: Record<string, { title: string; url: string }>;
  rules: MarkingRule[];
};

const load = <T>(name: string): T =>
  JSON.parse(readFileSync(new URL(`../data/${name}`, import.meta.url), "utf8")) as T;

export const corpus = load<Corpus>("requirements.json");
export const marking = load<Marking>("marking.json");

export const sectionIds = [...new Set(corpus.passages.map((p) => p.sectionId))];

/** A section plus its sub-sections: "E.4" also returns "E.4.mfa". */
export function readSection(id: string): Passage[] {
  return corpus.passages.filter((p) => p.sectionId === id || p.sectionId.startsWith(`${id}.`));
}

export function passageById(id: string): Passage {
  const passage = corpus.passages.find((p) => p.id === id);
  if (!passage) throw new Error(`Unknown passage ${id}`);
  return passage;
}
