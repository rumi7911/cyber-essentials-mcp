import { describe, expect, it } from "vitest";
import { search } from "../src/search.js";

// Practice queries, kept separate from eval/questions.json so the search is
// never tuned on the questions it is scored with.
const cases: [string, string][] = [
  ["Does Google Workspace need MFA for everyone?", "E.4#10"],
  ["do we need two-factor on cloud services", "E.4#10"],
  ["how quickly must critical patches be installed", "E.3#6"],
  ["can we keep using software the vendor no longer supports", "E.3#6"],
  ["is a supplier's own laptop in scope", "D.vi#3"],
  ["employee left the company, when to remove their account", "E.4#10"],
  ["minimum password length without MFA", "E.4.passwords#2"],
  ["how many wrong guesses before a device locks", "E.2.unlocking#2"],
  ["can we leave a cloud service out of scope", "D.overview#7"],
  ["is the router we gave a remote worker in scope", "D.ii#2"],
  ["do we need antivirus on every device", "E.5#7"],
  ["are backups required", "C#1"],
  ["should staff change passwords every 90 days", "E.4.passwords#2"],
  ["is SMS acceptable for MFA", "E.4.mfa#5"],
  ["guest accounts on computers", "E.2#6"],
  ["open a firewall port for a customer portal, who approves it", "E.1#8"],
];

describe("search", () => {
  it.each(cases)("%s", (query, expected) => {
    expect(search(query).hits.map((h) => h.id)).toContain(expected);
  });
  it("reports words the document never uses", () => {
    expect(search("do we need a SOC 2 audit and a bug bounty").wordsNotInDocument).toEqual(expect.arrayContaining(["soc", "audit", "bounty"]));
  });
  it("returns nothing for words it has never seen", () => {
    expect(search("xylophone").hits).toEqual([]);
  });
});
