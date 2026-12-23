"""Smoke test of the product path, ``main.py --task-json``, with the shipped defaults.
Makes provider calls.

The rule-probes runs (V1 to V33) all went through ``run_fast_path_planned_v1.py``, which
keeps one router in one process for a whole stream. The product path starts a new process
for every job, so whatever must carry over from one job to the next (the program, its
probation count, its rule check) has to go through the saved task record.

This driver answers one bench shape's jobs in order, each by running ``main.py
--task-json`` in a fresh Python process, unchanged, with ``config_fast_path.json`` as
shipped. To observe without changing the path, the child process wraps three functions
before ``main`` is imported:
- ``remote.generate``, to log every provider call (its purpose, model, times, error) as it
  starts and as it ends, so calls left unfinished at exit are counted (smoke test V4);
- ``write_once.WriteOnceRouter.handle``, to keep the result fields ``main.py`` does not
  print (``held_ms``, ``check_pending``);
- ``write_once.WriteOnceRouter.close``, to keep how many calls it left behind (V4).
- ``write_once.WriteOnceRouter._claim_write``, to keep each claim on writing a program
  its process asked for, and whether it got it (V6).
- ``write_once.WriteOnceRouter.run_program_flagged``, to keep which program its job ran,
  from the one run in the foreground (V8). The program a process holds after answering
  can differ, if a save merged in a drop or an adoption meanwhile.
- ``write_once.WriteOnceRouter._gate_answer``, to keep the race's answers as the gate
  reads them, in order, with when each came (V18).

Test only: ``--plant-slow-model MODEL --plant-slow-seconds S`` makes every call to that
model return S seconds after the provider has answered, as a slow racer would (V4).

Test only: ``--plant-fault`` swaps the first program adopted for the task for the bench's
``PLANTED`` one for the shape, as the research runner's ``--plant-faults`` does (V8). The
child adds the ``plant_faults`` setting to what ``main`` loads; nothing else changes.

Test only: ``--check-delay S`` starts every rule check on the task S seconds late, as it
would behind a slow provider, through the product's ``plant_check_delay`` setting (rule
probes V34), added the same way (V10). A planted program then serves long enough for an
audit to meet its fault.

Test only: ``--race-only`` sets ``max_plan_attempts`` 0 the same way, so no program is
written and every job races (V17): a whole stream of the race's own decisions, such as a
third racer settling a race whose first two answers differ. Not with ``--plant-fault``.

Test only: ``--plant-slip``, with ``--race-only``: on every other job (positions 0, 2,
...) the child spoils the first valid answer the race's gate reads, putting its label in
capitals as a racer did in V10, so the race's first two answers differ and the third
racer must settle it (V18). Only the gate's copy is spoiled; learning reads the racers'
own answers. The child also keeps, for every job, the answers the gate read, in order,
with when each came (``gate_answers``), and the slip if any (``slip``).

``--job-agreement-min N`` (bank weekly V4) sets the product's ``job_agreement_min`` for
every child the same way: an answer given by at least N racers, and by more than any
other, counts as agreed even if others dissent (unset: every valid answer must agree).
It is not test-only: it is a setting under trial, recorded in the header.

``--parallel N`` runs up to N jobs' processes at once, started in order, as callers
sending jobs at the same time would (V5). Rows are written as jobs finish.

Each answer is scored against the bench's gold. The task record is read before every
job and at the end. Stop rules: a job whose process fails or exceeds the timeout, or
spend over the budget, read from the provider's credit counter between jobs.
"""

from __future__ import annotations

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

import requests

import planner
import sandbox


