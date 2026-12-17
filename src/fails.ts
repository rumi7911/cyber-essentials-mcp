import { marking, passageById } from "./corpus.js";

export const FACTS = [
  "mfa_on_for_all_cloud_admins",
  "mfa_on_for_all_cloud_users",
  "os_and_firmware_critical_updates_within_14_days",
  "application_critical_updates_within_14_days",
] as const;
export type Fact = (typeof FACTS)[number];
export type Answer = "yes" | "no" | "unknown";

export function checkAutomaticFails(answers: Partial<Record<Fact, Answer>>) {
  const checks = marking.rules.map((rule) => {
    const answer = answers[rule.fact as Fact] ?? "unknown";
    const passage = passageById(rule.passageId);
    const source = marking.sources[rule.source]!;
    return {
      fact: rule.fact,
      answer,
      result: answer === "no" ? "automatic_fail" : answer === "yes" ? "not_triggered" : "unknown",
      markingRule: rule.rule,
      markingSource: `${source.title}, question ${rule.question}: ${source.url}`,
      requirementQuote: rule.quote,
      requirementLocation: `${passage.section}, page ${passage.page}`,
    };
  });
  const failed = checks.some((c) => c.result === "automatic_fail");
  const unknown = checks.some((c) => c.result === "unknown");
  return {
    outcome: failed ? "automatic_fail" : unknown ? "incomplete" : "no_automatic_fail_found",
    checks,
  };
}
