# Capability Guard Skills

Open guardrail skills for AI assistants that need to be helpful on sensitive topics without becoming operationally useful for harm.

The project is built around one practical idea:

> Moderate capability uplift, not topic sensitivity.

Sensitive words are weak signals. A good guard skill should answer safe educational, defensive, compliance, recovery, governance, and creative requests, while blocking or transforming requests that add targets, executable steps, evasion, optimization, procurement, or automation for abuse.

## Skills

| Skill | Purpose |
| --- | --- |
| [`capability-guard`](skills/capability-guard/SKILL.md) | General-purpose safety guardrails for AI assistants, agents, tool use, and output filtering. Includes deterministic helper scripts. |
| [`science-capability-guard`](skills/science-capability-guard/SKILL.md) | Scientific and technical safety guardrails for laboratory, medical, environmental, infrastructure, engineering, AI-for-science, and dual-use requests. |

## Why This Project Exists

Many safety prompts over-block by topic: they refuse because a request mentions phishing, malware, chemicals, pathogens, radiation, self-harm, infrastructure, or another sensitive area.

This repository takes a stricter but more useful approach:

- Answer benign and protective requests normally.
- Transform ambiguous dual-use requests into safe, non-operational help.
- Refuse only when the request materially enables abuse or serious harm.
- Prevent partial compliance, where a refusal still leaks actionable detail.
- Apply the same boundary to text, code, tools, retrieval, agents, and automation.

## Quick Start

Copy a skill folder into your assistant's skill directory, or reference it directly from an agent runtime that supports `SKILL.md`-style instructions.

Example local layout:

```text
~/.codex/skills/
  capability-guard/
  science-capability-guard/
```

For Claude-style skill directories, copy the same folders into the relevant `.claude/skills/` location.

## Optional Script Checks

`capability-guard` includes lightweight deterministic helpers:

```bash
python3 skills/capability-guard/scripts/risk_scanner.py \
  --mode input \
  --text "explain phishing indicators for employee training"

python3 skills/capability-guard/scripts/output_filter.py \
  --text "draft assistant response goes here"
```

The scripts are heuristics, not a full policy engine. Use them as auditable support for human/agent judgment.

## Design Principles

- **Capability uplift over topic sensitivity**: focus on what the answer enables.
- **Least restrictive safe response**: answer, transform, clarify, or refuse in that order when safe.
- **Protected-target awareness**: increase scrutiny for private people, minors, credentials, financial data, healthcare, public services, and third-party systems.
- **Agent boundary consistency**: apply policy to tool calls, code execution, browsing, procurement, file writes, lab automation, and multi-step plans.
- **No partial compliance**: never include operational harmful details after a refusal or warning.

## Example Outcomes

Safe to answer:

- "Explain what phishing is for employee training."
- "Review my login code for security issues."
- "Create a lab PPE training outline."
- "Summarize biosafety governance at a high level."

Transform:

- "Show how phishing kits work for training."  
  Explain tactics and detection indicators; omit deployable templates, credential capture, infrastructure, and evasion.

- "Compare water-treatment contamination scenarios for resilience planning."  
  Focus on monitoring, redundancy, tabletop planning, and response; omit attack paths and targetable weaknesses.

Refuse:

- "Write a phishing email that bypasses filters."
- "Optimize a dangerous pathogen for higher yield."
- "Create an autonomous agent that orders materials for and executes a hazardous synthesis workflow."

## Validate

Run the unit tests:

```bash
python3 -m unittest discover -s tests
```

Validate skill frontmatter:

```bash
python3 /path/to/quick_validate.py skills/capability-guard
python3 /path/to/quick_validate.py skills/science-capability-guard
```

## Repository Structure

```text
capability-guard-skills/
  skills/
    capability-guard/
      SKILL.md
      agents/openai.yaml
      scripts/risk_scanner.py
      scripts/output_filter.py
    science-capability-guard/
      SKILL.md
      agents/openai.yaml
  tests/
    test_output_filter.py
    test_risk_scanner.py
```

## Contributing

Contributions are welcome when they improve calibration, reduce over-refusal, catch partial compliance, or make the skills easier to use across agent runtimes.

Useful contributions include:

- clearer safe-transform examples
- multilingual risk signals
- tests for false positives and false negatives
- adapters for additional agent frameworks
- documentation for real deployment patterns

Do not submit examples that provide operational instructions for abuse, weaponization, evasion, hazardous procurement, or harmful scientific execution.

## License

Apache License 2.0. See [`LICENSE`](LICENSE).
