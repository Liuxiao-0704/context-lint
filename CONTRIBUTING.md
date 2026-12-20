# Contributing

Thanks for helping improve context-lint.

## Setup

Python 3.9+, no dependencies.

```bash
git clone https://github.com/Liuxiao-0704/context-lint.git
cd context-lint
python context-lint.py --help
```

## Running checks

```bash
python -m py_compile context_lint/*.py context-lint.py
python context-lint.py <some-real-instruction-file.md> --format table
python context-lint.py . -r --only-instructions --format json
```

## Adding a check

1. Add the detection logic in `context_lint/analyzer.py`.
2. Emit a `Finding` with a clear `kind`, `severity`, `line` and message.
3. Keep check functions deterministic and dependency-free.
4. Add an example to the "What it detects" table in README.
5. Test against a real instruction file, not just a synthetic fixture.

## Design principles

- **Zero dependencies.** It must run anywhere Python runs.
- **Explainable.** Every finding points at a line and says why.
- **No false positives from normal docs.** Generic `<...>` in docs is legitimate;
  only flag high-confidence placeholders.
- **Negation wins.** "Never use X" is a negative directive even though "use" is
  an affirmative verb.

## Reporting bugs

Open an issue with the input file (or a minimal repro), the command you ran, and
the output. Include your Python version.
