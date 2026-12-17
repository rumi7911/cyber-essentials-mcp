import { McpServer } from "@modelcontextprotocol/server";
import * as z from "zod/v4";
import { corpus, marking, readSection, sectionIds, type Passage } from "./corpus.js";
import { checkAutomaticFails } from "./fails.js";
import { search } from "./search.js";

const LIMITS =
  "Guidance only. This cannot say that an organisation will pass: only a Certification Body decides that. An unmet requirement can still fail an assessment even when no automatic fail applies.";

const passageSchema = z.object({
  id: z.string(),
  section: z.string(),
  page: z.number().describe("Page number printed in the document"),
  exactQuote: z.boolean().describe("False for tables, which are transcribed and must not be quoted as exact text"),
  text: z.string(),
});
const sourceSchema = z.object({ document: z.string(), dated: z.string(), url: z.string(), licence: z.string() });
const source = { document: corpus.document, dated: corpus.dated, url: corpus.url, licence: corpus.licence };

const present = (p: Passage) => ({
  id: p.id,
  section: p.part ? `${p.section} > ${p.part}` : p.section,
  page: p.page,
  exactQuote: p.kind === "text",
  text: p.text,
});

// Older clients read only `content`, so the same data goes there as JSON.
const reply = <T extends Record<string, unknown>>(data: T) => ({
  content: [{ type: "text" as const, text: JSON.stringify(data, null, 1) }],
  structuredContent: data,
});

const readOnly = { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false };

export function buildServer(): McpServer {
  const server = new McpServer(
    { name: "cyber-essentials", version: "0.1.0" },
    {
      instructions: [
        `Answers questions about UK Cyber Essentials from ${corpus.document} (${corpus.dated}).`,
        "Start with search_requirements. Quote the returned text exactly and give its section, page and version.",
        "If the passages do not address the question, say the document does not cover it. Do not fill the gap from memory.",
        "Automatic fails are IASME marking rules and are not in the NCSC document. Use check_automatic_fails for those and cite IASME.",
        LIMITS,
      ].join("\n"),
    },
  );

  server.registerTool(
    "search_requirements",
    {
      title: "Search the Cyber Essentials requirements",
      description:
        "Find the exact wording in the official NCSC Cyber Essentials v3.3 requirements. Use it for any question about what is required or in scope. Returns passages with section and page. It always returns its closest matches, so check that they really address the question. If they don't, the document doesn't cover it.",
      inputSchema: z.object({
        query: z.string().trim().min(2).max(500).describe("The situation or topic, e.g. 'home worker using their own router'"),
        limit: z.number().int().min(1).max(10).default(6),
      }),
      outputSchema: z.object({
        passages: z.array(passageSchema),
        wordsNotInDocument: z.array(z.string()).describe("Words from the query that appear nowhere in the document. If the main topic is here, the document probably does not cover it."),
        source: sourceSchema,
        limits: z.string(),
      }),
      annotations: readOnly,
    },
    async ({ query, limit }) => {
      const { hits, wordsNotInDocument } = search(query, limit);
      return reply({ passages: hits.map(present), wordsNotInDocument, source, limits: LIMITS });
    },
  );

  server.registerTool(
    "read_section",
    {
      title: "Read one section",
      description: `Read a whole section of the official requirements, in order. Use it when a search result needs its surrounding text. Sections: ${sectionIds.join(", ")}. D = scope, E.1 = firewalls, E.2 = secure configuration, E.3 = security updates, E.4 = user access, E.5 = malware.`,
      inputSchema: z.object({ sectionId: z.string().max(40).describe("For example E.3 or D.ii") }),
      outputSchema: z.object({ passages: z.array(passageSchema), source: sourceSchema, limits: z.string() }),
      annotations: readOnly,
    },
    async ({ sectionId }) => {
      const passages = readSection(sectionId.trim());
      if (passages.length === 0) {
        return {
          isError: true,
          content: [{ type: "text" as const, text: `No section "${sectionId}". Use one of: D, E, ${sectionIds.join(", ")}` }],
        };
      }
      return reply({ passages: passages.map(present), source, limits: LIMITS });
    },
  );

  const answer = (description: string) => z.enum(["yes", "no", "unknown"]).default("unknown").describe(description);
  server.registerTool(
    "check_automatic_fails",
    {
      title: "Check for automatic fails",
      description:
        "Check the IASME marking rules that fail a whole Cyber Essentials assessment on their own. Covers MFA on cloud services and critical updates within 14 days. Pass only what the user has told you and leave the rest as unknown. It does not check any other requirement.",
      inputSchema: z.object({
        mfa_on_for_all_cloud_admins: answer("Do all administrators use MFA on every cloud service that offers it, even as a paid extra?"),
        mfa_on_for_all_cloud_users: answer("Do all ordinary users use MFA on every cloud service that offers it, even as a paid extra?"),
        os_and_firmware_critical_updates_within_14_days: answer("Are critical and high-risk updates for operating systems and for router and firewall firmware always installed within 14 days?"),
        application_critical_updates_within_14_days: answer("Are critical and high-risk updates for applications and extensions always installed within 14 days?"),
      }),
      outputSchema: z.object({
        outcome: z.enum(["automatic_fail", "no_automatic_fail_found", "incomplete"]),
        checks: z.array(z.object({
          fact: z.string(), answer: z.string(), result: z.string(), markingRule: z.string(),
          markingSource: z.string(), requirementQuote: z.string(), requirementLocation: z.string(),
        })),
        appliesFrom: z.string(),
        markingRulesChecked: z.string(),
        source: sourceSchema,
        limits: z.string(),
      }),
      annotations: readOnly,
    },
    async (answers) =>
      reply({
        ...checkAutomaticFails(answers),
        appliesFrom: marking.appliesFrom,
        markingRulesChecked: marking.checked,
        source,
        limits: LIMITS,
      } as {
        outcome: "automatic_fail" | "no_automatic_fail_found" | "incomplete";
        checks: ReturnType<typeof checkAutomaticFails>["checks"];
        appliesFrom: string; markingRulesChecked: string; source: typeof source; limits: string;
      }),
  );

  return server;
}
