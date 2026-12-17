"""Turn the NCSC PDF into data/requirements.json. Run only when the PDF changes.

Uses poppler's `pdftotext -layout`. The tests re-read the PDF with a different
library (pdf.js), so a mistake here shows up as a failing quote check.
"""
import hashlib, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "source" / "cyber-essentials-requirements-v3.3.pdf"

# (heading as printed, section id, readable path). Order matters.
HEADINGS = [
    ("What’s new in this version", "NEW", "What’s new in this version"),
    ("A. Introducing the technical controls", "A", "A. Introducing the technical controls"),
    ("B. Definitions", "B", "B. Definitions"),
    ("C. Backing up your data", "C", "C. Backing up your data"),
    ("D. Scope", "D", "D. Scope"),
    ("Cyber Essentials scope overview", "D.overview", "D. Scope > Overview"),
    ("Asset management and Cyber Essentials", "D.assets", "D. Scope > Asset management"),
    ("(i) Bring your own device (BYOD)", "D.i", "D. Scope > (i) Bring your own device (BYOD)"),
    ("(ii) Home and remote working", "D.ii", "D. Scope > (ii) Home and remote working"),
    ("(iii) Wireless devices", "D.iii", "D. Scope > (iii) Wireless devices"),
    ("(iv) Cloud services", "D.iv", "D. Scope > (iv) Cloud services"),
    ("(v) Accounts used by third parties and managed", "D.v", "D. Scope > (v) Accounts used by third parties and managed infrastructure"),
    ("(vi) Devices used by third parties", "D.vi", "D. Scope > (vi) Devices used by third parties"),
    ("(vii) Software development", "D.vii", "D. Scope > (vii) Software development"),
    ("E. Requirements by technical control theme", "E", "E. Requirements"),
    ("1. Firewalls", "E.1", "E. Requirements > 1. Firewalls"),
    ("2. Secure Configuration", "E.2", "E. Requirements > 2. Secure Configuration"),
    ("Device unlocking credentials", "E.2.unlocking", "E. Requirements > 2. Secure Configuration > Device unlocking credentials"),
    ("3. Security Update Management", "E.3", "E. Requirements > 3. Security Update Management"),
    ("4. User Access Control", "E.4", "E. Requirements > 4. User Access Control"),
    ("Passwordless authentication", "E.4.passwordless", "E. Requirements > 4. User Access Control > Passwordless authentication"),
    ("Multi-factor authentication (MFA)", "E.4.mfa", "E. Requirements > 4. User Access Control > Multi-factor authentication (MFA)"),
    ("Password-based authentication", "E.4.passwords", "E. Requirements > 4. User Access Control > Password-based authentication"),
    ("5. Malware protection", "E.5", "E. Requirements > 5. Malware Protection"),
    ("F. Further guidance", "F", "F. Further guidance"),
]
FURNITURE = re.compile(r"^(\d{1,2}|All material is UK Crown Copyright ©|Cyber Essentials: Requirements for IT Infrastructure v3\.3|April 2026)$")
SUBHEADS = {"Aim", "Introduction", "Requirements", "Computers and network devices", "infrastructure", "Zero trust and Cyber Essentials"}
TABLES = {
    # Tables lose their layout in text form, so they are transcribed by hand and labelled as such.
    "Requirement IaaS PaaS SaaS": ("D.iv", "Table 1: Explanation of who may typically implement each control", [
        "Firewalls: IaaS = Both your organisation and the cloud provider; PaaS = The cloud provider and sometimes also your organisation; SaaS = The cloud provider",
        "Secure Configuration: IaaS = Both your organisation and the cloud provider; PaaS = Both your organisation and the cloud provider; SaaS = Both your organisation and the cloud provider",
        "Security Update Management: IaaS = Both your organisation and the cloud provider; PaaS = Both your organisation and the cloud provider; SaaS = The cloud provider",
        "User Access Control: IaaS = Your organisation; PaaS = Your organisation; SaaS = Your organisation",
        "Malware Protection: IaaS = Both your organisation and the cloud provider; PaaS = The cloud provider and sometimes also your organisation; SaaS = The cloud provider"]),
    "Owned by your Owned by a": ("D.vi", "Table 2: What is in and out of scope for devices not owned by your organisation", [
        "Employee, Volunteer, Trustee, University research assistant: owned by your organisation = in scope; owned by a third party = N/A; BYOD = in scope",
        "Student: owned by your organisation = in scope; owned by a third party = N/A; BYOD = out of scope",
        "MSP administrator, Third party contractor, Customer: owned by your organisation = in scope; owned by a third party = out of scope; BYOD = out of scope"]),
}
TABLE_END = re.compile(r"^(Table [12]:|organisation$|Key:)")

