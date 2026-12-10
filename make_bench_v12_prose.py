"""Write the prose for ``fast_path_planned_bench_v12.py``. Makes provider calls.

One call per job shape to a model outside the race roster asks for short
English messages for every label of that shape's reading step. The replies are
kept verbatim in ``fast_path_planned_bench_v12_prose.json``, which this script
never overwrites. The hand check against the planted labels is recorded in the
same file's ``excluded`` list afterwards, before any rule or model reads them.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import fast_path
from fast_path_planned_bench_v12 import PROSE_PATH, SHAPES
import remote

WRITER_MODEL = "mistralai/mistral-large-4-0"
PER_LABEL = 12

CONTEXT = {
    "bike_service": ("short messages from a cyclist booking their bike in at a repair shop, saying how much "
                     "servicing they want", {
        "check": "just a quick safety check, nothing more",
        "standard": "an ordinary regular service, more than a check but not a full overhaul",
        "full": "a full service or complete overhaul, the most thorough option"}),
    "bin_collection": ("short messages from a customer arranging bin collections, saying who the bins are for", {
        "household": "an ordinary home or family household",
        "business": "a shop, office, restaurant or other business",
        "charity": "a registered charity or charitable organisation"}),
    "parking_permit": ("short messages from someone applying for a parking permit, saying who they are", {
        "resident": "they live on the street or in the permit zone",
        "visitor": "they are visiting someone or are a guest, not living there",
        "blue_badge": "they hold a blue badge for disabled parking"}),
    "language_course": ("short messages from someone enquiring about a language course, saying how they want to "
                        "be taught", {
        "group": "taught in person in a class with other learners",
        "private": "one-to-one or private lessons with a tutor in person, just for them",
        "online": "lessons taken online over video, not in person"}),
}


def build_prompt(shape):
    what, meanings = CONTEXT[shape]
    labels = "\n".join(f"- {label}: {meaning}" for label, meaning in meanings.items())
    keys = ", ".join(json.dumps(label) for label in meanings)
    return (
        f"Write short messages for a test set. The messages are {what}.\n\n"
        f"Write {PER_LABEL} different messages for each of these labels:\n{labels}\n\n"
        "Each message is one to three sentences of natural English, as a real person would write it. "
        "Vary the wording, length and style. A careful reader must be able to tell which label a "
        "message belongs to, and it must not fit any other label.\n\n"
        f"Reply with JSON only, no code fence: an object with the keys {keys}, each mapping to an array "
        f"of {PER_LABEL} strings."
    )


def main():
    if PROSE_PATH.exists():
        raise SystemExit(f"{PROSE_PATH.name} exists; it is never overwritten")
    remote_config = json.loads(Path("config.json").read_text(encoding="utf-8"))["remote"]
    # The writer reasons before answering; 8192 tokens ran out on one shape.
    config = {**remote_config, "model": WRITER_MODEL, "max_tokens": 32000, "timeout_seconds": 600}
    api_key = os.environ["OPENROUTER_API_KEY"]
    partial = PROSE_PATH.with_name(PROSE_PATH.name + ".partial")
    texts, prompts = {}, {}
    if partial.exists():
        saved = json.loads(partial.read_text(encoding="utf-8"))
        texts, prompts = saved["texts"], saved["prompts"]
    for shape, values in ((s["name"], s["reading"][2]) for s in SHAPES):
        if shape in texts:
            continue
        prompts[shape] = build_prompt(shape)
        for attempt in range(3):
            result = remote.generate(prompts[shape], config, api_key)
            if not result.success:
                # A provider failure is retried; the prompt never changes.
                print(f"{shape}: attempt {attempt + 1} failed: {result.error}")
                continue
            try:
                reply = fast_path.strict_json(fast_path._unfence(result.text))
            except ValueError:
                continue
            if (isinstance(reply, dict) and set(reply) == set(values)
                    and all(isinstance(v, list) and v and all(isinstance(t, str) and t.strip() for t in v)
                            for v in reply.values())):
                texts[shape] = {label: [t.strip() for t in reply[label]] for label in values}
                break
        else:
            raise SystemExit(f"{shape}: no usable reply")
        print(shape, {label: len(v) for label, v in texts[shape].items()})
        partial.write_text(json.dumps({"texts": texts, "prompts": prompts}, ensure_ascii=False), encoding="utf-8")
    partial.unlink(missing_ok=True)
    PROSE_PATH.write_text(json.dumps({
        "writer_model": WRITER_MODEL, "per_label": PER_LABEL, "prompts": prompts,
        "texts": texts, "excluded": [], "hand_check": None,
    }, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", PROSE_PATH.name)


if __name__ == "__main__":
    main()
