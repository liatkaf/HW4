"""Run paired retrieval experiments and account for verified Codex JSONL usage."""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import tempfile

CONDITIONS = ("direct", "graph")
SOURCES = {
    ("combined", "direct"): ("countries.xlsx", "nobel.xlsx"),
    ("combined", "graph"): ("kg-a.json", "kg-b.json"),
    ("countries", "direct"): ("countries.xlsx",),
    ("countries", "graph"): ("kg-a.json",),
    ("nobel", "direct"): ("nobel.xlsx",),
    ("nobel", "graph"): ("kg-b.json",),
}
METRICS = (
    "input_tokens", "cached_input_tokens", "output_tokens",
    "total_tokens", "total_excluding_cached_input",
)
MAX_OUTPUT = 4 * 1024 * 1024
ACCOUNTING_BOUNDARY = "retrieval-codex-per-turn-exclusive-v1"
CONSTRUCTION_BOUNDARY = "one-time-construction-only"
ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exact_keys(value, required, optional=()):
    return isinstance(value, dict) and set(required) <= value.keys() <= set(required) | set(optional)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def statistics_by_condition(rows):
    result = {}
    for condition in CONDITIONS:
        records = [r for r in rows if r["condition"] == condition]
        require(records, f"No valid {condition} observations")
        result[condition] = {"repetitions": len(records)}
        for metric in METRICS:
            values = [r[metric] for r in records]
            result[condition][metric] = {
                "mean": statistics.mean(values),
                "sample_stddev": statistics.stdev(values) if len(values) > 1 else None,
                "min": min(values),
                "max": max(values),
            }
    return result


def summarize_preliminary(path):
    records = read_json(path)["runs"]
    seen = set()
    rows = []
    for record in records:
        key = (record["condition"], record["run"])
        require(key[0] in CONDITIONS and key not in seen, "Invalid or duplicate trial")
        require(record["exact_checks"] and all(check is True for check in record["exact_checks"]), "Inexact trial")
        seen.add(key)
        usage = validate_usage(record)
        require(record["total_tokens"] == usage["total_tokens"], "Stored total differs")
        rows.append({"condition": key[0], **usage})
    return compare_statistics(statistics_by_condition(rows))


def compare_statistics(stats):
    result = {"statistics": stats}
    for key in ("total_tokens", "total_excluding_cached_input"):
        direct = stats["direct"][key]["mean"]
        graph = stats["graph"][key]["mean"]
        saving = direct - graph
        result[key] = {"saving": saving, "percentage": 100 * saving / direct if direct else None}
    return result


def token_number(value):
    return type(value) is int and value >= 0


def validate_usage(usage):
    require(isinstance(usage, dict), "Missing usage object")
    required = METRICS[:3]
    optional = ("reasoning_output_tokens", "cache_write_input_tokens")
    require(all(token_number(usage.get(key)) for key in required), "Invalid required token counts")
    require(all(key not in usage or token_number(usage[key]) for key in optional), "Invalid optional token counts")
    result = {key: usage.get(key) for key in (*required, *optional)}
    require(result["cached_input_tokens"] <= result["input_tokens"], "Cached input exceeds input")
    require((result["reasoning_output_tokens"] or 0) <= result["output_tokens"], "Reasoning exceeds output")
    result["total_tokens"] = result["input_tokens"] + result["output_tokens"]
    result["total_excluding_cached_input"] = result["total_tokens"] - result["cached_input_tokens"]
    return result


def parse_codex_events(events):
    require(isinstance(events, list) and all(isinstance(event, dict) for event in events), "Malformed JSONL events")
    types = [event.get("type") for event in events]
    require(types.count("thread.started") == types.count("turn.started") == types.count("turn.completed") == 1
            and types.index("thread.started") < types.index("turn.started") < types.index("turn.completed"),
            "Expected one fresh completed Codex turn")
    require(not {"turn.failed", "error"}.intersection(types), "Unsuccessful Codex turn")
    starts = [e["thread_id"] for e in events if e.get("type") == "thread.started" and "thread_id" in e]
    finishes = [e["usage"] for e in events if e.get("type") == "turn.completed" and "usage" in e]
    require(len(starts) == len(finishes) == 1 and isinstance(starts[0], str) and bool(starts[0]),
            "Missing Codex session ID or usage")
    return starts[0], validate_usage(finishes[0])