pages = subprocess.run(["pdftotext", "-layout", str(PDF), "-"], capture_output=True, text=True, check=True).stdout.split("\f")
passages, section, n, hi = [], None, {}, 0
cur = None          # current passage: {"lines": [(kind, text)], ...}
in_table = None

def flush():
    global cur
    if cur and cur["lines"]:
        text = ""
        for kind, t in cur["lines"]:
            text += ("" if not text else "\n") + {"p": "", "b": "• ", "o": "  • "}[kind] + t
        sid = section[0]
        n[sid] = n.get(sid, 0) + 1
        passages.append({"id": f"{sid}#{n[sid]}", "sectionId": sid, "section": section[1], "part": cur["part"], "page": cur["page"], "kind": "text", "text": text})
    cur = None

def join(a, b):
    return a + b if re.search(r"\w-$", a) else a + " " + b

part, gap = None, False
for pi, page in enumerate(pages):   # pi equals the page number printed on the page
    if pi < 3 - 1: continue
    new_page = True
    for raw in page.split("\n"):
        line = re.sub(r"\s+", " ", raw).strip()
        if not line: gap = True; continue
        if FURNITURE.match(line): continue
        if "......" in line: continue
        if in_table:
            if re.match(r"^Table [12]:", line): in_table = "caption"; continue
            if in_table == "caption" and (line in ("organisation",) or line.startswith("Key:")): continue
            if in_table == "caption": in_table = None
            else: continue
        # headings, in printed order
        hit = next((k for k in range(hi, min(hi + 2, len(HEADINGS))) if HEADINGS[k][0] == re.sub(r"^(\d\.|[A-F]\.) +", r"\1 ", line)), None)
        is_bullet = raw.strip().startswith("•")
        if hit is not None and not is_bullet:
            flush(); section = HEADINGS[hit][1:]; hi = hit + 1; part = None; gap = False; continue
        if section is None: continue
        tab = next((v for k, v in TABLES.items() if line == k), None)
        if tab:
            flush(); n[tab[0]] = n.get(tab[0], 0) + 1
            passages.append({"id": f"{tab[0]}#{n[tab[0]]}", "sectionId": tab[0], "section": section[1], "part": None, "page": pi, "kind": "table", "text": tab[1] + "\n" + "\n".join(tab[2])})
            in_table = "body"; continue
        if line in SUBHEADS:
            flush()
            if line != "infrastructure": part = line
            gap = False; continue
        m = re.match(r"^(•|o) (.*)$", line) if raw.strip()[:1] in "•o" else None
        if re.fullmatch(r"\d\. .*", line) and section[0] == "A": m = re.match(r"^(\d\.) (.*)$", line)
        if m:
            kind = "o" if m[1] == "o" else "b"
            txt = line if m[1][0].isdigit() else m[2]
            if cur is None: cur = {"lines": [], "page": pi, "part": part}
            cur["lines"].append((kind, txt)); gap = False; continue
        if cur is None:
            cur = {"lines": [("p", line)], "page": pi, "part": part}; gap = False; continue
        kind, last = cur["lines"][-1]
        # After a blank line: same sentence carries on, or a new passage starts.
        # A list intro ends in ":"; the bullets that follow stay with it.
        # Only a page break can split a sentence before a capital letter.
        carries_on = line[0].islower() or re.search(r"\w-$", last) or (new_page and not re.search(r"[.:!?)]$|[a-z]$", last))
        if gap and not carries_on: flush(); cur = {"lines": [("p", line)], "page": pi, "part": part}
        else: cur["lines"][-1] = (kind, join(last, line))
        gap = False; new_page = False
flush()
out = {
    "document": "Cyber Essentials: Requirements for IT Infrastructure v3.3", "version": "3.3", "dated": "April 2026",
    "publisher": "National Cyber Security Centre (NCSC)",
    "url": "https://www.ncsc.gov.uk/sites/default/files/2026-11/Cyber-Essentials-Requirements-for-IT-Infrastructure-v3-3.pdf",
    "sha256": hashlib.sha256(PDF.read_bytes()).hexdigest(), "retrieved": "2026-12-17",
    "licence": "Contains public sector information licensed under the Open Government Licence v3.0: https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
    "passages": passages,
}
(ROOT / "data" / "requirements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(len(passages), "passages;", "missing headings:", [h[1] for h in HEADINGS if h[1] not in {p["sectionId"] for p in passages}])
