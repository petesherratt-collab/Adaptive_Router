"""Rule probes, step 1 (retrospective, descriptive): does the check reject the two
known wrong programs and pass the six right ones? Makes provider calls.

The eight programs are the ones adopted in long stream V2 (V8 bench) and steady audit
V1 (V9 bench), read from their run files. Each is first scored against gold over its
whole 50-job stream, with the planted labels given directly, so "wrong" means wrong on
the bench, not judged by anyone. Then ``rule_probes.check`` runs on each, ``--repeats``
times, with the committed settings plus ``rule_probes``, ``rule_adjudications`` and
``second_program_model``. Version 1b: generated inputs replaced model-proposed pairs,
which never hit either fault (``retro_rule_probes_v1.json``).

Not prospective: the two faults were known when the check was built.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
from pathlib import Path
import tempfile

import fast_path
import remote
import rule_probes
import sandbox
import write_once

ROOT = Path(__file__).resolve().parent
RUNS = [("fast_path_long_stream_v2.jsonl", "fast_path_planned_bench_v8"),
        ("fast_path_steady_audit_v1.jsonl", "fast_path_planned_bench_v9")]


def programs():
    for run, bench_name in RUNS:
        bench = importlib.import_module(bench_name)
        shapes = {s["name"]: s for s in bench.SHAPES}
        for line in (ROOT / run).read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["record_type"] == "shape":
                yield bench, shapes[row["shape"]], row["write_once_probed"]["program"]


def gold_errors(bench, shape, program, timeout):
    """Jobs in the 50-job stream where the program, given the planted label, is wrong."""
    field, label_name, _ = shape["reading"]
    wrong = []
    for index, (inputs, labels) in enumerate(bench.stream(shape)):
        ok, got = rule_probes.run_labelled(program, inputs, {field: labels[label_name]}, timeout)
        if not (ok and sandbox.canonical(got) == sandbox.canonical(shape["reference"](inputs, labels))):
            wrong.append(index)
    return wrong


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--probes", type=int, default=200)
    parser.add_argument("--adjudications", type=int, default=3)
    parser.add_argument("--second-model", default="google/gemini-3.8-flash")
    parser.add_argument("--output", default="retro_rule_probes_v1b.json")
    args = parser.parse_args()
    remote_config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))["remote"]
    settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))["fast_path"]
    settings = {**settings, "synthesis_enabled": False, "rule_probes": args.probes,
                "second_program_model": args.second_model, "rule_adjudications": args.adjudications}
    api_key = os.environ["OPENROUTER_API_KEY"]
    out = {"settings": {"rule_probes": args.probes, "second_program_model": args.second_model,
                        "repeats": args.repeats}, "programs": []}
    with tempfile.TemporaryDirectory() as tmp:
        router = fast_path.FastPathRouter({"remote": remote_config, "fast_path": settings},
                                          Path(tmp) / "s", Path(tmp) / "r.jsonl",
                                          remote_fn=remote.generate, api_key=api_key)
        writer = write_once.WriteOnceRouter(router)
        for bench, shape, program in programs():
            inputs = bench.stream(shape)[0][0]
            wrong = gold_errors(bench, shape, program, settings["sandbox_timeout_seconds"])
            entry = {"bench": bench.__name__, "shape": shape["name"], "sha256": program["sha256"],
                     "gold_wrong_jobs": wrong, "runs": []}
            for repeat in range(args.repeats):
                summary = rule_probes.check(writer, shape["description"], inputs, program)
                entry["runs"].append(summary)
                print(f"{shape['name']:<15} wrong on {len(wrong):>2}/50 | run {repeat + 1}: "
                      f"{'REJECTED' if summary['failed'] else 'passed'} "
                      f"(disagreements {summary['disagreements']}/{summary['compared']}, "
                      f"adjudicated: program {summary['program_won']}, second {summary['second_won']}, "
                      f"undecided {summary['undecided']}, error {summary['error']})", flush=True)
            out["programs"].append(entry)
            (ROOT / args.output).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
        writer.close()
        router.close()


if __name__ == "__main__":
    main()
