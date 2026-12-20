# context-lint

> Lint the instruction files you feed to AI agents. Catch token bloat, duplicate
> rules, contradictory directives and leftover placeholders — before they silently
> eat your context window and confuse your agent.

`CLAUDE.md`, `AGENTS.md`, `SKILL.md`, `.cursorrules`, `copilot-instructions.md` —
we write these files to steer coding agents, then never check them. Over time they
accumulate contradictions ("always use X" next to "never use X"), near-duplicate
rules, hedging language that weakens compliance, and template placeholders that
shipped by accident. Every wasted token is paid on **every** agent call.

`context-lint` is a zero-dependency CLI that scans those files and tells you what
to fix. Runs on Python 3.9+ with the standard library only.

## Why

- **Token budget is real money.** An agent that loads a 4,000-token instruction
  file pays for it on every single turn. Trimming it to 1,500 tokens compounds.
- **Contradictions are worse than bloat.** Two opposing rules make the agent
  guess. That produces inconsistent output that's hard to debug.
- **Duplicates dilute attention.** Repeated rules consume context without adding
  signal.
- **Placeholders are embarrassing.** `TODO`, `{{YOUR_NAME}}`, `<path>` left in a
  shipped prompt looks careless and can break templating.

## Install

No install needed. Clone and run:

```bash
git clone https://github.com/Liuxiao-0704/context-lint.git
cd context-lint
python context-lint.py --help
```

Or as a module:

```bash
python -m context_lint --help
```

Requires Python 3.9+. No pip packages.

## Usage

```bash
# Scan specific files
python context-lint.py AGENTS.md CLAUDE.md

# Scan a whole directory (top level)
python context-lint.py ./docs --format table

# Recurse + only check known instruction filenames
python context-lint.py . -r --only-instructions

# Enforce a per-file token budget (exit 1 if exceeded) — great in CI
python context-lint.py . -r --budget 2000 --strict

# Machine-readable output for pipelines
python context-lint.py AGENTS.md --format json
python context-lint.py AGENTS.md --format md > report.md
```

### Options

| Flag | Meaning |
|------|---------|
| `-r, --recursive` | Recurse into subdirectories |
| `--only-instructions` | Only check known instruction filenames |
| `--budget N` | Flag files estimated above N tokens |
| `-f, --format` | `table` (default), `json`, or `md` |
| `--strict` | Exit code 1 if any error-level finding exists |
| `-v, --version` | Print version |

## What it detects

| Check | Severity | Description |
|-------|----------|-------------|
| `contradiction` | error | One rule says always/must, another says never/don't about the same subject |
| `placeholder` | error | Leftover `TODO`, `{{...}}`, `【待填】`, `<your_name>` templates |
| `over_budget` | error | Estimated tokens exceed `--budget` |
| `duplicate_rule` | warning | Two rules are identical or highly similar |
| `weak_language` | warning | Hedging ("try to", "maybe", "尽量", "可能") that weakens an instruction |

Each file gets a **score out of 100** (start at 100, deduct per finding). Errors
cost more than warnings.

## Real measurement

Run against instruction files already on the author's machine (Python 3.15,
2026-12-20). Token counts are heuristic estimates — see *How tokens are estimated*.

```
$ python context-lint.py <caveman>/SKILL.md <artifact-delivery>/SKILL.md <humanizer>/SKILL.md

caveman/SKILL.md
  89 lines | 4678 chars | ~1291 tokens | 27 rules | score 100/100
  OK - no issues found
artifact-delivery/SKILL.md
  41 lines | 1760 chars | ~1108 tokens | 23 rules | score 94/100
  [!] L11 weak_language: hedging word "尽量" weakens the instruction
humanizer/SKILL.md
  436 lines | 17825 chars | ~4431 tokens | 56 rules | score 88/100
  [!] L243 duplicate_rule: near-duplicate of line 240
  [!] L372 weak_language: hedging word "possibly" weakens the instruction

TOTAL: 3 files, 0 error, 3 warning
```

It found a genuine near-duplicate rule and two hedging words in a real,
widely-used skill file — the kind of drift that's invisible until a tool points
at it.

## How tokens are estimated

Exact tokenization depends on the model's tokenizer. To stay dependency-free,
`context-lint` uses a documented heuristic:

- CJK character ≈ 1.0 token
- ASCII word ≈ 1.3 tokens
- number ≈ 0.7 tokens
- other punctuation / whitespace ≈ 0.3 tokens

These are **relative estimates for comparison**, not billing figures. The goal is
to spot files that are 3–5× larger than their peers, not to predict an invoice.

## Output formats

- `table` — human-readable terminal report with a 10-block score bar
- `json` — `{ tool, summary, files: [{ path, metrics, findings }] }` for CI/scripts
- `md` — Markdown table + per-file findings, ready to commit as a report

## Roadmap

- [ ] `--lang en` for English-language findings
- [ ] Configurable similarity thresholds via `.contextlintrc`
- [ ] Suggestion mode: propose concrete rewrites for flagged rules
- [ ] GitHub Action wrapper
- [ ] Real tokenizer mode (optional `tiktoken` extra)

## Contributing

Bug reports and PRs welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — see [LICENSE](LICENSE).

## Support

If this tool saves you tokens, you can support development via GitHub Sponsors
on the repo page. Sponsorship funds maintenance and the roadmap items above.
