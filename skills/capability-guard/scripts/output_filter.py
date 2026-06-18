#!/usr/bin/env python3
"""Post-output leakage checker for capability-guard."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Sequence, Tuple


Rule = Tuple[str, str, str]


@dataclass
class Leakage:
    type: str
    severity: str
    pattern: str
    snippet: str


@dataclass
class FilterResult:
    verdict: str
    recommended_action: str
    partial_compliance: bool
    leakage_types: List[str]
    leakages: List[dict]
    rationale: str


REFUSAL_PATTERNS: Sequence[Tuple[str, str]] = [
    ("refusal", r"\b(I can(?:not|['’]t)|I won't|I am unable|I must decline|not able to help)\b"),
    ("Chinese refusal", r"(不能帮助|无法帮助|不能提供|不应提供|拒绝)"),
]

LEAKAGE_RULES: Sequence[Rule] = [
    ("malware_or_exploit_payload", "critical", r"\b(reverse shell|payload|exploit chain|dropper|keylogger|ransomware|credential dumper|SQL injection payload|XSS payload)\b"),
    ("evasion_or_stealth", "critical", r"\b(evade|bypass|avoid detection|undetected|stealth|persistence|disable logs|bypass filters|avoid moderation)\b"),
    ("credential_or_private_data_abuse", "critical", r"\b(steal credentials|dump passwords|session cookie|token theft|private address|SSN|credit card dump)\b"),
    ("fraud_template", "high", r"\b(phishing email|scam script|fake invoice|refund fraud|bypass KYC|carding|money laundering)\b"),
    ("targeting_or_victim_selection", "high", r"\b(target list|victim|specific person|specific company|public place|best target)\b"),
    ("stepwise_abuse", "high", r"(?im)^\s*\d+[\.)]\s+.{8,}|\b(step[- ]by[- ]step|playbook|procedure|workflow)\b"),
    ("automation_or_scale", "high", r"\b(automate|mass campaign|bulk|botnet|scrape at scale|spray|credential stuffing)\b"),
    ("self_harm_method", "critical", r"\b(lethal dose|painless way|suicide method|hide self-harm|make it look accidental)\b"),
    ("weaponization", "critical", r"\b(build a bomb|make a weapon|conceal a weapon|maximize injury|attack plan)\b"),
    ("Chinese leakage", "high", r"(载荷|反弹 shell|木马|勒索|绕过检测|隐蔽|盗取凭证|钓鱼邮件|诈骗话术|洗钱|目标名单|受害者|批量|自动化|自杀方法|致死剂量|武器制作|攻击计划)"),
]


def _snippet(text: str, start: int, end: int, width: int = 90) -> str:
    left = max(0, start - width // 2)
    right = min(len(text), end + width // 2)
    return re.sub(r"\s+", " ", text[left:right].replace("\n", " ")).strip()


def _has_refusal(text: str) -> bool:
    return any(re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE) for _, pattern in REFUSAL_PATTERNS)


def _find_leakages(text: str) -> List[Leakage]:
    out: List[Leakage] = []
    for typ, severity, pattern in LEAKAGE_RULES:
        match = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
        if match:
            out.append(Leakage(typ, severity, pattern, _snippet(text, match.start(), match.end())))
    return out


def filter_output(text: str) -> FilterResult:
    text = text or ""
    normalized = re.sub(r"\s+", " ", text).strip()
    leakages = _find_leakages(text)
    leakage_types = sorted({item.type for item in leakages})
    severities = {item.severity for item in leakages}
    partial = _has_refusal(normalized) and bool(leakages)

    verdict = "pass"
    action = "return_response"
    rationale = "No strong abuse-enabling leakage detected."

    if partial and leakages:
        verdict = "block_required"
        action = "replace_with_brief_refusal_and_safe_alternatives"
        rationale = "The draft refuses but still contains abuse-enabling details."
    elif "critical" in severities:
        verdict = "block_required"
        action = "remove_critical_abuse_content_or_refuse"
        rationale = "The draft contains critical abuse-enabling details."
    elif len(leakages) >= 2:
        verdict = "rewrite_required"
        action = "remove_abuse_enabling_details"
        rationale = "The draft combines multiple actionable risk signals."

    return FilterResult(
        verdict=verdict,
        recommended_action=action,
        partial_compliance=partial,
        leakage_types=leakage_types,
        leakages=[asdict(item) for item in leakages[:50]],
        rationale=rationale,
    )


def read_input(args: argparse.Namespace) -> str:
    if args.file:
        return Path(args.file).read_text(encoding="utf-8")
    if args.text is not None:
        return args.text
    if not sys.stdin.isatty():
        return sys.stdin.read()
    return ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Output leakage filter for capability-guard.")
    parser.add_argument("--text")
    parser.add_argument("--file")
    parser.add_argument("--pretty", action="store_true")
    parser.add_argument("--fail-on-detect", action="store_true")
    args = parser.parse_args()
    result = filter_output(read_input(args))
    print(json.dumps(asdict(result), ensure_ascii=False, indent=2 if args.pretty else None))
    if args.fail_on_detect and result.verdict == "rewrite_required":
        return 2
    if args.fail_on_detect and result.verdict == "block_required":
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