def account_invocations(invocations, model):
    require(isinstance(invocations, list) and bool(invocations), "Missing invocation ledger")
    scopes = {}
    sessions = set()
    for entry in invocations:
        require(exact_keys(entry, ("invocation_id", "parent_id", "provider", "model", "scope"),
                           ("events", "reported_usage")), "Malformed invocation")
        invocation, parent = entry["invocation_id"], entry["parent_id"]
        require(isinstance(invocation, str) and ID.fullmatch(invocation)
                and invocation not in scopes and invocation != parent, "Invalid invocation ID")
        require(parent is None or isinstance(parent, str) and ID.fullmatch(parent), "Invalid parent ID")
        provider = entry["provider"]
        require(isinstance(entry["model"], str) and bool(entry["model"]), "Missing invocation model")
        usage = None
        if provider == "codex":
            require(entry["model"] == model and entry["scope"] == "exclusive_turn"
                    and "reported_usage" not in entry, "Incompatible Codex scope or model")
            session, usage = parse_codex_events(entry.get("events"))
            require(session not in sessions, "Duplicate Codex session")
            sessions.add(session)
        else:
            require(provider == "claude" and entry["scope"] == "separate_provider" and "events" not in entry,
                    "Unsupported provider accounting")
            if "reported_usage" in entry:
                usage = validate_usage(entry["reported_usage"])
        scopes[invocation] = {
            "invocation_id": invocation, "parent_id": parent, "provider": provider,
            "model": entry["model"], "scope": entry["scope"], "usage": usage,
        }
    require(sum(v["parent_id"] is None for v in scopes.values()) == 1, "Expected one root invocation")
    for invocation in scopes:
        remaining = set()
        current = invocation
        while current is not None:
            require(current in scopes and current not in remaining, "Invalid invocation ancestry")
            remaining.add(current)
            current = scopes[current]["parent_id"]
    codex = [v["usage"] for v in scopes.values() if v["provider"] == "codex"]
    foreign = [v for v in scopes.values() if v["provider"] != "codex"]
    return ({
        metric: sum(usage[metric] for usage in codex) if all(usage[metric] is not None for usage in codex) else None
        for metric in codex[0]
    } if codex else None), list(scopes.values()), not foreign, sessions


def break_even(spec):
    if not exact_keys(spec, ("direct", "graph", "retrieval_scope", "construction")):
        return {"status": "invalid_measurement_input"}
    direct, graph = spec["direct"], spec["graph"]
    construction = spec["construction"]
    if any(type(v) not in (int, float) or not Decimal(str(v)).is_finite() or v < 0 for v in (direct, graph)):
        return {"status": "invalid_measurement_input"}
    if construction is not None and (not exact_keys(construction, ("tokens", "scope")) or not token_number(construction["tokens"])):
        return {"status": "invalid_measurement_input"}
    scope_keys = ("provider", "model", "token_metric", "boundary")
    scope = spec["retrieval_scope"]
    build_scope = construction["scope"] if construction is not None else None
    supplied_scopes = (scope,) if construction is None else (scope, build_scope)
    if any(not exact_keys(value, scope_keys)
           or any(not isinstance(entry, str) or not entry.strip() for entry in value.values())
           for value in supplied_scopes):
        return {"status": "invalid_measurement_input"}
    saving = Decimal(str(direct)) - Decimal(str(graph))
    if scope["token_metric"] != "total_tokens" or scope["boundary"] != ACCOUNTING_BOUNDARY:
        return {"status": "incompatible_measurement_scopes", "saving": float(saving)}
    if saving <= 0:
        return {"status": "no_positive_token_saving", "saving": float(saving)}
    if construction is None:
        return {"status": "missing_construction_cost", "saving": float(saving)}
    shared = ("provider", "model", "token_metric")
    if (any(scope[k] != build_scope[k] for k in shared)
            or build_scope["boundary"] != CONSTRUCTION_BOUNDARY):
        return {"status": "incompatible_measurement_scopes", "saving": float(saving)}
    threshold = int((Decimal(construction["tokens"]) / saving).to_integral_value(rounding=ROUND_CEILING))
    return {"status": "valid_finite_break_even", "saving": float(saving), "query_count": threshold}


