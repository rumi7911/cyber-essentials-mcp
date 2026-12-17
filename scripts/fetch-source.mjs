// Downloads the official PDF from the NCSC and checks it is the exact file the
// data was built from. The PDF is not in this repository because the Open
// Government Licence covers its text but not any logos in it.
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";

const { url, sha256 } = JSON.parse(readFileSync(new URL("../data/requirements.json", import.meta.url), "utf8"));
const file = new URL("../source/cyber-essentials-requirements-v3.3.pdf", import.meta.url);
const matches = (bytes) => createHash("sha256").update(bytes).digest("hex") === sha256;

if (existsSync(file) && matches(readFileSync(file))) {
  console.log("Official PDF already here and verified.");
  process.exit(0);
}

let problem = "";
for (let attempt = 1; attempt <= 3; attempt++) {
  try {
    const res = await fetch(url, { signal: AbortSignal.timeout(60_000) });
    if (!res.ok) throw new Error(`the NCSC site answered ${res.status}`);
    const bytes = Buffer.from(await res.arrayBuffer());
    if (!matches(bytes)) {
      console.error(`The PDF at ${url} has changed. Review it, then run scripts/extract.py to rebuild the data.`);
      process.exit(1);
    }
    mkdirSync(new URL(".", file), { recursive: true });
    writeFileSync(file, bytes);
    console.log("Downloaded the official PDF and verified it.");
    process.exit(0);
  } catch (error) {
    problem = error.message;
    await new Promise((done) => setTimeout(done, attempt * 2000));
  }
}
console.error(`Could not download the PDF: ${problem}`);
process.exit(1);
