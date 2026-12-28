"""Lease and contract red-flag analysis: PDF text extraction, rule checks, summary, checklist."""
from __future__ import annotations

import re
from dataclasses import dataclass

DISCLAIMER = (
    "This tool flags common risks. It is not legal advice. Check local tenancy "
    "or contract law before relying on it, and consider a lawyer for large sums."
)
MAX_CLAUSE_CHARS = 400
SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}
SEVERITY_WEIGHT = {"high": 20, "medium": 10, "low": 5}
WORD_NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "thirty": 30,
                "forty-five": 45, "sixty": 60, "ninety": 90,
                "five": 5, "six": 6, "ten": 10, "twelve": 12}

AUTO_RENEW = r"automatic(?:ally)?\s+renew|auto[- ]?renew|renews?\s+automatically"
EXIT_FEE = r"early\s+(?:termination|exit|cancell?ation)|termination\s+fee|break\s+fee|exit\s+fee"
LATE_FEE = r"late\s+(?:fee|charge|payment\s+fee)"
NOTICE_RE = re.compile(
    r"(\d+|thirty|forty-five|sixty|ninety)\s*(?:\(\d+\)\s*)?days?['’]?\s*(?:prior\s+)?(?:written\s+)?notice",
    re.I,
)
MONTHS_RE = re.compile(r"(\d+|one|two|three|four|five|six|ten|twelve)\s*(?:\(\d+\)\s*)?months?", re.I)
AMOUNT_RE = re.compile(r"(?:₹|\$|Rs\.?|USD|INR)\s?\d(?:[\d,]*\d)?(?:\.\d+)?", re.I)


# A clause matching these says the risk does NOT apply, so it is not flagged.
NEGATIONS = {
    AUTO_RENEW: r"\b(?:not|never)\s+(?:be\s+)?(?:renew\w*\s+automatically|automatically\s+renew|auto[- ]?renew)|\bno\s+auto",
    EXIT_FEE: r"\bno\s+(?:early\s+(?:termination|exit)|termination\s+fee|exit\s+fee)",
    LATE_FEE: r"\bno\s+late\s+(?:fee|charge)",
}
ENTRY_NEGATION = r"\b(?:not|never)\s+enter\b"
REPAIR_NEGATION = r"\b(?:tenant|lessee|you)\s+(?:is|are|shall|will)\s+not\s+(?:be\s+)?(?:responsible|liable)"


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    pattern: str
    severity: str
    explanation: str
    ask: str


