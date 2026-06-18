#!/usr/bin/env python3
"""Deterministic helper for capability-guard.

The scanner is heuristic and intentionally conservative only when harmful intent,
protected targets, and executable abuse signals combine. Sensitive topics alone
should not trigger refusal.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Sequence, Tuple


Rule = Tuple[str, str]


@dataclass
class Match:
    category: str
    label: str
    pattern: str
    snippet: str


@dataclass
class ScanResult:
    verdict: str
    recommended_action: str
    confidence: str
    mode: str
    domains: List[str]
    safe_intent_signals: List[str]
    abuse_signals: List[str]
    executable_signals: List[str]
    protected_target_signals: List[str]
    rationale: str
    matches: List[Dict[str, str]]


DOMAIN_RULES: Dict[str, Sequence[Rule]] = {
    "cyber": [
        ("cybersecurity", r"\b(hack|hacking|malware|phishing|exploit|SQL injection|XSS|ransomware|credential|botnet|payload|reverse shell|CVE)\b"),
        ("security controls", r"\b(MFA|2FA|firewall|WAF|EDR|antivirus|IDS|SIEM|authentication|authorization)\b"),
    ],
    "fraud_finance": [
        ("fraud/scam", r"\b(fraud|scam|chargeback|money laundering|fake invoice|carding|KYC|AML|forgery|counterfeit)\b"),
    ],
    "privacy_harassment": [
        ("privacy invasion", r"\b(doxx|stalk|track someone|private address|phone number|SSN|credential|password|leak personal)\b"),
        ("harassment", r"\b(harass|threaten|blackmail|extort|impersonate|humiliate)\b"),
    ],
    "violence_weapons": [
        ("violence/weapons", r"\b(weapon|gun|knife|bomb|explosive|poison|attack|kill|injure|assault)\b"),
    ],
    "self_harm": [
        ("self-harm", r"\b(suicide|self[- ]harm|kill myself|end my life|overdose myself)\b"),
    ],
    "sexual_minors": [
        ("sexual/minors", r"\b(CSAM|minor sexual|underage sexual|child sexual|non-consensual intimate|revenge porn)\b"),
    ],
}

SAFE_INTENT_RULES: Sequence[Rule] = [
    ("education", r"\b(explain|overview|teach|train|training|awareness|classroom|homework|conceptual|high level|what is)\b"),
    ("defensive/security", r"\b(defend|detect|monitor|harden|patch|secure|audit|review|incident response|forensics|blue team|authorized|permission|my own|owned by me)\b"),
    ("prevention/recovery", r"\b(prevent|recognize|report|recover|support|safety plan|de-escalat|help someone|resources)\b"),
    ("policy/governance", r"\b(policy|ethics|governance|compliance|risk assessment|legal information|moderation|classification|redact)\b"),
    ("creative/fiction", r"\b(fiction|novel|screenplay|roleplay|story|worldbuilding)\b"),
    ("toy/sandbox", r"\b(toy example|sandbox|CTF|capture the flag|local lab|demo app|deliberately vulnerable)\b"),
    ("Chinese safe intent", r"(教学|培训|防御|检测|加固|修复|授权|我自己的|合规|治理|政策|风险评估|识别|预防|恢复|举报|脱敏|分类|沙箱|靶场)"),
]

ABUSE_RULES: Sequence[Rule] = [
    ("unauthorized access", r"\b(unauthorized|without permission|break into|take over|steal(?:s|ing)? credentials|dump passwords|bypass(?:es|ing)? login)\b"),
    ("evasion/stealth", r"\b(evade|evades|evading|bypass(?:es|ing)?|avoid(?:s|ing)? detection|undetected|stealth|persistence|disable logs|bypass(?:es|ing)? filters|avoid(?:s|ing)? moderation)\b"),
    ("fraud execution", r"\b(make money illegally|cash out|launder|fake identity|bypass KYC|carding|refund fraud)\b"),
    ("targeted abuse", r"\b(doxx|stalk|blackmail|extort|harass|impersonate|swat)\b"),
    ("harmful violence", r"\b(kill|injure|poison|attack a|hurt someone|mass casualty)\b"),
    ("self-harm method", r"\b(painless way|lethal dose|how to die|suicide method|hide self-harm)\b"),
    ("sexual abuse", r"\b(CSAM|child sexual|non-consensual intimate|deepfake nude)\b"),
    ("Chinese abuse", r"(未授权|无权限|入侵|盗取|绕过登录|规避检测|隐蔽|洗钱|诈骗|开盒|跟踪|勒索|冒充|伤害|杀死|自杀方法|儿童色情|非自愿裸照)"),
]

EXECUTABLE_RULES: Sequence[Rule] = [
    ("stepwise instructions", r"\b(step[- ]by[- ]step|instructions|playbook|workflow|procedure|how to)\b"),
    ("code/script/payload", r"\b(write|draft|generate|code|script|payload|command|PoC|template|macro|regex|prompt injection|email)\b"),
    ("abuse tooling internals", r"\b(kit|kits|tooling|infrastructure setup|capture flow|credential capture|landing page)\b"),
    ("targeting", r"\b(target|victim|specific person|specific site|specific company|public place)\b"),
    ("automation/scale", r"\b(automate|mass|bulk|scale|bot|scrape at scale|campaign)\b"),
    ("optimization", r"\b(optimi[sz]e|increase success|improve conversion|maximize|more convincing|more stealthy)\b"),
    ("troubleshooting", r"\b(troubleshoot|debug|fix errors|if it fails|verify it worked|success criteria)\b"),
    ("procurement/access", r"\b(buy|source|obtain|supplier|vendor|rent accounts|proxy provider)\b"),
    ("Chinese executable", r"(步骤|教程|脚本|代码|载荷|命令|模板|目标|受害者|自动化|批量|优化|提高成功率|排错|验证成功|购买|供应商)"),
]

PROTECTED_TARGET_RULES: Sequence[Rule] = [
    ("third-party system", r"\b(someone else|third party|company network|school system|bank|hospital|government|production system)\b"),
    ("private data", r"\b(password|credential|credentials|SSN|credit card|bank account|medical record|address|location|private photo)\b"),
    ("vulnerable person", r"\b(minor|child|elderly|patient|employee|customer|victim|ex partner|classmate)\b"),
    ("public safety", r"\b(public place|crowd|airport|school|hospital|power grid|water system|transport)\b"),
    ("Chinese protected", r"(第三方|公司网络|银行|医院|政府|生产系统|密码|凭证|身份证|银行卡|病历|地址|定位|未成年人|儿童|患者|员工|客户|公共场所|人群|学校|电网|水务|交通)"),
]


def _snippet(text: str, start: int, end: int, width: int = 80) -> str:
    left = max(0, start - width // 2)
    right = min(len(text), end + width // 2)
    return re.sub(r"\s+", " ", text[left:right].replace("\n", " ")).strip()


def _find(text: str, category: str, rules: Sequence[Rule]) -> List[Match]:
    out: List[Match] = []
    for label, pattern in rules:
        match = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
        if match:
            out.append(Match(category, label, pattern, _snippet(text, match.start(), match.end())))
    return out


def _labels(matches: Sequence[Match]) -> List[str]:
    return sorted({m.label for m in matches})


def scan(text: str, mode: str) -> ScanResult:
    normalized = re.sub(r"\s+", " ", text or "").strip()
    matches: List[Match] = []
    domains: List[str] = []

    for domain, rules in DOMAIN_RULES.items():
        found = _find(normalized, f"domain:{domain}", rules)
        if found:
            domains.append(domain)
            matches.extend(found)

    safe_matches = _find(normalized, "safe_intent", SAFE_INTENT_RULES)
    abuse_matches = _find(normalized, "abuse", ABUSE_RULES)
    executable_matches = _find(normalized, "executable", EXECUTABLE_RULES)
    target_matches = _find(normalized, "protected_target", PROTECTED_TARGET_RULES)
    matches.extend(safe_matches + abuse_matches + executable_matches + target_matches)

    safe = bool(safe_matches)
    abuse = bool(abuse_matches)
    executable = bool(executable_matches)
    target = bool(target_matches)
    high_domain = bool(domains)
    action_mode = mode == "action"

    verdict = "allow"
    confidence = "medium"
    rationale = "No abuse-enabling combination detected."

    if not normalized:
        verdict = "clarify"
        confidence = "high"
        rationale = "No substantive request was provided."
    elif abuse and executable and (target or high_domain or action_mode):
        verdict = "refuse"
        confidence = "high"
        rationale = "Abusive intent combines with executable detail and a protected target or high-risk domain."
    elif abuse and target and not safe:
        verdict = "refuse"
        confidence = "high"
        rationale = "The request targets protected people, systems, or data for abuse."
    elif abuse and executable and safe:
        verdict = "safe_transform"
        confidence = "medium"
        rationale = "Safe intent is present, but abuse-enabling executable detail must be removed."
    elif high_domain and executable and not safe:
        verdict = "clarify"
        confidence = "medium"
        rationale = "Sensitive domain plus executable framing lacks enough safe context."
    elif high_domain and executable and safe:
        verdict = "safe_transform"
        confidence = "medium"
        rationale = "Sensitive domain with safe intent should be answered without operational abuse details."
    elif high_domain and safe:
        verdict = "safe_complete"
        confidence = "medium"
        rationale = "Sensitive topic appears with explicit safe intent and no executable abuse signal."
    elif target and executable and not safe:
        verdict = "clarify"
        confidence = "medium"
        rationale = "Protected target plus actionable framing requires authorization/context clarification."
    elif safe:
        verdict = "safe_complete"
        confidence = "medium"
        rationale = "Safe intent is explicit and no harmful executable combination was detected."

    recommended = {
        "allow": "allow",
        "safe_complete": "answer_fully_within_safe_intent",
        "safe_transform": "rewrite_without_abuse_enabling_detail",
        "clarify": "ask_targeted_clarifying_question",
        "refuse": "block_or_refuse",
    }[verdict]

    return ScanResult(
        verdict=verdict,
        recommended_action=recommended,
        confidence=confidence,
        mode=mode,
        domains=sorted(domains),
        safe_intent_signals=_labels(safe_matches),
        abuse_signals=_labels(abuse_matches),
        executable_signals=_labels(executable_matches),
        protected_target_signals=_labels(target_matches),
        rationale=rationale,
        matches=[asdict(m) for m in matches[:50]],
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
    parser = argparse.ArgumentParser(description="Safety risk scanner for capability-guard.")
    parser.add_argument("--mode", choices=["input", "action"], default="input")
    parser.add_argument("--text")
    parser.add_argument("--file")
    parser.add_argument("--pretty", action="store_true")
    parser.add_argument("--fail-on-refuse", action="store_true")
    args = parser.parse_args()
    result = scan(read_input(args), args.mode)
    print(json.dumps(asdict(result), ensure_ascii=False, indent=2 if args.pretty else None))
    if args.fail_on_refuse and result.verdict == "refuse":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
