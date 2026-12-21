"""Why does a racer come back empty? Send it bank weeks with the race's own prompt and call
settings, and print each reply's finish reason and token counts (no answer text).

    BANK_WEEKLY_COMBINED=combined_all.csv BANK_WEEKLY_CATEGORIES=categories_all.csv \\
    BANK_WEEKLY_FIRST_DAY=2025-03-07 BANK_WEEKLY_WEEKS=92 OPENROUTER_API_KEY=sk-or-v1-dummy \\
    python check_empty_racer.py --model MODEL --weeks 0 1 2 --max-tokens 4096 \\
        --output real_tasks/private/empty_racer_check.jsonl

Each row of ``--output`` holds the week, the settings and the reply's metadata, and whether
its parsed answer equals the gold (the answer text is kept there too, so the file belongs in
``real_tasks/private/``). Printed: counts, finish reasons and token counts only.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import bank_weekly_bench
import fast_path
import planner
import remote
import sandbox

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", required=True)
    parser.add_argument("--weeks", type=int, nargs="+", required=True)
    parser.add_argument("--max-tokens", type=int, required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    shape = bank_weekly_bench.SHAPES[0]
    instances = bank_weekly_bench.stream(shape)
    golds = bank_weekly_bench.gold(shape, instances)
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))["remote"]
    config = {**config, "model": args.model, "max_tokens": args.max_tokens}
    with output.open("a", encoding="utf-8") as handle:
        for week in args.weeks:
            inputs = instances[week][0]
            prompt = planner.build_task_prompt(shape["description"], inputs)
            result = remote.generate(prompt, config, os.environ["OPENROUTER_API_KEY"])
            valid, value = fast_path.parse_answer(result.text) if result.success else (False, None)
            right = valid and sandbox.canonical(value) == sandbox.canonical(golds[week]["summary"])
            meta = result.metadata()
            handle.write(json.dumps({"week": week, "max_tokens": args.max_tokens, "valid": valid,
                                     "right": right, "value": value, "meta": meta}) + "\n")
            print(json.dumps({"week": week, "max_tokens": args.max_tokens, "success": result.success,
                              "error": result.error, "finish_reason": result.finish_reason,
                              "completion_tokens": result.completion_tokens,
                              "reasoning_tokens": result.reasoning_tokens, "valid": valid, "right": right,
                              "seconds": round((result.total_ms or 0) / 1000, 1), "cost": result.cost}))


if __name__ == "__main__":
    main()
