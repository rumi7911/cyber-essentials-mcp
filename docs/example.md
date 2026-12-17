# A recorded answer

Recorded on 17 December 2026 with Claude Sonnet 5.5 and this server, with no other tools available. Nothing has been edited.

## Question

> We install critical Windows updates once a month, so some go on about 30 days after release. Would that fail Cyber Essentials? Answer in under 120 words.

## Tools Claude chose to call

```json
{"tool": "check_automatic_fails", "input": {"os_and_firmware_critical_updates_within_14_days": "no"}}
{"tool": "search_requirements", "input": {"query": "critical and high-risk security updates installed within 14 days of release", "limit": 3}}
```

## Answer

> Yes, it would very likely fail. Only a Certification Body can make the final call.
>
> The rule is in NCSC Cyber Essentials v3.3, section E.3, page 17. Software must "be updated, including vulnerability fixes, within 14 days of release". That applies where the update fixes vulnerabilities the vendor calls "critical" or "high risk", or ones with a CVSS v3 score of 7 or above.
>
> IASME marking (question A6.4) makes this an **automatic fail**. If you answer "no" to installing critical and high-risk OS updates within 14 days, you fail the assessment.
>
> Moving to a 14-day patch cycle, or turning on automatic updates, would fix it. I haven't checked your application updates or cloud MFA, which carry similar automatic-fail rules.
