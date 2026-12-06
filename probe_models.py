"""Probe each configured model in the role it plays, before relying on it. Makes provider calls.

    python probe_models.py            # one call per (role, model), about a cent or two in all

Borrowed from pressure-test-loop's rule "probe before seating an unmeasured model": on
OpenRouter, max_tokens caps hidden reasoning and visible content together, so a reasoning
model can spend its budget thinking and return nothing. Each role here gets one realistic
prompt at the token limit the router actually gives that role, and the report shows
whether content came back, how many of the tokens were reasoning, and what to change.

This is the check that would have caught change-signals' synthesis fault on day one
(2026-12-06: 1,024 tokens, 51 of 52 replies empty).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from dotenv import load_dotenv

import fast_path
import remote

ROOT = Path(__file__).resolve().parent


def roles(settings):
    """(role, model, max_tokens, prompt) for every model the router calls."""
    answer = fast_path.build_answer_prompt("Return the number of vowels in the text.", "def solve(text: str) -> int:",
                                           ["probe before seating"])
    synthesis = fast_path.build_synthesis_prompt(
        "Return true if the change between two versions of a page only moves dates or reorders the same lines.",
        "def solve(page_kind, removed, added):")
    probe = fast_path.build_probe_prompt("Return the number of vowels in the text.", "def solve(text: str) -> int:", 3)
    out = [("race answer", m, settings["answer_max_tokens"], answer) for m in settings["race_models"]]
    out.append(("code writer", settings["synthesis_model"], settings["synthesis_max_tokens"], synthesis))
    if settings.get("probe_enabled"):
        out.append(("edge-case probes", settings["probe_model"], settings["probe_max_tokens"], probe))
    return out


def verdict(result, max_tokens):
    if result.success:
        share = (result.reasoning_tokens or 0) / max_tokens
        if share >= 0.5:
            return f"OK, but reasoning used {share:.0%} of the budget: raise max_tokens before longer tasks"
        return "OK"
    if result.error == remote.OPENROUTER_EMPTY_CONTENT:
        return f"EMPTY: {result.error_detail}"
    return f"FAILED: {result.error}"


def main():
    load_dotenv(ROOT / ".env")
    api_key = os.getenv("OPENROUTER_API_KEY")
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))["remote"]
    settings = json.loads((ROOT / "config_fast_path.json").read_text(encoding="utf-8"))["fast_path"]
    print(f"{'role':<17} {'model':<34} {'max':>6} {'reason':>7} {'out':>6} {'ms':>6}  verdict")
    worst = 0
    for role, model, max_tokens, prompt in roles(settings):
        result = remote.generate(prompt, {**config, "model": model, "max_tokens": max_tokens}, api_key)
        line = verdict(result, max_tokens)
        worst = max(worst, 0 if line == "OK" else 1 if line.startswith("OK") else 2)
        print(f"{role:<17} {model:<34} {max_tokens:>6} {result.reasoning_tokens or 0:>7} "
              f"{result.completion_tokens or 0:>6} {result.total_ms or 0:>6.0f}  {line}")
    return worst


if __name__ == "__main__":
    raise SystemExit(main() == 2)