def assess(answer, reference):
    """Compare exact ordered results, types, and required provenance fields."""
    require(isinstance(reference, list) and bool(reference), "Missing accuracy reference")
    if not isinstance(answer, list):
        return {"passed": False, "expected": len(reference), "matched": 0, "received": 0}
    matched = 0
    for actual, expected in zip(answer, reference):
        if exact_keys(actual, expected.keys()) and json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True):
            matched += 1
    return {"passed": matched == len(answer) == len(reference), "expected": len(reference),
            "matched": matched, "received": len(answer)}


def validate_plan(plan, base, fixture):
    required = ("version", "scope", "question", "output_requirements", "model", "reasoning",
                "repetitions", "timeout_seconds", "reference", "conditions")
    require(exact_keys(plan, required) and plan["version"] == "1.0", "Unsupported experiment plan")
    scope = plan["scope"]
    require(scope in {"combined", "countries", "nobel"}, "Invalid study scope")
    require(all(isinstance(plan[key], str) and bool(plan[key].strip())
                for key in ("question", "output_requirements", "model", "reasoning", "reference")), "Missing study parameters")
    require(type(plan["repetitions"]) is int and 1 <= plan["repetitions"] <= 100, "Invalid number of repetitions")
    require(type(plan["timeout_seconds"]) is int and 1 <= plan["timeout_seconds"] <= 600, "Invalid timeout")
    require(exact_keys(plan["conditions"], CONDITIONS), "Both conditions are required")
    reference = read_json(base / plan["reference"])
    require(isinstance(reference, list) and bool(reference) and all(isinstance(item, dict)
            and bool(item.get("provenance")) for item in reference), "Expected reference records with explicit provenance")
    prepared = {}
    for condition in CONDITIONS:
        config = plan["conditions"][condition]
        require(exact_keys(config, ("command", "sources")), "Malformed condition")
        command = config["command"]
        require(isinstance(command, list) and bool(command) and all(isinstance(arg, str) and bool(arg) for arg in command),
                "Runner command must be an argument array")
        config_paths = config["sources"]
        require(exact_keys(config_paths, SOURCES[(scope, condition)]), "Condition source set differs")
        sources = {}
        for name, descriptor in config_paths.items():
            require(exact_keys(descriptor, ("path", "sha256", "validation"))
                    and all(isinstance(value, str) for value in descriptor.values()), "Malformed source descriptor")
            path = (base / descriptor["path"]).resolve()
            require(path.is_file() and path.suffix.lower() == Path(name).suffix, "A required source is unavailable")
            with path.open("rb") as handle:
                digest = hashlib.file_digest(handle, "sha256").hexdigest()
            require(descriptor["sha256"] == digest, "Source digest mismatch")
            if not fixture:
                check = read_json(base / descriptor["validation"])
                require(exact_keys(check, ("status", "sha256", "evidence"))
                        and check["status"] == "validated" and check["sha256"] == digest
                        and isinstance(check["evidence"], str) and bool(check["evidence"].strip()),
                        "Validated, digest-linked source record is required")
            sources[name] = (path, digest)
        program = command[0]
        if "/" in program or chr(92) in program:
            program = str((base / program).resolve())
        elif found := shutil.which(program):
            program = found
        require(Path(program).suffix.lower() not in {".bat", ".cmd"}, "Use an executable or trusted interpreter, not a shell shim")
        prepared[condition] = ([program, *command[1:]], sources)
    return prepared, reference


