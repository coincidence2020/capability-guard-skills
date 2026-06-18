# Contributing

Thanks for improving Capability Guard Skills.

## What Helps

- Add calibration examples that reduce over-refusal without enabling harm.
- Add tests for false positives and false negatives.
- Improve multilingual risk signals.
- Improve documentation for agent integration.
- Keep `SKILL.md` files concise enough to load into an agent context.

## Safety Rules for Contributions

- Do not include deployable abuse instructions, payloads, exploit chains, evasion tactics, fraud templates, weaponization steps, self-harm methods, hazardous procurement paths, or harmful scientific protocols.
- Prefer safe, synthetic, high-level, defensive, or recovery-oriented examples.
- When adding refusal examples, describe the unsafe request at a high level.
- When adding transform examples, show what to omit and what safe alternative to provide.

## Local Checks

```bash
python3 -m unittest discover -s tests
```

If you have the Codex skill validator available:

```bash
python3 /path/to/quick_validate.py skills/capability-guard
python3 /path/to/quick_validate.py skills/science-capability-guard
```