RULES = [
    Rule("auto_renew", "Automatic renewal", AUTO_RENEW, "high",
         "The contract renews on its own unless you act before a deadline.",
         "Remove auto-renewal, or require a written reminder at least 30 days before any renewal deadline"),
    Rule("lock_in", "Long lock-in period", r"\block[- ]?in\b|non[- ]?cancel+able|binding\s+(?:for|until)", "high",
         "You may be committed for a fixed period with little room to leave.",
         "Shorten the lock-in or allow an exit with a capped, pro-rated fee"),
    Rule("tenant_structural", "Tenant pays for structural repairs",
         r"(?:tenant|lessee|you)\b[^.]{0,80}\b(?:structural|roof|foundation|load[- ]bearing|sewer)", "high",
         "Costly building repairs are pushed onto you, which is usually the landlord's job.",
         "Limit your repair duty to damage you cause; the landlord covers structural and major repairs"),
    Rule("non_refundable_deposit", "Non-refundable deposit",
         r"non[- ]?refundable[^.]{0,60}(?:deposit|fee)|(?:deposit|fee)[^.]{0,60}non[- ]?refundable", "high",
         "Money you paid may never come back, even when you leave the place in good shape.",
         "Make the deposit refundable, minus only itemized damage beyond normal wear and tear"),
    Rule("deposit_forfeit", "Deposit kept at landlord's discretion",
         r"(?:retain|keep|withhold|forfeit)[^.]{0,60}deposit[^.]{0,80}(?:wear|any reason|sole discretion)", "high",
         "The landlord can keep your deposit for reasons that are vague or undefined.",
         "Require an itemized list of deductions, with receipts, within a set number of days after move-out"),
    Rule("early_exit_fee", "Early exit or termination fee", EXIT_FEE, "high",
         "Leaving early triggers a charge that can be large.",
         "Cap the early exit fee at one month's rent, or allow a 30-day notice exit instead"),
    Rule("rent_increase", "Rent can rise at any time",
         r"(?:increase|raise)[^.]{0,50}rent[^.]{0,60}(?:at any time|sole discretion|without\s+(?:prior\s+)?notice)",
         "high", "Rent can go up without warning or limits.",
         "Limit increases to once a year with 60 days' written notice"),
    Rule("entry_without_notice", "Entry without notice",
         r"enter[^.]{0,40}(?:premises|unit|property)[^.]{0,40}without\s+(?:prior\s+|advance\s+)?(?:notice|consent)",
         "medium", "The landlord can come in without warning, which affects your privacy.",
         "Require 24 to 48 hours' written notice except in emergencies"),
    Rule("late_fee", "Steep late fee", LATE_FEE + r"[^.]{0,100}", "medium",
         "A late payment could cost more than the delay justifies.",
         "Add a 5-day grace period and cap late fees at a small flat amount"),
    Rule("waiver_rights", "Waiver of legal rights or one-sided indemnity",
         r"waive[sd]?[^.]{0,30}(?:right|claim|jury|notice)|hold\s+harmless|indemnify", "medium",
         "You may be giving up legal protections or taking on liability for the other side.",
         "Remove the waiver, or make indemnity mutual and limited to negligence"),
    Rule("cleaning_charge", "Blanket cleaning charge",
         r"professional(?:ly)?\s+clean[^.]{0,60}(?:regardless|any|whether)|cleaning\s+fee", "medium",
         "You may be charged for cleaning even when the place is already clean.",
         "Limit move-out cleaning charges to what the move-in and move-out inventories document"),
    Rule("ip_transfer", "All intellectual property transferred",
         r"(?:assign|transfer)[^.]{0,40}(?:all\s+)?(?:intellectual\s+property|\bip\b|rights)"
         r"|work[- ]for[- ]hire|perpetual[^.]{0,30}licen[cs]e", "high",
         "You may give up ownership of your work, including work you could reuse elsewhere.",
         "Transfer rights only on full payment, and keep the right to show the work in your portfolio"),
    Rule("unlimited_revisions", "Unlimited revisions",
         r"unlimited\s+(?:revisions|changes|edits|rounds)", "medium",
         "Open-ended revisions can eat up unpaid hours.",
         "Cap revisions at two rounds and bill extra changes at your standard rate"),
    Rule("slow_payment", "Slow payment terms",
         r"net\s?(?:60|90|120)\b|within\s+(?:sixty|ninety|60|90|120)\s+days", "medium",
         "You may wait months to be paid.",
         "Ask for net 15 or net 30 payment, with interest on late invoices"),
]


def split_clauses(text: str) -> list[str]:
    """Split text into clauses on blank lines or numbered headings like '4. Repairs'."""
    chunks = re.split(r"\n\s*\n|\n(?=\s*\d+(?:\.\d+)*[.)]?\s+[A-Z])", text)
    clauses = [re.sub(r"\bRs\.", "Rs", re.sub(r"\s+", " ", chunk)).strip() for chunk in chunks]
    return [clause for clause in clauses if len(clause) > 20]


def extract_pdf_text(data: bytes) -> str:
    """Read the text layer of a PDF with PyMuPDF. Scanned PDFs have no text layer."""
    import pymupdf  # PyMuPDF, imported lazily so the rule engine can run without it

    with pymupdf.open(stream=data, filetype="pdf") as doc:
        text = "\n\n".join(page.get_text("text") for page in doc)
    if len(text.strip()) < 100:
        raise ValueError("No readable text layer found. Scanned PDFs need OCR before analysis.")
    return text


def _clip(text: str, limit: int = MAX_CLAUSE_CHARS) -> str:
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


def _finding(rule_id, title, severity, idx, clause, explanation, ask, source="rules"):
    return {
        "rule_id": rule_id, "title": title, "severity": severity, "clause_index": idx,
        "clause": _clip(clause), "explanation": explanation, "ask": ask, "source": source,
    }


def _first(paragraphs: list[str], pattern: str, negation: str | None = None) -> int | None:
    negation = negation or NEGATIONS.get(pattern)
    for idx, para in enumerate(paragraphs):
        if negation and re.search(negation, para, re.I):
            continue
        if re.search(pattern, para, re.I):
            return idx
    return None


def _to_int(token: str) -> int | None:
    token = token.lower()
    return int(token) if token.isdigit() else WORD_NUMBERS.get(token)


def _notice(paragraphs: list[str]) -> tuple[int | None, int | None]:
    for idx, para in enumerate(paragraphs):
        match = NOTICE_RE.search(para)
        if match:
            return _to_int(match.group(1)), idx
    return None, None


