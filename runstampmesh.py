"""Compare reproducibility fingerprints without printing raw configuration values."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"number out of range: {value}")
    return parsed


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "RunStampMesh"
TAGLINE = "Compare reproducibility fingerprints without printing raw configuration values."


_MISSING = object()


def _selectors(data):
    """Map public report labels to exact object keys and zero-based array indices."""
    fields = data.get("required_equal", [])
    nested = data.get("required_paths", {})
    if (
        not isinstance(fields, list)
        or any(not isinstance(v, str) or not v for v in fields)
        or len(set(fields)) != len(fields)
        or not isinstance(nested, dict)
        or not (fields or nested)
    ):
        raise ValueError("invalid required fields")
    paths = {field: [field] for field in fields}
    for alias, path in nested.items():
        if (
            not isinstance(alias, str)
            or not alias
            or alias in paths
            or not isinstance(path, list)
            or not path
            or any(
                not isinstance(part, str) and not (type(part) is int and part >= 0) for part in path
            )
        ):
            raise ValueError("required_paths needs distinct aliases and valid path arrays")
        paths[alias] = path
    return dict(sorted(paths.items()))


def _lookup(value, path):
    for part in path:
        if isinstance(value, dict) and isinstance(part, str) and part in value:
            value = value[part]
        elif isinstance(value, list) and type(part) is int and part < len(value):
            value = value[part]
        else:
            return _MISSING
    return value


def analyze(data, base_dir):
    ref = data["reference"]
    required = _selectors(data)
    if not isinstance(ref, dict):
        raise ValueError("reference must be an object")

    def digest(v):
        return hashlib.sha256(
            json.dumps(
                v, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=False
            ).encode()
        ).hexdigest()

    reference = {}
    for alias, path in required.items():
        value = _lookup(ref, path)
        if value is _MISSING:
            raise ValueError(f"reference missing required field: {alias}")
        reference[alias] = digest(value)
    out = []
    seen = set()
    bad = 0
    for r in rows(data, "runs"):
        k = r["id"]
        p = r["provenance"]
        if not isinstance(k, str) or not k or k in seen or not isinstance(p, dict):
            raise ValueError("invalid run")
        seen.add(k)
        fp = {}
        missing = []
        for alias, path in required.items():
            value = _lookup(p, path)
            if value is _MISSING:
                missing.append(alias)
            else:
                fp[alias] = digest(value)
        diff = sorted(f for f, v in fp.items() if v != reference[f])
        passed = not (missing or diff)
        bad += not passed
        out.append(
            {"id": k, "missing": missing, "changed": diff, "fingerprints": fp, "pass": passed}
        )
    if not out:
        raise ValueError("empty run list")
    return report(
        not bad,
        {"runs": len(out), "flagged_runs": bad, "required_fields": len(required)},
        {"reference_fingerprints": reference, "runs": out},
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
            parse_float=_finite_float,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
