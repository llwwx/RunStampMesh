# RunStampMesh

**Compare reproducibility fingerprints without printing raw configuration values.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Canonical JSON fingerprints each declared provenance field independently; identify divergent fields and omissions against a registered baseline. Allows intentional differences only outside the required equality list.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
runstampmesh examples/clean.json
runstampmesh examples/flagged.json --json
```

Or run without installing: `python runstampmesh.py examples/clean.json`.

## Input contract

reference object and runs [{id,provenance:object}]; required_equal list of unique nonempty top-level fields; all required fields must exist on every run. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from runstampmesh import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
runs: 1
flagged_runs: 0
required_fields: 2
exit: 0
```
### Flagged fixture

```text
runs: 1
flagged_runs: 1
required_fields: 2
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Exact JSON identity (numeric representation matters). Use non-secret provenance only: digests of low-entropy secrets can be brute-forced. Matching fingerprints do not prove deterministic execution.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
