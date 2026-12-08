"""Write the prose for ``fast_path_planned_bench_v14.py``. Makes provider calls.

One call per job shape to a model outside the race roster asks for short
English messages for every label of that shape's reading step. The replies are
kept verbatim in ``fast_path_planned_bench_v14_prose.json``, which this script
never overwrites. The hand check against the planted labels is recorded in the
same file's ``excluded`` list afterwards, before any rule or model reads them.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import fast_path
from fast_path_planned_bench_v14 import PROSE_PATH, SHAPES
import remote

WRITER_MODEL = "mistralai/mistral-large-4-0"
PER_LABEL = 12

CONTEXT = {
    "boat_hire": ("short messages from someone hiring a boat on a lake, saying which boat they want", {
        "rowing": "a rowing boat they row themselves with oars",
        "motor": "a small motor boat with an engine",
        "pedalo": "a pedalo they pedal"}),
    "storage_unit": ("short messages from someone renting a self-storage unit, saying who they are", {
        "personal": "a private person storing their own household things",
        "business": "a company or business storing stock, files or equipment",
        "student": "a student storing their things, for example over the summer between terms"}),
    "dog_walking": ("short messages from a dog owner booking a dog walker, saying what kind of service they want", {
        "solo": "one-to-one walks with only their own dog or dogs",
        "group": "walks in a group together with other people's dogs",
        "puppy": "short home visits for a young puppy, not a full walk"}),
    "piano_tuning": ("short messages from a customer booking a piano technician, saying what piano they have", {
        "upright": "an upright piano that stands against a wall",
        "grand": "a grand or baby grand piano",
        "digital": "a digital or electric piano or keyboard"}),
    "wedding_flowers": ("short messages from a couple ordering wedding flowers, saying the style they want", {
        "classic": "classic, traditional flowers such as roses and white blooms",
        "seasonal": "whatever flowers are in season, locally grown",
        "luxury": "lavish, premium, high-end flowers with no expense spared"}),
    "gym_membership": ("short messages from someone joining a gym, saying when or how they will use it", {
        "offpeak": "they only go at quiet off-peak times, such as daytime on weekdays",
        "anytime": "they want to go at any time, including evenings and weekends",
        "student": "they are a student with a student card"}),
    "carpet_cleaning": ("short messages from a customer booking carpet cleaning, saying how dirty the carpets are", {
        "light": "a light freshen-up of carpets in fairly good condition",
        "heavy": "heavily soiled carpets with ground-in dirt or stains, but not from pets",
        "pet": "pet stains, pet accidents or pet odours"}),
    "tyre_fitting": ("short messages from a customer booking new tyres, saying what vehicle they drive", {
        "car": "an ordinary car",
        "van": "a van, for example a transit or delivery van",
        "motorbike": "a motorbike or scooter"}),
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
