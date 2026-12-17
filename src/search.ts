import { corpus, type Passage } from "./corpus.js";

// Plain keyword search (BM25). The document is 26 pages, so this is enough:
// no embeddings, no API key, and the same question always gives the same answer.

const STOP = new Set(
  "a an the and or of to in on for is are be it its we our us you your i my they their he she his her do does did have has had not no if at by with from as that this which who what when where how can could should would must will was were been so but than then there about into any all some only because still same every each".split(" "),
);

// Everyday words mapped to the words the document uses.
const SYNONYMS: Record<string, string[]> = {
  "2fa": ["mfa", "multi", "factor"],
  mfa: ["multi", "factor", "authentication"],
  patch: ["update", "fix"],
  patching: ["update", "fix"],
  antivirus: ["malware", "protection", "mechanism"],
  factor: ["mfa", "authentication"],
  quickly: ["days", "within"],
  guess: ["attempts", "brute", "guesses"],
  lock: ["locking", "unlocking"],
  google: ["cloud", "services"],
  microsoft: ["cloud", "services"],
  365: ["cloud", "services"],
  linkedin: ["cloud", "services"],
  facebook: ["cloud", "services"],
  expire: ["expiry"],
  backup: ["backing", "data"],
  change: ["expiry"],
  phone: ["mobile"],
  pin: ["unlock", "credential"],
  login: ["account", "credential"],
  shared: ["unique", "credential"],
  share: ["unique", "credential"],
  laptop: ["device"],
  contractor: ["third", "party"],
  supplier: ["third", "party"],
  msp: ["third", "party"],
  personal: ["byod", "owned"],
  byod: ["owned", "device"],
  wifi: ["wireless"],
  saas: ["cloud"],
  social: ["cloud"],
  crm: ["cloud"],
  eol: ["unsupported", "supported"],
  unsupported: ["supported", "removed"],
  obsolete: ["unsupported", "supported"],
  admin: ["administrative", "administrator"],
};

/** Crude on purpose: cuts common endings so "updates" matches "update". */
export function stem(word: string): string {
  return word
    .replace(/(ations?|ating|ated|ates?)$/, "at")
    .replace(/(ives?|ors?)$/, "")
    .replace(/(ings?|ed|es|s)$/, "")
    .replace(/e$/, "");
}

const words = (text: string): string[] =>
  (text.toLowerCase().replace(/[’']/g, "").match(/[a-z0-9]+/g) ?? []).filter((w) => !STOP.has(w));

/** What an organisation must do ranks above explanations of why. */
function importance(p: Passage): number {
  if (/^(Applies to|Example):/.test(p.text)) return 0.5;
  if (p.part === "Aim" || p.part === "Introduction" || p.sectionId === "F" || p.sectionId === "NEW") return 0.6;
  return /\bmust\b|\bin scope\b|\bout of scope\b/.test(p.text) ? 1.5 : 1;
}

// One entry per bullet, with its intro line. Otherwise a rule that sits inside a
// long list loses to a short passage that only mentions the same word.
function units(p: Passage): string[] {
  const lines = p.text.split("\n");
  if (p.kind === "table" || lines.length === 1) return [p.text];
  const intro = lines[0]!.startsWith("•") ? "" : lines[0]!;
  const bullets: string[] = [];
  for (const line of intro ? lines.slice(1) : lines) {
    if (line.startsWith("•") || bullets.length === 0) bullets.push(line);
    else bullets[bullets.length - 1] += ` ${line}`;
  }
  return bullets.map((b) => `${intro} ${b}`);
}

const docs = corpus.passages.flatMap((passage) =>
  units(passage).map((text) => {
    const terms = words(`${passage.section} ${text}`).map(stem);
    const counts = new Map<string, number>();
    for (const t of terms) counts.set(t, (counts.get(t) ?? 0) + 1);
    return { passage, counts, length: terms.length };
  }),
);
const averageLength = docs.reduce((sum, d) => sum + d.length, 0) / docs.length;
const documentFrequency = new Map<string, number>();
for (const d of docs) for (const t of d.counts.keys()) documentFrequency.set(t, (documentFrequency.get(t) ?? 0) + 1);

export type SearchResult = { hits: Passage[]; wordsNotInDocument: string[] };

export function search(query: string, limit = 6): SearchResult {
  const asked = [...new Set(words(query))];
  const weights = new Map<string, number>();
  for (const word of asked) {
    weights.set(stem(word), 1);
    for (const s of SYNONYMS[word] ?? SYNONYMS[word.replace(/(es|s)$/, "")] ?? SYNONYMS[word.replace(/s$/, "")] ?? []) {
      if (!weights.has(stem(s))) weights.set(stem(s), 0.5);
    }
  }

  const k = 1.4, b = 0.6;
  const scored = docs.map((d) => {
    let score = 0;
    for (const [term, weight] of weights) {
      const tf = d.counts.get(term);
      if (!tf) continue;
      const df = documentFrequency.get(term)!;
      const idf = Math.log(1 + (docs.length - df + 0.5) / (df + 0.5));
      score += (weight * idf * tf * (k + 1)) / (tf + k * (1 - b + (b * d.length) / averageLength));
    }
    // Rules matter more than background reading.
    score *= importance(d.passage);
    return { passage: d.passage, score };
  });

  const ranked = scored.filter((s) => s.score > 0).sort((x, y) => y.score - x.score).map((s) => s.passage);
  return {
    hits: [...new Set(ranked)].slice(0, limit), // a passage counts once, at its best bullet
    wordsNotInDocument: asked.filter((w) => !documentFrequency.has(stem(w))),
  };
}
