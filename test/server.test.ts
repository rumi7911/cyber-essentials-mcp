import { Client } from "@modelcontextprotocol/client";
import { StdioClientTransport } from "@modelcontextprotocol/client/stdio";
import { afterAll, beforeAll, describe, expect, it } from "vitest";

// Starts the real program and talks to it the way Claude would.
const client = new Client({ name: "test", version: "1" });
beforeAll(() => client.connect(new StdioClientTransport({ command: "node", args: ["dist/stdio.js"] })));
afterAll(() => client.close());
const call = async (name: string, args: Record<string, unknown>) => (await client.callTool({ name, arguments: args })) as any;

describe("server", () => {
  it("offers three read-only tools", async () => {
    const { tools } = await client.listTools();
    expect(tools.map((t) => t.name).sort()).toEqual(["check_automatic_fails", "read_section", "search_requirements"]);
    expect(tools.every((t) => t.annotations?.readOnlyHint)).toBe(true);
  });
  it("gives quote, section, page and version", async () => {
    const r = (await call("search_requirements", { query: "critical updates 14 days" })).structuredContent;
    expect(r.passages[0]).toMatchObject({ exactQuote: true, page: expect.any(Number), section: expect.stringContaining("E.") });
    expect(r.source.document).toContain("v3.3");
  });
  it("returns sub-sections and rejects unknown sections", async () => {
    const r = (await call("read_section", { sectionId: "E.4" })).structuredContent;
    expect(r.passages.some((p: any) => p.id.startsWith("E.4.mfa"))).toBe(true);
    expect((await call("read_section", { sectionId: "Z.9" })).isError).toBe(true);
  });
  it("one 'no' is an automatic fail, whatever else is true", async () => {
    const r = (await call("check_automatic_fails", { mfa_on_for_all_cloud_users: "no", mfa_on_for_all_cloud_admins: "yes" })).structuredContent;
    expect(r.outcome).toBe("automatic_fail");
  });
  it("missing facts are incomplete, never clear", async () => {
    expect((await call("check_automatic_fails", {})).structuredContent.outcome).toBe("incomplete");
  });
  it("never says an organisation will pass", async () => {
    const yes = "yes";
    const r = (await call("check_automatic_fails", {
      mfa_on_for_all_cloud_admins: yes, mfa_on_for_all_cloud_users: yes,
      os_and_firmware_critical_updates_within_14_days: yes, application_critical_updates_within_14_days: yes,
    })).structuredContent;
    expect(r.outcome).toBe("no_automatic_fail_found");
    expect(r.limits).toContain("cannot say that an organisation will pass");
  });
  it("rejects bad input", async () => {
    const r = await call("search_requirements", { query: "x".repeat(501) }).catch((e) => ({ isError: true, e }));
    expect(r.isError).toBe(true);
  });
});
