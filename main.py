import argparse
import json
import os
from pathlib import Path
import sys

import requests
from dotenv import load_dotenv

from fast_path import (
    FastPathRequestError,
    FastPathRouter,
    ShapeStore,
    load_fast_path_request,
    render_status,
)
from local import model_residency
from pipeline import JobError, Orchestrator, load_job, render_job
from planner import TaskRequest, TaskRequestError
from probe import run_probe
from router import Router
from runtime_contracts import RuntimeContractError, load_runtime_request
from stats import read_runs, render_report
from telemetry import collect_system_metrics
from write_once import WriteOnceRouter


ROOT = Path(__file__).resolve().parent


def load_config():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def load_fast_path_config(config):
    settings = json.loads(
        (ROOT / "config_fast_path.json").read_text(encoding="utf-8")
    )
    return {"remote": config["remote"], "fast_path": settings["fast_path"]}


def show_fast(result):
    detail = f" | {result['model']}" if result["model"] else ""
    print(
        f"[route: {result['route']} | reason: {result['reason']}{detail}"
        f" | {result['total_ms']:.1f} ms]"
    )
    print("\n" + (result["text"] or "No answer was returned."))


def render_task_result(result):
    """The two lines ``--task-json`` prints: the route and time, then the answer as JSON.
    An answer served though it is uncertain is marked ``| uncertain`` on the first line:
    the race's first two answers differed (with ``uncertainty_gate``) and no third agreed
    with either (``race_third_on_disagree``), or a program's reading did,
    or a held program answer's audit could not decide (``flag_undecided_audits``). It is
    served all the same (task-path smoke tests V9 and V10: the only wrong answers were
    race answers marked so, which nothing printed)."""
    mark = " | uncertain" if result.get("uncertain") and result["route"] != "none" else ""
    first = f"[route: {result['route'].upper()} | {result['total_ms']:.0f} ms{mark}]"
    second = json.dumps(result["value"]) if result["route"] != "none" else "No answer was returned."
    return f"{first}\n{second}"


def diagnostics(config):
    try:
        response = requests.get(
            config["local"]["base_url"].rstrip("/") + "/api/tags", timeout=2
        )
        reachable = response.ok
        models = (
            [model.get("name") for model in response.json().get("models", [])]
            if reachable
            else []
        )
    except requests.RequestException:
        reachable, models = False, []

    residency = model_residency(config["local"])
    resident_size = (
        f"{residency['size_bytes']} bytes"
        if residency["size_bytes"] is not None
        else "not reported"
    )
    metrics = collect_system_metrics()
    return "\n".join(
        [
            f"Ollama reachable: {'yes' if reachable else 'no'}",
            (
                "Local model available: "
                f"{'yes' if config['local']['model'] in models else 'no'}"
            ),
            f"Local model resident: {'yes' if residency['resident'] else 'no'}",
            f"Resident model size: {resident_size}",
            (
                "OpenRouter key configured: "
                f"{'yes' if os.getenv('OPENROUTER_API_KEY') else 'no'}"
            ),
            f"RAM available: {metrics['available_ram_mb']:.0f} MB",
            (
                f"Swap occupancy: {metrics['swap_used_mb']:.0f} MB "
                f"({metrics['swap_percent']:.1f}%)"
            ),
            (
                "Swap activity "
                f"({metrics['swap_activity_sample_seconds']:.1f}s): "
                f"in {metrics['swap_in_bytes']} bytes/"
                f"{metrics['swap_in_pages']} pages, "
                f"out {metrics['swap_out_bytes']} bytes/"
                f"{metrics['swap_out_pages']} pages"
            ),
            f"probe time: {run_probe(config['probe']['iterations']):.3f} ms",
            f"runs logged: {len(read_runs(ROOT / 'runs.jsonl'))}",
        ]
    )


def show(result):
    print(f"[route: {result['route'].upper()}]")
    if result["route"] == "remote" and not result["remote"].success:
        print(
            f"[initial decision: {result['trigger']}]\n"
            f"[remote failure: {result['remote'].error}]"
        )
    else:
        print(f"[reason: {result['reason']}]")
    if result["local"]:
        local_result = result["local"]
        rate = (
            f"{local_result.tokens_per_second:.1f} tok/s"
            if local_result.tokens_per_second is not None
            else f"{local_result.chars_per_second:.1f} chars/s"
        )
        print(f"[ttft: {(local_result.ttft_ms or 0) / 1000:.1f}s | {rate}]")
    print("\n" + (result["text"] or "No answer was returned."))


