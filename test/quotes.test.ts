import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { getDocument } from "pdfjs-dist/legacy/build/pdf.mjs";
import { beforeAll, describe, expect, it } from "vitest";
import { corpus, marking, passageById } from "../src/corpus.js";

// Re-reads the PDF with pdf.js. The passages were made with a different tool
// (poppler), so the two can only agree if both match the document.
const PDF = new URL("../source/cyber-essentials-requirements-v3.3.pdf", import.meta.url);
// Spacing, bullets and line-break hyphens differ between readers. Letters, digits and punctuation must not.
const squash = (s: string) => s.replace(/[•\s\u00ad]/g, "").replace(/-/g, "");
const pages: string[] = [];

beforeAll(async () => {
  const doc = await getDocument({ data: new Uint8Array(readFileSync(PDF)), verbosity: 0 }).promise;
  for (let i = 1; i <= doc.numPages; i++) {
    const content = await (await doc.getPage(i)).getTextContent();
    pages.push(content.items.map((x) => ("str" in x ? x.str : "")).join(" ")
      .replace(/All material is UK Crown Copyright ©/g, "")
      .replace(/Cyber Essentials: Requirements for IT Infrastructure v3\.3\s+April 2026/g, "")
      .replace(/^\s*\d{1,2}\s|\s\d{1,2}\s*$/g, " "));
  }
});

describe("every passage is in the official PDF", () => {
  it("uses the PDF it says it uses", () => {
    expect(createHash("sha256").update(readFileSync(PDF)).digest("hex")).toBe(corpus.sha256);
  });

  it("matches word for word, on the page it gives", () => {
    const missing: string[] = [];
    for (const p of corpus.passages.filter((x) => x.kind === "text")) {
      // Passages can run over a page break, so look at the stated page and the next.
      const here = squash(`${pages[p.page]} ${pages[p.page + 1] ?? ""}`);
      for (const line of p.text.split("\n")) {
        const wanted = squash(line.replace(/^\s*(•|o) /, ""));
        if (!here.includes(wanted)) missing.push(`${p.id}: ${line}`);
      }
    }
    expect(missing).toEqual([]);
  });

  it("leaves out nothing from the body of the document", () => {
    // Remove every passage from the PDF text; only headings and tables should remain.
    let rest = squash(pages.slice(3).join(" "));
    const lines = corpus.passages.filter((p) => p.kind === "text").flatMap((p) => p.text.split("\n"));
    for (const l of lines.map((x) => squash(x.replace(/^\s*(•|o) /, ""))).sort((a, b) => b.length - a.length)) rest = rest.replace(l, "|");
    const left = rest.split("|").filter((x) => x.length > 60);
    expect(left.filter((x) => !/Bothyour|Ownedbyyour|Table[12]/.test(x))).toEqual([]);
  });

  it("marking rules quote their passage exactly", () => {
    for (const r of marking.rules) expect(passageById(r.passageId).text).toContain(r.quote);
  });
});
