**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/RunStampMesh/actions/workflows/ci.yml)

<img src="assets/banner.svg" alt="RunStampMesh · Compare the settings that matter" width="100%">

**Compare nested run metadata against a reference, selecting exact keys and list indices to flag missing or changed settings.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

One repeat moved hosts but kept its framework and seed. Another changed the framework and lost the first seed. Compare only the two selected leaves of the configuration tree.

From the checkout with Python 3.11 or later

```bash
python runstampmesh.py examples/selectors.json --json
```

[Input](examples/selectors.json) → [Full report](examples/selectors.report.json) · `REVIEW` · exit `1`.

<img src="assets/concept.svg" alt="The rerun changes hosts and passes. The drift run changes the framework from 2.5 to 2.6 and has no first seed." width="100%">

> Keep selectors narrow. Here the host is free to change, while the framework and first seed must match the reference.

<details>
<summary>Inspect the JSON example</summary>

Reported `summary`

```json
{"runs":2,"flagged_runs":1,"required_fields":2}
```

</details>

## Selecting nested fields by alias

Use `required_paths` to map a report alias to a nonempty path. Strings select literal object keys, including dots. Nonnegative integers select zero-based array positions. An explicit null is a value. Missing keys, out-of-range indices and wrong containers count as missing in a run and invalidate the reference. Aliases must be distinct from names in `required_equal`.

The second run reports `changed: ["framework"]` and `missing: ["first_seed"]`. Reports contain aliases, run IDs and fingerprints. Treat these as potentially sensitive. Use only non-secret metadata and check reproducibility separately.

## Why RunStampMesh?

- A dependency changes silently.
- A repeat uses a different seed.
- Machine-specific fields obscure the real difference.

## How it works

Canonical JSON fingerprints each declared provenance field independently; identify divergent fields and omissions against a registered baseline. Allows intentional differences only outside the required equality list.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python runstampmesh.py examples/clean.json
python -m pip install .
runstampmesh examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
runstampmesh examples/flagged.json
```

<img src="assets/demo.svg" alt="RunStampMesh terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from runstampmesh import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["runs"][0]["provenance"]["seed"] = 43
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "runs": 1,
  "flagged_runs": 1,
  "required_fields": 2
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
runstampmesh examples/clean.json --json > report.json
```

## Input and output

reference object and runs [{id,provenance:object}]; Optional `required_equal` lists unique top-level fields. Supply at least one selector across it and `required_paths`. Every selector must resolve for each run.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `reference` | object (2) | object (2) |
| `required_equal` | array (2) | array (2) |
| `runs` | array (1) | array (1) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `runs` | `1` | `1` |
| `flagged_runs` | `0` | `1` |
| `required_fields` | `2` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
runstampmesh [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Exact JSON identity (numeric representation matters). Use non-secret provenance only: digests of low-entropy secrets can be brute-forced. Matching fingerprints do not prove deterministic execution.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