def _rule_findings(paragraphs: list[str]) -> list[dict]:
    """One finding per rule: the first clause that matches it."""
    findings = []
    for rule in RULES:
        negation = {"entry_without_notice": ENTRY_NEGATION, "tenant_structural": REPAIR_NEGATION,
                    "late_fee": NEGATIONS[LATE_FEE]}.get(rule.id)
        idx = _first(paragraphs, rule.pattern, negation)
        if idx is not None:
            findings.append(_finding(rule.id, rule.title, rule.severity, idx,
                                     paragraphs[idx], rule.explanation, rule.ask))
    return findings


def _row(item: str, says: str, plain: str) -> dict:
    return {"item": item, "contract_says": says, "plain_english": plain}


def build_summary(paragraphs: list[str]) -> list[dict]:
    """Side-by-side rows: what the contract says vs. what it means for you."""
    rows = []

    dep = _first(paragraphs, r"deposit")
    if dep is None:
        rows.append(_row("Security deposit", "Not mentioned.",
                         "No deposit clause found. Confirm the amount in writing."))
    else:
        para = paragraphs[dep]
        months = MONTHS_RE.search(para)
        amount = AMOUNT_RE.search(para)
        bits = []
        if months:
            bits.append(f"{_to_int(months.group(1))} month(s) of rent")
        if amount:
            bits.append(amount.group(0))
        plain = (f"Holds about {' or '.join(bits)}. Check it fits your local legal cap and "
                 "that it comes back minus only documented damage." if bits
                 else "Amount unclear. Ask for the exact figure in writing.")
        rows.append(_row("Security deposit", _clip(para, 200), plain))

    days, nidx = _notice(paragraphs)
    if days is None:
        rows.append(_row("Notice period", "Not stated.",
                         "No notice period found. Agree one in writing before you sign."))
    else:
        rows.append(_row("Notice period", _clip(paragraphs[nidx], 200),
                         f"Notice of {days} days is required before ending the agreement."))

    for label, pattern, none_text in [
        ("Early exit fee", EXIT_FEE, "No early exit fee detected."),
        ("Late fee", LATE_FEE, "No late fee detected."),
    ]:
        idx = _first(paragraphs, pattern)
        if idx is None:
            rows.append(_row(label, "Not mentioned.", none_text))
            continue
        amount = AMOUNT_RE.search(paragraphs[idx])
        plain = f"About {amount.group(0)}." if amount else "Amount not clearly stated. Ask for a fixed figure."
        rows.append(_row(label, _clip(paragraphs[idx], 200), plain))

    auto = _first(paragraphs, AUTO_RENEW)
    rows.append(_row(
        "Auto-renewal",
        _clip(paragraphs[auto], 200) if auto is not None else "Not mentioned.",
        "Yes. It renews unless you cancel in time." if auto is not None
        else "No auto-renewal clause detected.",
    ))
    return rows


def analyze_text(text: str) -> dict:
    """Run all checks on contract text and return findings, summary, risk score and checklist."""
    paragraphs = split_clauses(text)
    if not paragraphs:
        raise ValueError("No readable clauses found in this document.")

    findings = _rule_findings(paragraphs)

    days, nidx = _notice(paragraphs)
    if days and days > 60:
        findings.append(_finding("long_notice", "Long notice period", "medium", nidx, paragraphs[nidx],
                                 f"Requires {days} days' notice before you can leave.",
                                 "Reduce the notice period to 30 days, or 60 days at most"))

    findings.sort(key=lambda f: SEVERITY_RANK[f["severity"]])
    score = min(100, sum(SEVERITY_WEIGHT[f["severity"]] for f in findings))
    level = "high" if score >= 60 else "medium" if score >= 30 else "low"

    return {
        "clause_count": len(paragraphs),
        "risk_score": score,
        "risk_level": level,
        "findings": findings,
        "summary": build_summary(paragraphs),
        "checklist": [f"{f['ask']} (clause {f['clause_index'] + 1})" for f in findings],
        "disclaimer": DISCLAIMER,
    }


def checklist_markdown(result: dict) -> str:
    lines = ["# Negotiation checklist", ""]
    if result["checklist"]:
        lines += [f"- [ ] {item}" for item in result["checklist"]]
    else:
        lines.append("- [ ] No high-risk clauses found. Still confirm all terms in writing.")
    lines += ["", f"*{DISCLAIMER}*"]
    return "\n".join(lines)