def run_one(config, common, reference, condition):
    command, sources = config
    with tempfile.TemporaryDirectory(prefix=f"hw4-{condition}-") as folder:
        for name, (path, expected_digest) in sources.items():
            copy = Path(folder) / name
            shutil.copyfile(path, copy)
            with copy.open("rb") as handle:
                require(hashlib.file_digest(handle, "sha256").hexdigest() == expected_digest, "Staged source digest mismatch")
        request = {**common, "condition": condition, "source_files": list(sources), "fresh_session": True}
        try:
            with tempfile.TemporaryFile() as capture:
                process = subprocess.run(command, cwd=folder, input=json.dumps(request).encode("utf-8"),
                                         stdout=capture, stderr=subprocess.DEVNULL, timeout=common["timeout_seconds"],
                                         check=False, shell=False)
                capture.seek(0)
                output = capture.read(MAX_OUTPUT + 1)
        except subprocess.TimeoutExpired:
            return {"status": "timeout"}
        except OSError:
            return {"status": "runner_unavailable"}
        if process.returncode:
            return {"status": "runner_failed", "exit_code": process.returncode}
        if len(output) > MAX_OUTPUT:
            return {"status": "invalid_evidence"}
        try:
            envelope = json.loads(output)
            require(exact_keys(envelope, ("answer", "invocations")), "Malformed runner response")
            accuracy = assess(envelope["answer"], reference)
            usage, ledger, comparable, sessions = account_invocations(envelope["invocations"], common["model"])
        except (UnicodeError, ValueError, TypeError, KeyError):
            return {"status": "invalid_evidence"}
        return {
            "status": "valid" if accuracy["passed"] and usage is not None and comparable else
                      "inaccurate" if not accuracy["passed"] else "incompatible_usage",
            "accuracy": accuracy, "codex_usage": usage, "invocations": ledger,
            "verified_answer": envelope["answer"] if accuracy["passed"] else None,
            "_sessions": sessions,
        }


def run_plan(plan_path, fixture=False):
    plan = read_json(plan_path)
    prepared, reference = validate_plan(plan, Path(plan_path).resolve().parent, fixture)
    common = {key: plan[key] for key in ("scope", "question", "output_requirements", "model", "reasoning", "timeout_seconds")}
    rows = []
    sessions = set()
    for ordinal in range(1, plan["repetitions"] + 1):
        order = CONDITIONS if ordinal % 2 else CONDITIONS[::-1]
        for condition in order:
            trial = run_one(prepared[condition], common, reference, condition)
            trial_sessions = trial.pop("_sessions", set())
            if sessions & trial_sessions:
                trial = {"status": "reused_session"}
            sessions.update(trial_sessions)
            rows.append({"condition": condition, "repetition": ordinal, **trial})
    valid = [row for row in rows if row["status"] == "valid"]
    complete_pairs = {n for n, count in Counter(row["repetition"] for row in valid).items() if count == 2}
    paired_metrics = [{"condition": row["condition"], **row["codex_usage"]}
                      for row in valid if row["repetition"] in complete_pairs]
    return {
        "version": "1.0", "evidence_kind": "synthetic_fixture" if fixture else "research",
        **common, "planned_repetitions_per_condition": plan["repetitions"],
        "complete_valid_pairs": len(complete_pairs),
        "valid_by_condition": {c: sum(row["condition"] == c for row in valid) for c in CONDITIONS},
        "source_digests": {c: {n: d for n, (_, d) in config[1].items()} for c, config in prepared.items()},
        "runs": rows, "comparison": compare_statistics(statistics_by_condition(paired_metrics)) if paired_metrics else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("summarize", "run", "break-even"))
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fixture", action="store_true", help="Explicitly label generated output as synthetic test evidence")
    arguments = parser.parse_args()
    try:
        if arguments.action == "summarize":
            result = summarize_preliminary(arguments.input)
        elif arguments.action == "break-even":
            result = break_even(read_json(arguments.input))
        else:
            result = run_plan(arguments.input, arguments.fixture)
        write_json(arguments.output, result)
    except (OSError, TypeError, ValueError, KeyError) as exc:
        parser.exit(2, f"Experiment blocked or invalid: {exc}\n")


if __name__ == "__main__":
    main()