ROOT = Path(__file__).resolve().parent
PRODUCT_STATE = ("fast_path_programs", "fast_path_store", "fast_path_runs.jsonl")
CREDITS_URL = "https://openrouter.ai/api/v1/credits"
HASHED_FILES = (
    "main.py", "write_once.py", "rule_probes.py", "fast_path.py", "planner.py", "sandbox.py",
    "remote.py", "config.json", "config_fast_path.json", "run_task_path_smoke_v1.py",
)
# Provider-call purposes, from the start of the prompt (the child logs its first 60
# characters). A program write, a rule check's second program and a repair all start
# "Write a program"; the model tells them apart.
PURPOSES = (
    ("Carry out the task below", "whole_task"),
    ("Work out what the function described below returns", "step_answer"),
    ("Write a program", "program"),
    ("List edge-case inputs for testing a program", "job_probe_proposal"),
    ("Two programs gave different results", "adjudication"),
    ("Write a Python function", "synthesis"),
    ("List boundary and edge-case inputs", "probe_proposal"),
    ("Plan how to compute", "plan"),
)
ROUTE_LINE = re.compile(r"^\[route: (?P<route>[A-Z_]+) \| (?P<ms>\d+) ms(?P<uncertain> \| uncertain)?\]$")

# Run in the child process: wrap, then run main.py's own main() on one task document.
CHILD = r"""
import itertools, json, os, sys, threading, time
from pathlib import Path
doc, calls_path, result_path, slow_model, slow_seconds = sys.argv[1:6]
slow_seconds = float(slow_seconds)
root = sys.argv[6] if len(sys.argv) > 6 else None  # tests only: product state elsewhere
import remote
_generate = remote.generate
_ids, _log_lock = itertools.count(), threading.Lock()
_last = threading.local()  # this thread's last call's token counts, for ask() below
def log(row):
    with _log_lock, open(calls_path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(row) + "\n")
def counted(prompt, config, api_key, *args, **kwargs):
    call, started = next(_ids), time.time()
    log({"event": "start", "id": call, "prefix": prompt[:60], "model": config.get("model"),
         "started": round(started, 3)})
    result = _generate(prompt, config, api_key, *args, **kwargs)
    if config.get("model") == slow_model:
        time.sleep(slow_seconds)  # test only: the provider answered, the racer returns late
    log({"id": call, "prefix": prompt[:60], "model": config.get("model"),
         "started": round(started, 3), "finished": round(time.time(), 3),
         "success": result.success, "error": result.error,
         # why a reply failed, and its token counts (2026-12-21: one racer came back empty
         # 20 times in 30 in bank weekly V5, and the reason was not kept)
         "detail": result.error_detail, "finish_reason": result.finish_reason,
         "completion_tokens": result.completion_tokens, "reasoning_tokens": result.reasoning_tokens})
    _last.tokens = {"finish_reason": result.finish_reason, "completion_tokens": result.completion_tokens,
                    "reasoning_tokens": result.reasoning_tokens}
    return result
remote.generate = counted  # before fast_path is imported, which binds it as the default
import write_once
_handle = write_once.WriteOnceRouter.handle
def handle(self, request):
    result = _handle(self, request)
    kept = {k: result.get(k) for k in ("route", "total_ms", "held_ms", "check_pending", "uncertain", "model",
                                       "disagreed")}
    kept["returned"] = round(time.time(), 3)
    with self._lock:  # the program this process holds as it answers (V5)
        record = next(iter(self._records.values()), None) or {}
        kept["program_sha"] = (record.get("program") or {}).get("sha256")
    kept["ran_sha"] = _ran[0] if _ran else None  # the program this job ran (V8)
    kept["gate_answers"] = list(_gate_seen)  # V18
    with _answers_lock:
        kept["race_answers"] = list(_answers)  # so far; close() writes them all
    kept["slip"] = _slipped[0] if _slipped else None
    with open(result_path, "w", encoding="utf-8") as out:
        json.dump(kept, out)
    return result
write_once.WriteOnceRouter.handle = handle
# Every racer's answer as the race parsed it, with when it came, including those the gate
# never read (2026-12-23: in bank weekly V6 a split was settled wrong and the two later
# racers' answers were lost). Private: answers carry the job's figures.
import fast_path
_ask = fast_path.FastPathRouter._ask
_answers, _answers_lock = [], threading.Lock()
def ask(self, model, prompt):
    started = time.time()
    _last.tokens = {}
    answer = _ask(self, model, prompt)  # the call runs in this thread, through counted()
    with _answers_lock:
        _answers.append({"model": model, "prefix": prompt[:60], "valid": answer["valid"],
                         "value": answer["value"], "error": answer["error"],
                         "started": round(started, 3), "finished": round(time.time(), 3),
                         **_last.tokens})
    return answer
fast_path.FastPathRouter._ask = ask
# The race's answers as the gate reads them, in order, with when each came (V18); and,
# test only (--plant-slip), the first valid one spoiled, its label in capitals as a racer
# gave it in V10, so the race's first two answers differ. Only the gate's copy is
# spoiled: learning reads the racers' own answers.
_gate = write_once.WriteOnceRouter._gate_answer
_slip = os.environ.get("SMOKE_PLANT_SLIP") == "1"
_gate_seen, _slipped = [], []
def slipped_value(value):
    if isinstance(value, str):
        label, colon, rest = value.partition(":")
        if label.upper() != label:
            return label.upper() + colon + rest
    return f"{value} (slip)"
def gate_answer(self, answers):
    started = time.perf_counter()
    def seen():
        for answer in answers:
            if _slip and not _slipped and answer["valid"]:
                _slipped.append({"model": answer["model"], "value": answer["value"],
                                 "spoiled": slipped_value(answer["value"])})
                answer = dict(answer, value=_slipped[0]["spoiled"])
            _gate_seen.append({"model": answer["model"], "valid": answer["valid"], "value": answer["value"],
                               "ms": round((time.perf_counter() - started) * 1000, 1)})
            yield answer
    return _gate(self, seen())
write_once.WriteOnceRouter._gate_answer = gate_answer
_ran = []
_run_flagged = write_once.WriteOnceRouter.run_program_flagged
def run_program_flagged(self, program, inputs, background=False):
    if not background and not _ran:  # the job's own run (V8)
        _ran.append(program["sha256"])
    return _run_flagged(self, program, inputs, background)
write_once.WriteOnceRouter.run_program_flagged = run_program_flagged
_claim_write = write_once.WriteOnceRouter._claim_write
_claims = []
def claim_write(self, template, ready):
    claim = _claim_write(self, template, ready)
    _claims.append({"at": round(time.time(), 3),
                    "result": "claimed" if claim else "refused" if claim is None else "no_claim_needed"})
    return claim
write_once.WriteOnceRouter._claim_write = claim_write
_close = write_once.WriteOnceRouter.close
def close(self, *args, **kwargs):
    left = _close(self, *args, **kwargs)
    with open(result_path, encoding="utf-8") as kept_file:
        kept = json.load(kept_file)
    kept.update({"left_behind": left, "closed": round(time.time(), 3), "holder": self._holder,
                 "write_claims": list(_claims)})
    with _answers_lock:
        kept["race_answers"] = list(_answers)
    with open(result_path, "w", encoding="utf-8") as out:
        json.dump(kept, out)
    return left
write_once.WriteOnceRouter.close = close
sys.argv = ["main.py", "--task-json", doc]
import main
if root:
    main.ROOT = Path(root)
_plant = os.environ.get("SMOKE_PLANT_SETTINGS")  # test only: --plant-fault (V8), --check-delay (V10), --race-only (V17)
if _plant:
    _load = main.load_fast_path_config
    def load_fast_path_config(config):
        loaded = _load(config)
        with open(_plant, encoding="utf-8") as plant_file:
            loaded["fast_path"].update(json.load(plant_file))
        return loaded
    main.load_fast_path_config = load_fast_path_config
main.main()
"""