def build_parser():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--stats", action="store_true")
    mode.add_argument("--diagnostics", action="store_true")
    mode.add_argument("--prompt")
    mode.add_argument(
        "--request-json",
        metavar="PATH",
        help="route one explicit runtime_request_v1 JSON document",
    )
    mode.add_argument(
        "--fast-request-json",
        metavar="PATH",
        help="answer one fast_path_request_v1 JSON document",
    )
    mode.add_argument(
        "--job-json",
        metavar="PATH",
        help="run one multi-step fast_path_job_v1 JSON document",
    )
    mode.add_argument(
        "--task-json",
        metavar="PATH",
        help="answer one plain-language fast_path_task_v1 JSON document (write-once path)",
    )
    mode.add_argument(
        "--fast-status",
        action="store_true",
        help="list recorded fast-path task shapes",
    )
    return parser


def main():
    load_dotenv(ROOT / ".env")
    config = load_config()
    parser = build_parser()
    args = parser.parse_args()

    if args.stats:
        print(render_report(read_runs(ROOT / "runs.jsonl"), config))
        return
    if args.diagnostics:
        print(diagnostics(config))
        return

    if args.fast_status:
        print(render_status(ShapeStore(ROOT / "fast_path_store")))
        return
    if args.job_json:
        try:
            job = load_job(args.job_json)
        except JobError as exc:
            parser.error(f"invalid job: {exc}")
        fast_router = FastPathRouter(
            load_fast_path_config(config),
            ROOT / "fast_path_store",
            ROOT / "fast_path_runs.jsonl",
        )
        orchestrator = Orchestrator(fast_router, ROOT / "fast_path_jobs.jsonl")
        print(render_job(orchestrator.run(job)))
        # The answer is already printed; learning happens afterwards.
        orchestrator.close()
        fast_router.close()
        return
    if args.task_json:
        try:
            task = TaskRequest.from_mapping(json.loads(Path(args.task_json).read_text(encoding="utf-8")))
        except (OSError, ValueError, TaskRequestError) as exc:
            parser.error(f"invalid task: {exc}")
        fast_router = FastPathRouter(
            load_fast_path_config(config),
            ROOT / "fast_path_store",
            ROOT / "fast_path_runs.jsonl",
        )
        tasks = WriteOnceRouter(fast_router, ROOT / "fast_path_programs")
        result = tasks.handle(task)
        print(render_task_result(result))
        # The answer is already printed; learning and program writing happen afterwards.
        # Model calls still running ``exit_grace_seconds`` after that work has finished
        # are not waited for: nothing needs their answers (task-path smoke test V3: one
        # racer kept a 2.3 s job's process alive for 61 s). Their threads cannot be
        # stopped, so the process then exits without joining them.
        left = tasks.close(leave_calls_after=tasks.settings.get("exit_grace_seconds"))
        fast_router.close(leave_calls=bool(left))
        if left:
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(0)
        return
    if args.fast_request_json:
        try:
            request = load_fast_path_request(args.fast_request_json)
        except FastPathRequestError as exc:
            parser.error(f"invalid fast-path request: {exc}")
        fast_router = FastPathRouter(
            load_fast_path_config(config),
            ROOT / "fast_path_store",
            ROOT / "fast_path_runs.jsonl",
        )
        show_fast(fast_router.handle(request))
        # The answer is already printed; learning happens afterwards.
        fast_router.drain()
        return

    router = Router(config, ROOT / "runs.jsonl")
    if args.request_json:
        try:
            request = load_runtime_request(args.request_json)
        except RuntimeContractError as exc:
            parser.error(f"invalid runtime request: {exc}")
        show(router.route_request(request))
        return
    if args.prompt:
        show(router.route(args.prompt))
        return

    print(
        "Adaptive Router v0.3\n"
        f"Local: {config['local']['model']} via Ollama\n"
        f"Remote: {config['remote']['model']} via OpenRouter\n"
    )
    while True:
        try:
            prompt = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if prompt:
            show(router.route(prompt))
            print()


if __name__ == "__main__":
    main()
