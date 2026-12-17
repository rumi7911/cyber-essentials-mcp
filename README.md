<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img src="docs/assets/logo-light.svg" alt="cyber-essentials-mcp: the exact line, from the official document" width="440">
  </picture>
</p>

<p align="center">
  Gives an AI assistant the official UK Cyber Essentials requirements,<br>
  so it can say whether something would fail and quote the exact line.
</p>

<p align="center">
  <a href="https://github.com/rumi7911/cyber-essentials-mcp/actions/workflows/ci.yml"><img src="https://github.com/rumi7911/cyber-essentials-mcp/actions/workflows/ci.yml/badge.svg" alt="Test status"></a>
</p>

<p align="center">
  <a href="#results">Results</a> &nbsp;·&nbsp;
  <a href="#install">Install</a> &nbsp;·&nbsp;
  <a href="#how-it-works">How it works</a> &nbsp;·&nbsp;
  <a href="#what-it-cant-do">Limits</a>
</p>

Cyber Essentials is a UK government-backed security certificate for businesses. This is a read-only [MCP](https://modelcontextprotocol.io) server for version 3.3 of its rules (April 2026). It needs no API key, makes no network calls and stores nothing.

## A real answer

> **We install critical Windows updates once a month, so some go on about 30 days after release. Would that fail Cyber Essentials?**
>
> Yes, it would very likely fail. Only a Certification Body can make the final call.
>
> The rule is in NCSC Cyber Essentials v3.3, section E.3, page 17. Software must "be updated, including vulnerability fixes, within 14 days of release". That applies where the update fixes vulnerabilities the vendor calls "critical" or "high risk", or ones with a CVSS v3 score of 7 or above.
>
> IASME marking (question A6.4) makes this an **automatic fail**. [...]

This is Claude Sonnet 5.5 using the server, shortened. [Read the full recording](docs/example.md), including the tools it chose to call.

## Results

The same model answered the same 20 questions twice, with and without the server. A script did the marking.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/results-dark.svg">
    <img src="docs/assets/results-light.svg" alt="Bar chart of the results in the table below" width="480">
  </picture>
</p>

The smaller model improved on everything. The larger one already knew the verdicts, and the server made it wrong once. What it gained was evidence you can check.

<details>
<summary>The numbers, and how the test was run</summary>

| | Haiku 5.5 without | Haiku 5.5 with | Sonnet 5.5 without | Sonnet 5.5 with |
| --- | --- | --- | --- | --- |
| Right verdict | 33/40 | 40/40 | 40/40 | 39/40 |
| Automatic fail judged correctly | 25/40 | 38/40 | 36/40 | 40/40 |
| Gave a real quote | 0/30 | 29/30 | 1/30 | 29/30 |

- The questions were written and fingerprinted before the server existed. They are in [`eval/questions.json`](eval/questions.json).
- 15 are marked against IASME's published guidance. The other 5 are on topics the document does not cover, where the right answer is "not covered".
- A quote counts only if a script finds those exact words in the official text. Both versions were told to leave it blank if they couldn't give the exact words.
- After a first run, the code changed how nested bullets are printed, because models were copying the bullet mark into quotes. These results are for the current version.
- Every answer is saved in [`eval/`](eval).

</details>

## Install

You need [Node.js](https://nodejs.org) 22.13 or later and [Claude Code](https://claude.com/claude-code).

```bash
git clone https://github.com/rumi7911/cyber-essentials-mcp.git
cd cyber-essentials-mcp
npm ci
npm run build
pwd
```

`pwd` prints the project's full path. Copy it. Then go to the folder where you use Claude Code and add the server from there, with that path in place of `/full/path/to/cyber-essentials-mcp`:

```bash
cd /path/to/your/folder
claude mcp add --scope project cyber-essentials -- node /full/path/to/cyber-essentials-mcp/dist/stdio.js
```

This saves the setting in a `.mcp.json` file there. The path in it only works on your computer, so don't share that file. Start `claude` in that folder and approve the server when it asks. Then try: "Our CRM charges extra for MFA so we left it off. Is that a problem for Cyber Essentials?"

To have it in every folder, use `--scope user` in place of `--scope project`. Other apps that support MCP can run the same `node` command.

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/how-it-works-dark.svg">
    <img src="docs/assets/how-it-works-light.svg" alt="You ask an AI assistant a question. It calls this server, which looks in the NCSC requirements and the IASME marking rules and returns the exact text and its source. The assistant answers with the quote." width="480">
  </picture>
</p>

The three tools:

- **`search_requirements`** finds the passages that match a situation. It gives the exact text, section and page.
- **`read_section`** returns a whole section, such as `E.3` for security updates.
- **`check_automatic_fails`** checks the four marking questions that fail an assessment on their own: MFA for cloud administrators, MFA for cloud users, and 14-day critical updates for systems and for applications.

Three choices worth knowing about:

- **Keyword search, not embeddings.** The document is 26 pages. Keyword search needs no API key and gives the same result every time.
- **The automatic fail check is plain code.** One "no" fails. If a fact is missing it says "incomplete", and it never says you will pass.
- **Two sources, kept apart.** The NCSC document never mentions automatic fails. Those are marking rules set by IASME, which runs the scheme, so they are cited separately.

## What is checked

These run on every push, on GitHub's computers:

- **Every quote.** The text was extracted with one PDF reader and is checked against the official PDF with a different one. Each passage must match word for word on the page given. Changing "14 days" to "30 days" makes it fail.
- **The server.** The tests start the real program and talk to it the way an assistant would.
- **The protocol.** The official [MCP conformance suite](https://github.com/modelcontextprotocol/conformance) runs against it.

| MCP version | Passed | Not applicable | Failed |
| --- | --- | --- | --- |
| 2026-07-28 | 71 | 34 | 0 |
| 2025-11-25 | 34 | 25 | 0 |

The suite is written for a demo server with special test tools, prompts and resources. This server doesn't have those, so some checks can't apply. [`scripts/conformance.py`](scripts/conformance.py) gives the reason for each one and fails on anything it can't explain.

## What it can't do

- It can't tell you that you will pass. Only a Certification Body decides that.
- It knows v3.3 only. When the NCSC publishes a new version, the data has to be rebuilt.
- It is a keyword search, so unusual wording can miss. Searching again with other words usually helps.
- It misses points that only IASME's guidance makes. For example, IASME counts social media accounts as cloud services, but the NCSC document doesn't name them. That is the question Sonnet got wrong.
- Two tables are transcribed by hand and marked `exactQuote: false`. The scope diagram on page 8 is not included.
- 20 questions is a small test, and no Cyber Essentials assessor has reviewed it.

## Find your way around

| Path | What is there |
| --- | --- |
| [`src/server.ts`](src/server.ts) | The three tools. Start here. |
| [`src/search.ts`](src/search.ts) | The search. |
| [`src/fails.ts`](src/fails.ts) | The automatic fail check. |
| [`data/`](data) | The requirements and the marking rules. |
| [`test/`](test) | Quote, search and server tests. |
| [`eval/`](eval) | The 20 questions, every answer and the marking script. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to run the checks and rebuild the data. |

## Licence and source

The code is under the [MIT licence](LICENSE). Built by [Muhammad Sohaib Roomi](https://github.com/rumi7911) with Claude Code.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Source: NCSC, [Cyber Essentials: Requirements for IT Infrastructure v3.3](https://www.ncsc.gov.uk/sites/default/files/2026-11/Cyber-Essentials-Requirements-for-IT-Infrastructure-v3-3.pdf), downloaded 17 December 2026.

This project is not affiliated with or endorsed by the NCSC or IASME.