def purpose_of(prefix):
    for start, name in PURPOSES:
        if prefix.startswith(start):
            return name
    return "other"


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_bench(path):
    spec = importlib.util.spec_from_file_location("smoke_bench", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_documents(bench, shape_name, jobs, stream_length, first=0):
    """``jobs`` jobs of the shape's seeded stream, from job ``first`` (V9; 0 before), as
    fast_path_task_v1 documents, with their gold answers."""
    shape = next(s for s in bench.SHAPES if s["name"] == shape_name)
    instances = bench.stream(shape, length=stream_length)
    golds = bench.gold(shape, instances)
    chosen = slice(first, first + jobs)
    documents = [{"schema_version": planner.SCHEMA_VERSION, "description": shape["description"],
                  "inputs": inputs} for inputs, _labels in instances[chosen]]
    return shape, documents, [g[shape["output"]] for g in golds[chosen]], [l for _i, l in instances[chosen]]


def printed_uncertain(text):
    """Whether main.py marked its answer ``| uncertain`` on the route line (2026-12-12)."""
    lines = [line for line in text.splitlines() if line.strip()]
    match = ROUTE_LINE.match(lines[0].strip()) if lines else None
    return bool(match and match["uncertain"])


def parse_stdout(text):
    """``(route, total_ms, value, answered)`` from main.py's two printed lines."""
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return None, None, None, False
    match = ROUTE_LINE.match(lines[0].strip())
    if not match:
        return None, None, None, False
    route, ms = match["route"].lower(), int(match["ms"])
    if route == "none" or len(lines) < 2:
        return route, ms, None, False
    try:
        return route, ms, json.loads(lines[1]), True
    except ValueError:
        return route, ms, None, False


def product_state_present(root):
    return [name for name in PRODUCT_STATE if (Path(root) / name).exists()]


def read_record(root):
    paths = sorted((Path(root) / "fast_path_programs").glob("*.json"))
    if not paths:
        return None
    return json.loads(paths[0].read_text(encoding="utf-8"))


def record_state(record):
    """What the next job will see in the saved record."""
    if record is None:
        return {"record": False}
    program = record.get("program")
    return {"record": True, "examples": len(record.get("examples", [])),
            "program": program["sha256"][:12] if program else None,
            "served_on_disk": program.get("served") if program else None,
            "checks_pending": [s[:12] for s in record.get("checks_pending", [])],
            "rule_checks": len(record.get("rule_checks", [])),
            "write_claim": (record.get("write_claim") or {}).get("holder")}


def credit_used(api_key):
    try:
        response = requests.get(CREDITS_URL, headers={"Authorization": f"Bearer {api_key}"}, timeout=20)
        return response.json()["data"]["total_usage"]
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return None


def race_answers(result):
    """Every racer answer the child kept, each with its purpose in place of its prompt's
    first words (2026-12-23)."""
    return [{**{k: v for k, v in answer.items() if k != "prefix"}, "purpose": purpose_of(answer["prefix"])}
            for answer in result.get("race_answers") or []]


def summarise_calls(calls):
    """Counts of finished calls by purpose and error, and of calls that started but never
    finished (left behind when the process exited)."""
    finished = {call.get("id") for call in calls if call.get("event") != "start"}
    unfinished = [call for call in calls if call.get("event") == "start" and call["id"] not in finished]
    calls = [call for call in calls if call.get("event") != "start"]
    by_purpose, errors = {}, {}
    for call in calls:
        name = purpose_of(call["prefix"])
        by_purpose[name] = by_purpose.get(name, 0) + 1
        if not call["success"]:
            errors[call["error"]] = errors.get(call["error"], 0) + 1
    left = {}
    for call in unfinished:
        key = f"{purpose_of(call['prefix'])} {call['model']}"
        left[key] = left.get(key, 0) + 1
    return {"total": len(calls), "by_purpose": by_purpose, "errors": errors,
            "unfinished": len(unfinished), "unfinished_by_purpose_model": left}


def final_record_summary(record):
    if record is None:
        return None
    program = record.get("program")
    return {
        "examples": len(record.get("examples", [])),
        "disagreements": record.get("disagreements"),
        "attempts": [{**{k: a.get(k) for k in ("outcome", "examples", "early", "source", "trial", "probes",
                                               "claim", "times", "sha256", "planted", "replaces", "rewrite")
                         if k in a},
                      **({"repairs": len(a["repairs"])} if a.get("repairs") else {})}
                     for a in record.get("attempts", [])],
        "write_claim": record.get("write_claim"),
        "write_claim_skips": record.get("write_claim_skips", []),
        "program": ({"sha256": program["sha256"], "source": program.get("source"),
                     "served_on_disk": program.get("served"), "readings": program.get("readings"),
                     "code": program.get("code")} if program else None),
        "program_jobs_on_disk": record.get("jobs"),
        "demotions": record.get("demotions", []),
        "checks_pending": record.get("checks_pending", []),
        "rule_checks": [{k: v for k, v in c.items() if k not in ("cases", "rule_cases", "second_code")}
                        for c in record.get("rule_checks", [])],
        "check_holds": record.get("check_holds", []),
        "audits": record.get("audits"),
        "audit_log": [{"decision": e.get("decision"), "held": e.get("held"),
                       "left_behind": (e.get("all_racers") or {}).get("left_behind", 0),
                       "all_racers_counted": e.get("all_racers") is not None}
                      for e in record.get("audit_log", [])],
        "counterexamples": record.get("counterexamples", []),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bench", default=str(ROOT / "fast_path_planned_bench_v30.py"))
    parser.add_argument("--shape", default="car_valeting")
    parser.add_argument("--jobs", type=int, default=15)
    parser.add_argument("--stream-length", type=int, default=70, help="stream drawn, as V33's --jobs 70")
    parser.add_argument("--first-job", type=int, default=0,
                        help="start at this job of the stream (V9); rows keep their place as stream_index")
    parser.add_argument("--output", required=True, help="observations JSONL (must not exist)")
    parser.add_argument("--label", default="task_path_smoke_v1")
    parser.add_argument("--budget", type=float, default=0.25, help="stop once spend passes this, in dollars")
    parser.add_argument("--timeout", type=float, default=600.0, help="seconds allowed for one job's process")
    parser.add_argument("--example", help="also write job 0's task document here")
    parser.add_argument("--plant-slow-model", default="",
                        help="test only: every call to this model returns late (with --plant-slow-seconds)")
    parser.add_argument("--plant-slow-seconds", type=float, default=0.0)
    parser.add_argument("--plant-fault", action="store_true",
                        help="test only: swap the first adopted program for the bench's PLANTED one (V8)")
    parser.add_argument("--check-delay", type=float, default=0.0,
                        help="test only: every rule check starts this many seconds late (V10)")
    parser.add_argument("--race-only", action="store_true",
                        help="test only: no program is written (max_plan_attempts 0), so every job races (V17)")
    parser.add_argument("--plant-slip", action="store_true",
                        help="test only, with --race-only: on every other job (positions 0, 2, ...) the first "
                             "answer the race reads has its label in capitals, so its first two answers differ (V18)")
    parser.add_argument("--job-agreement-min", type=int, default=None,
                        help="set job_agreement_min in every child: an answer from this many racers counts as agreed")
    parser.add_argument("--parallel", type=int, default=1,
                        help="jobs' processes run at once, started in order (V5); 1 runs them one by one")
    args = parser.parse_args()
    if args.parallel < 1:
        parser.error("--parallel must be at least 1")
    if args.first_job < 0 or args.first_job + args.jobs > args.stream_length:
        parser.error("--first-job and --jobs must fit in --stream-length")
    if args.race_only and args.plant_fault:
        parser.error("--race-only writes no program, so there is none to plant a fault in")
    if args.plant_slip and not args.race_only:
        parser.error("--plant-slip goes with --race-only, so every job's answer comes from its race")
    if args.check_delay < 0:
        parser.error("--check-delay must not be negative")
    if args.job_agreement_min is not None and args.job_agreement_min < 2:
        parser.error("--job-agreement-min must be at least 2")
    if bool(args.plant_slow_model) != (args.plant_slow_seconds > 0):
        parser.error("--plant-slow-model and a positive --plant-slow-seconds go together")
    output = Path(args.output)
    partial = output.with_name(output.name + ".partial")
    if output.exists() or partial.exists():
        parser.error("output or its .partial already exists; evidence is never overwritten")
    present = product_state_present(ROOT)
    if present:
        parser.error(f"product state already exists, so the path would not start fresh: {present}")
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        parser.error("OPENROUTER_API_KEY is not set")
    bench = load_bench(args.bench)
    shape, documents, golds, labels = build_documents(bench, args.shape, args.jobs, args.stream_length,
                                                      args.first_job)
    if args.example:
        Path(args.example).write_text(json.dumps(documents[0], indent=2) + "\n", encoding="utf-8")
    settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))["fast_path"]
    workdir = Path(tempfile.mkdtemp(prefix="task_path_smoke_"))
    child_env, plant, planted_settings = None, None, {}
    if args.plant_fault:
        code = bench.PLANTED[shape["name"]]
        planted_settings["plant_faults"] = {shape["description"]: code}
        plant = {"shape": shape["name"], "code_sha256": hashlib.sha256(code.encode("utf-8")).hexdigest()}
    if args.check_delay:
        planted_settings["plant_check_delay"] = {shape["description"]: args.check_delay}
    if args.race_only:
        planted_settings["max_plan_attempts"] = 0
    if args.job_agreement_min is not None:
        planted_settings["job_agreement_min"] = args.job_agreement_min
    if planted_settings:
        plant_path = workdir / "plant_settings.json"
        plant_path.write_text(json.dumps(planted_settings), encoding="utf-8")
        child_env = {**os.environ, "SMOKE_PLANT_SETTINGS": str(plant_path)}
    used_start = credit_used(api_key)
    status, all_calls = "COMPLETED", []
    with partial.open("x", encoding="utf-8") as handle:
        def write(row):
            handle.write(json.dumps(row) + "\n")
            handle.flush()

        write({"record_type": "header", "label": args.label, "shape": shape["name"], "jobs": args.jobs,
               "stream_length": args.stream_length, "first_job": args.first_job, "stream_seed": bench.STREAM_SEED,
               "bench": {"name": Path(args.bench).name, "sha256": sha256_file(args.bench)},
               "settings": settings, "files": {n: sha256_file(ROOT / n) for n in HASHED_FILES},
               "budget": args.budget, "timeout": args.timeout, "credit_used_start": used_start,
               "plant_slow": ({"model": args.plant_slow_model, "seconds": args.plant_slow_seconds}
                              if args.plant_slow_model else None),
               "parallel": args.parallel, "plant_fault": plant, "check_delay": args.check_delay or None,
               "race_only": args.race_only, "job_agreement_min": args.job_agreement_min,
               "plant_slip": ({"jobs": "even positions", "how": "the first valid answer's label in capitals"}
                              if args.plant_slip else None),
               "python": sys.version.split()[0]})

        def job_env(index):
            """The child's environment: with ``--plant-slip``, the slip on even positions (V18)."""
            if not args.plant_slip:
                return child_env
            return {**(child_env or os.environ), "SMOKE_PLANT_SLIP": "1" if index % 2 == 0 else "0"}

        def run_job(index, document, gold, label):
            """Run one job's process. Returns its row and its call log."""
            before = record_state(read_record(ROOT))
            doc_path = workdir / f"job_{index:02d}.json"
            doc_path.write_text(json.dumps(document), encoding="utf-8")
            calls_path, result_path = workdir / f"calls_{index:02d}.jsonl", workdir / f"result_{index:02d}.json"
            started_at = time.time()
            started = time.perf_counter()
            try:
                done = subprocess.run([sys.executable, "-c", CHILD, str(doc_path), str(calls_path), str(result_path),
                                       args.plant_slow_model, str(args.plant_slow_seconds)],
                                      cwd=ROOT, capture_output=True, text=True, timeout=args.timeout,
                                      env=job_env(index))
                exit_code, stdout, stderr, timed_out = done.returncode, done.stdout, done.stderr, False
            except subprocess.TimeoutExpired as exc:
                exit_code, timed_out = None, True
                stdout = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
                stderr = exc.stderr.decode() if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            process_ms = (time.perf_counter() - started) * 1000
            route, total_ms, value, answered = parse_stdout(stdout)
            result = json.loads(result_path.read_text(encoding="utf-8")) if result_path.exists() else {}
            calls = ([json.loads(line) for line in calls_path.read_text(encoding="utf-8").splitlines() if line]
                     if calls_path.exists() else [])
            returned = result.get("returned")
            row = {"record_type": "job", "index": index, "stream_index": args.first_job + index,
                   "inputs": document["inputs"], "labels": label,
                   "gold": gold, "value": value, "answered": answered,
                   "correct": answered and sandbox.canonical(value) == sandbox.canonical(gold),
                   "route": route, "total_ms": total_ms, "held_ms": result.get("held_ms"),
                   "check_pending": result.get("check_pending"), "uncertain": result.get("uncertain"),
                   "printed_uncertain": printed_uncertain(stdout),
                   "disagreed": result.get("disagreed"),  # the race's first two answers differed (2026-12-13)
                   "slip": result.get("slip"), "gate_answers": result.get("gate_answers"),  # V18
                   "race_answers": race_answers(result),  # every racer's answer (2026-12-23)
                   "model": result.get("model"), "program_sha": result.get("program_sha"),
                   "ran_sha": result.get("ran_sha"),
                   "started_at": round(started_at, 3), "process_ms": round(process_ms, 1),
                   "after_answer_ms": round((started_at + process_ms / 1000 - returned) * 1000, 1)
                   if returned else None,
                   "left_behind": result.get("left_behind"),
                   "holder": result.get("holder"), "write_claims": result.get("write_claims"),
                   "close_ms": (round((result["closed"] - returned) * 1000, 1)
                                if returned and result.get("closed") else None),
                   "exit_code": exit_code, "timed_out": timed_out,
                   "stderr_tail": stderr[-2000:] if (exit_code or timed_out) else None,
                   "before": before, "after": record_state(read_record(ROOT)),
                   "calls": summarise_calls(calls)}
            return row, calls

        jobs = list(enumerate(zip(documents, golds, labels)))
        written = 0
        # --parallel N: up to N jobs' processes at once, started in order (smoke test V5)
        with ThreadPoolExecutor(max_workers=args.parallel) as pool:
            running = set()
            while jobs or running:
                while jobs and len(running) < args.parallel and status == "COMPLETED":
                    index, (document, gold, label) = jobs.pop(0)
                    running.add(pool.submit(run_job, index, document, gold, label))
                if not running:
                    break
                finished, running = wait(running, return_when=FIRST_COMPLETED)
                for future in sorted(finished, key=lambda f: f.result()[0]["index"]):
                    row, calls = future.result()
                    all_calls += calls
                    row["credit_used"] = used = credit_used(api_key)
                    write(row)
                    written += 1
                    if row["exit_code"] != 0 or row["timed_out"]:
                        status = "PROCESS_FAILURE_STOP"
                    elif used is not None and used_start is not None and used - used_start > args.budget:
                        status = "BUDGET_STOP" if status == "COMPLETED" else status
                if status != "COMPLETED":
                    jobs = []
        used_end = credit_used(api_key)
        write({"record_type": "footer", "status": status, "jobs_run": written,
               "calls": summarise_calls(all_calls),
               "credit_used_start": used_start, "credit_used_end": used_end,
               "spend": round(used_end - used_start, 4) if used_end is not None and used_start is not None else None,
               "record": final_record_summary(read_record(ROOT))})
    os.replace(partial, output)
    print(f"{status}: {written} jobs; output {output}")


if __name__ == "__main__":
    main()
