"""Write the job once: the multi-step path.

A request is a plain-language task description plus named inputs
(``fast_path_task_v1``, as for ``planner.PlanningRouter``). Per task template:

1. Until a program is adopted, each request is answered by racing the whole
   task across the roster; agreed answers become job examples, by the same
   rule the planner uses.
2. Once ``plan_examples`` examples exist, one model call (``planner_model``)
   writes the whole job from the description and one request's inputs (no
   answer is shown): a list of reading steps, each a short judgement with a
   fixed label set, and one Python function ``solve(inputs, readings)`` that
   does everything else. A reading is over one text input, or over every item
   of a list of texts (or of a text field of a list of objects), giving one
   label or a list of labels.
3. The program is run on the stored examples, its readings raced exactly as
   the planner races judgement steps. With ``program_probes`` set, it must
   also reproduce the race's agreed answers on up to that many edge-case jobs
   proposed by ``probe_model``. It is adopted only if it reproduces every
   agreed answer. At most ``max_plan_attempts`` programs are tried.

With ``write_early`` set, the first program is written (and probed) as soon as
a template is first seen, in parallel with the race; it is tried against the
examples the moment they exist. This shortens the start-up under live traffic.

Afterwards each request races only the readings, in parallel, and runs the
code in the sandbox. A ``plan_audit_rate`` sample is checked against a fresh
whole-task race (25% by default since 2026-12-07); an agreed mismatch drops the
program, and the caught case joins the examples every later program must
reproduce, so a rewrite with the same bug is not adopted. No model judges the
code: adoption is by execution, as everywhere else in this project. With a
``store_dir``, templates and programs are kept on disk between processes.

This superseded the planning router as the multi-step path after the
write-once experiments of 2026-11-18 (README, "Write the job once").
"""

from __future__ import annotations

from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, as_completed, wait
import contextlib
import copy
import decimal
import hashlib
import json
import os
from pathlib import Path
import threading
import time
import uuid

try:
    import fcntl
except ImportError:  # not on Windows: saves fall back to a lock file
    fcntl = None

import fast_path
import planner
import rule_probes
import sandbox
from shadow import should_shadow

PROGRAM_ROUTE = "program"
FALLBACK_ROUTE = "fallback"   # program answer was flagged; served from a decided race (flag_fallback)
REVIEW_ROUTE = "needs_review"  # program answer was flagged; returned as provisional (flag_fallback: "review")
HELD_ROUTE = "held_audit"  # probation_hold: the audit found the held program answer wrong; its answer was served
READING_KEYS = {"id", "input", "spec", "labels"}
READING_OPTIONAL = {"each", "field"}


def build_program_prompt(description, inputs):
    modules = ", ".join(sandbox.ALLOWED_MODULES)
    lines = [
        "Write a program that carries out the task below.",
        "",
        f"Task: {description}",
        "",
        "Inputs (names and one example of their values):",
    ]
    lines += [f"- {name} (JSON): {json.dumps(value)}" for name, value in inputs.items()]
    lines += [
        "",
        "Split the work in two:",
        "- \"readings\": the parts that need reading meaning from prose (tone, topic, intent, language, "
        "which place or thing a text refers to, and so on). Each reading takes exactly one input and "
        "returns one label from a fixed list. Use as few as possible, none if code can do everything. "
        "If the input is a list of texts, add \"each\": true, and if it is a list of objects whose text "
        "is under one key, add \"each\": true and \"field\": \"<that key>\": the reading is then made "
        "on every item and gives a list of labels in item order.",
        "- \"code\": Python source defining solve(inputs, readings), where inputs is a dict of the "
        "inputs above and readings maps each reading's id to its label (or list of labels). It must "
        "return the task's final result in exactly the requested form and do everything else: parsing, "
        "arithmetic, counting, rounding, lookups and formatting.",
        "",
        f"Code rules: pure Python; you may import only {modules}; no classes, no file or network access, "
        "no names beginning with an underscore; helper functions are allowed.",
        "",
        "Reply with JSON only, no code fence: {\"readings\": [{\"id\": \"<letters, digits, underscores>\", "
        "\"input\": \"<input name>\", \"spec\": \"<precise instruction that names the exact labels>\", "
        "\"labels\": [\"...\"]}], \"code\": \"<python source>\"}",
    ]
    return "\n".join(lines)


def build_repair_prompt(description, inputs, program, failures):
    """The program prompt, plus the program a rewrite produced and the trial examples
    it got wrong (rewrite_repairs, rule probes V25)."""
    lines = [build_program_prompt(description, inputs), "",
             "A program written for this task gave wrong results on worked examples. The program:",
             json.dumps({"readings": program["readings"], "code": program["code"]}), "",
             "The examples it got wrong:"]
    for failure in failures:
        got = (f"it returned {json.dumps(failure['got'])}" if failure.get("ok")
               else f"it failed: {failure.get('error') or 'no result'}")
        lines.append(f"- inputs (JSON): {json.dumps(failure['inputs'])}; its readings gave "
                     f"{json.dumps(failure.get('readings'))}; expected {json.dumps(failure['expected'])}; {got}")
    lines += ["", "Write a corrected program, in the same reply format. Keep what it does right and change "
              "what gave these results. It must work for every input, not only these: do not special-case them."]
    return "\n".join(lines)


def _texts(reading, inputs):
    """The texts a reading is made on: one string, or a list for ``each``."""
    value = inputs[reading["input"]]
    if not reading.get("each"):
        return value if isinstance(value, str) else None
    if not isinstance(value, list):
        return None
    field = reading.get("field")
    items = [item.get(field) if (field and isinstance(item, dict)) else item for item in value]
    return items if all(isinstance(item, str) for item in items) else None


def parse_program(text, inputs):
    """Return ``(program, None)`` or ``(None, reason)``."""
    try:
        value = fast_path.strict_json(fast_path._unfence(text))
    except (ValueError, TypeError, RecursionError):
        return None, "PROGRAM_NOT_JSON"
    if not isinstance(value, dict) or set(value) != {"readings", "code"}:
        return None, "PROGRAM_FIELDS_MISMATCH"
    if not isinstance(value["code"], str) or not value["code"].strip():
        return None, "PROGRAM_CODE_MISSING"
    readings, seen = value["readings"], set()
    if not isinstance(readings, list):
        return None, "PROGRAM_READINGS_INVALID"
    for reading in readings:
        if (not isinstance(reading, dict) or not READING_KEYS <= set(reading)
                or set(reading) - READING_KEYS - READING_OPTIONAL
                or not isinstance(reading["id"], str) or not reading["id"].isidentifier()
                or reading["id"] in seen or reading["input"] not in inputs
                or not isinstance(reading["spec"], str) or not reading["spec"].strip()
                or not isinstance(reading["labels"], list) or not reading["labels"]
                or not all(isinstance(label, str) for label in reading["labels"])
                or ("field" in reading and not isinstance(reading["field"], str))
                or _texts(reading, inputs) is None):
            return None, "PROGRAM_READINGS_INVALID"
        seen.add(reading["id"])
    accepted, reason = sandbox.check_source(fast_path._unfence(value["code"]) + "\n")
    if not accepted:
        return None, f"PROGRAM_CODE_REJECTED:{reason}"
    return {"readings": readings, "code": fast_path._unfence(value["code"]) + "\n"}, None


def build_job_probe_prompt(description, inputs, fixed, limit):
    lines = [
        "List edge-case inputs for testing a program that carries out the task below.",
        "",
        f"Task: {description}",
        "",
        "One example of the inputs:",
    ]
    lines += [f"- {name} (JSON): {json.dumps(value)}" for name, value in inputs.items()
              if name not in fixed]
    lines += [
        "",
        f"Give up to {limit} different input sets, each valid under the task's description and in the "
        "same format as the example. Each should test a case a careless program could get wrong: "
        "rounding at exactly half, ties, empty or single-item lists, values exactly on a threshold the "
        "task mentions, zero amounts, and any special case the task names. Keep each set small.",
        "",
        "Reply with one JSON array of objects, each with exactly the keys "
        + ", ".join(json.dumps(n) for n in inputs if n not in fixed) + ". Reply with the JSON only.",
    ]
    return "\n".join(lines)


def _places(value):
    """Decimal places a number is written with (``10.125``: 3; ``3.0`` and ``7``: 0)."""
    if isinstance(value, bool) or not isinstance(value, float):
        return 0
    return max(0, -decimal.Decimal(repr(value)).normalize().as_tuple().exponent)


def _finest(value):
    """The most decimal places among a value's numbers, or None when it holds none."""
    numbers = set()
    rule_probes._collect(value, numbers, set())
    return max((_places(v) for v in numbers), default=None)


def parse_job_probes(text, inputs, fixed, limit, same_precision=False):
    """Valid, distinct probe input sets of the example's shape, prose inputs
    filled in from the example. With ``same_precision`` (``job_probe_same_precision``),
    a set with a number written more finely than any number of the example is dropped:
    the task's real inputs never hold it, and the race and a program may round it
    differently (bank weekly V3: a half-penny probe rejected a program right on every
    real week, and the program adopted next rounded the same way)."""
    try:
        value = fast_path.strict_json(fast_path._unfence(text))
    except (ValueError, TypeError, RecursionError):
        return []
    if not isinstance(value, list):
        return []
    wanted = {n for n in inputs if n not in fixed}
    kinds = {n: planner.JSON_TYPE_NAMES.get(type(v)) for n, v in inputs.items()}
    finest = _finest({n: inputs[n] for n in wanted}) if same_precision else None
    probes, seen = [], set()
    for item in value:
        if not isinstance(item, dict) or set(item) != wanted:
            continue
        if any(planner.JSON_TYPE_NAMES.get(type(item[n])) != kinds[n] for n in wanted):
            continue
        if finest is not None and (_finest(item) or 0) > finest:
            continue
        probe = {n: (inputs[n] if n in fixed else item[n]) for n in inputs}
        key = sandbox.canonical(probe)
        if key not in seen:
            seen.add(key)
            probes.append(probe)
    return probes[:limit]


def _new_record(request):
    return {"template": request.template, "description": request.description,
            "input_names": sorted(request.inputs), "examples": [], "program": None,
            "candidate": None, "attempts": [], "demotions": [], "disagreements": 0, "jobs": 0}



def _with_counterexamples(examples, counterexamples):
    """``examples`` followed by any audit-caught cases not already among them."""
    out = list(examples)
    seen = {sandbox.canonical(e["inputs"]) for e in out}
    for case in counterexamples:
        if sandbox.canonical(case["inputs"]) not in seen:
            out.append(case)
            seen.add(sandbox.canonical(case["inputs"]))
    return out

def _providers(answers):
    """How many providers gave ``answers``: the part of each model's name before ``/``."""
    return len({str(answer.get("model") or "").split("/")[0] for answer in answers})


def _now():
    """Wall-clock seconds, to the millisecond, for timing records (rule probes V11)."""
    return round(time.time(), 3)


# ---- saving a record shared by processes (task-path smoke test V5) ------------
#
# ``main.py --task-json`` runs each job in its own process. Each loads the task record
# when its job starts and saves it as it goes, so a process that started earlier could
# overwrite what another saved meanwhile: an adoption undone, a dropped program back,
# counts and examples lost. A save now takes a lock, reads the record on disk and merges
# in only what this process changed since it last loaded or saved it.
#
# Task-path smoke test V6: a write in progress was known only to its own process, so
# processes whose jobs overlapped each wrote a program (V5: 3 adoptions within 3.2 s). A
# process now claims the writing in the record first (``write_claim``), under the same
# lock; a process that finds another's live claim does not write. The claim expires after
# ``write_claim_seconds``, in case its process dies. An adoption is also decided on the
# record as merged with the disk, so a program adopted meanwhile by another process is
# kept and this one is recorded ``NOT_NEEDED``.

_MISSING = object()


def _identity(value):
    """A dict with a ``sha256`` (a program) is one thing: two different ones are not
    merged field by field."""
    return ("dict", value.get("sha256")) if isinstance(value, dict) else ("other", None)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def merge_record(base, mine, theirs):
    """Three-way merge of a saved task record: ``base`` as this process last loaded or
    saved it, ``mine`` as it is in memory now, ``theirs`` as it is on disk. Returns the
    merged value; dicts and lists of ``mine`` are updated in place, so objects this
    process still holds (the program, an audit's log entry) stay in the record.
    - A program changed into another (or into none) by one side is taken from that side,
      so a drop or an adoption is never undone. If both changed it, a program is kept
      over none, and otherwise this process's.
    - Numbers changed by both add both changes (counts).
    - Lists only grow, so each side's new items are kept, the other's first. Lists of
      strings (``checks_pending``) take each side's additions and removals.
    - Anything else changed by both is this process's."""
    if base is _MISSING:
        base = {} if isinstance(mine, dict) else [] if isinstance(mine, list) else 0 if _is_number(mine) else None
    if isinstance(mine, dict) or isinstance(theirs, dict):
        ib, im, it = _identity(base), _identity(mine), _identity(theirs)
        if im == it and im[0] == "dict":
            known = base if ib == im else {}
            for key, value in theirs.items():
                mine[key] = merge_record(known.get(key, _MISSING), mine[key], value) if key in mine else value
            return mine
        if im == ib:
            return theirs
        if it == ib:
            return mine
        return theirs if mine is None and theirs is not None else mine
    if isinstance(mine, list) and isinstance(theirs, list):
        known = base if isinstance(base, list) else []
        if all(isinstance(x, str) for x in known + mine + theirs):
            removed = set(known) - set(mine)
            added = [x for x in mine if x not in known and x not in theirs]
            mine[:] = [x for x in theirs if x not in removed] + added
            return mine
        n = len(known)
        if len(mine) < n or len(theirs) < n:
            return mine
        head = [merge_record(known[i], mine[i], theirs[i]) for i in range(n)]
        theirs_new = theirs[n:]
        mine[:] = head + theirs_new + [x for x in mine[n:] if x not in theirs_new]
        return mine
    if _is_number(mine) and _is_number(theirs):
        start = base if _is_number(base) else 0
        if mine == start:
            return theirs
        if theirs == start:
            return mine
        return theirs + (mine - start)
    return theirs if mine == base else mine


@contextlib.contextmanager
def _file_lock(path):
    """An exclusive lock between processes, held while a record is read, merged and
    written."""
    if fcntl is not None:
        with open(path, "a+") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)
        return
    deadline = time.monotonic() + 10.0
    while True:
        try:
            descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            if time.monotonic() > deadline:  # a holder that died: go ahead
                descriptor = None
                break
            time.sleep(0.01)
    try:
        yield
    finally:
        if descriptor is not None:
            os.close(descriptor)
            with contextlib.suppress(OSError):
                os.remove(path)


def _when_all_done(futures, fn):
    """Call ``fn()`` once every future in ``futures`` is done, without waiting here.
    It runs in the thread that finishes the last future (or here, if all are done)."""
    lock = threading.Lock()
    left = [len(futures)]

    def done(_):
        with lock:
            left[0] -= 1
            last = left[0] == 0
        if last:
            fn()

    if not futures:
        fn()
    for future in futures:
        future.add_done_callback(done)


class WriteOnceRouter:
    def __init__(self, router, store_dir=None):
        self.router = router
        self.settings = router.settings
        self.store_dir = Path(store_dir) if store_dir else None
        self._records = {}
        self._busy = {}  # template -> "writing" | "early"; not persisted
        self._width = {}  # reading key -> agreement streak and wins (adaptive_width)
        self._lock = threading.RLock()
        # ``fast_adoption``: under back-to-back arrival each observation holds a worker until every
        # racer answers, and writing a program held one for 5 to 9 s more, so 4 workers queued the
        # agreed examples a program needs. Fast adoption gives observation 16 workers and writes
        # programs on a pool of their own.
        fast = bool(self.settings.get("fast_adoption"))
        self._background = ThreadPoolExecutor(max_workers=16 if fast else 4)
        self._writer = ThreadPoolExecutor(max_workers=4, thread_name_prefix="program-writer") if fast else None
        self._readers = ThreadPoolExecutor(max_workers=8)
        self._items = ThreadPoolExecutor(max_workers=32)
        self._parallel = ThreadPoolExecutor(max_workers=8)  # programs run alongside a race (race_alongside)
        self._pending = []
        self._queue_log = []  # background tasks: kind, template, submitted, started, finished
        self._unsettled = {}  # quorum audits still waiting for every racer: id -> (futures, settle, settled)
        self._bases = {}  # template -> the record as last loaded or saved (merging saves)
        self._holder = f"{os.getpid()}-{uuid.uuid4().hex[:8]}"  # this router, in a claim on writing

    # ---- store ----------------------------------------------------------

    def _record(self, request):
        with self._lock:
            record = self._records.get(request.template)
            if record is None and self.store_dir is not None:
                path = self.store_dir / f"{request.template}.json"
                try:
                    record = json.loads(path.read_text("utf-8"))
                except (OSError, ValueError):
                    record = None
            created = record is None
            if created:
                record = _new_record(request)
            self._records[request.template] = record
            self._bases.setdefault(request.template, copy.deepcopy(record))
            if created:
                self._save(request.template)
            return record, created

    def _save(self, template, decide=None):
        """Save the record, merged with what other processes saved meanwhile. ``decide``,
        if given, is called with the merged record under the lock between processes,
        before it is written, and its result returned: a choice made on the record as it
        stands on disk (a claim on writing, an adoption). With no store it is called with
        the record in memory."""
        if self.store_dir is None:
            if decide is None:
                return None
            with self._lock:
                return decide(self._records[template])
        with self._lock:
            self.store_dir.mkdir(parents=True, exist_ok=True)
            path = self.store_dir / f"{template}.json"
            with _file_lock(path.with_suffix(".lock")):
                try:
                    disk = json.loads(path.read_text("utf-8"))
                except (OSError, ValueError):
                    disk = None
                record = self._records[template]
                # a claim on writing changes only here, under this lock, so the one on disk
                # is current: it is not merged
                claim = record.pop("write_claim", _MISSING)
                if disk is not None and template in self._bases:
                    # another process may have saved since this one loaded or last saved
                    merge_record(self._bases[template], record, disk)
                if disk is not None and ("write_claim" in disk or claim is not _MISSING):
                    record["write_claim"] = copy.deepcopy(disk.get("write_claim"))
                elif claim is not _MISSING:
                    record["write_claim"] = claim
                result = decide(record) if decide is not None else None
                temporary = path.with_name(f"{path.stem}.{os.getpid()}.{threading.get_ident()}.tmp")
                temporary.write_text(json.dumps(record, indent=1), encoding="utf-8")
                os.replace(temporary, path)
                self._bases[template] = copy.deepcopy(record)
                return result

    def _claim_write(self, template, ready):
        """Claim the writing of a program in the task record that processes share. Returns
        the claim, or ``None`` if the record, as merged with the disk, is no longer
        ``ready`` for a write or another process holds a live claim (recorded in
        ``write_claim_skips``). With no store, or ``write_claim_seconds`` 0, returns ``{}``:
        no claim is needed, and nothing is recorded."""
        seconds = self.settings.get("write_claim_seconds", 0)
        if self.store_dir is None or not seconds:
            return {}

        def decide(record):
            if not ready(record):
                return None
            now = _now()
            held = record.get("write_claim")
            if held and held.get("holder") != self._holder and held.get("expires", 0) > now:
                record.setdefault("write_claim_skips", []).append(
                    {"at": now, "by": self._holder, "holder": held.get("holder")})
                return None
            claim = {"holder": self._holder, "claimed": now, "expires": round(now + seconds, 3)}
            if held and held.get("holder") != self._holder:
                claim["took_over"] = held  # its process died, or wrote for longer than the claim
            record["write_claim"] = copy.deepcopy(claim)  # the caller's copy stays as claimed
            return claim
        return self._save(template, decide)

    def _release_write(self, template, claim):
        """Clear this router's claim on writing, unless another process has taken it over."""
        if not claim:
            return

        def decide(record):
            held = record.get("write_claim") or {}
            if held.get("holder") == claim["holder"] and held.get("claimed") == claim["claimed"]:
                record["write_claim"] = None
        self._save(template, decide)

    # ---- hot path -------------------------------------------------------

    def handle(self, request):
        if not isinstance(request, planner.TaskRequest):
            request = planner.TaskRequest.from_mapping(request)
        started = time.perf_counter()
        record, created = self._record(request)
        early = None
        with self._lock:
            program = record["program"]
        if created and program is None and self.settings.get("write_early"):
            with self._lock:
                self._busy[request.template] = "early"
            self._submit(self._early, request)
        if program is not None and self.settings.get("race_alongside"):
            served = self._alongside(request, program, record, started)
            if served is not None:
                return served
            program = None  # neither side produced an answer: fall through to a plain race
        hold = check_hold = False
        if program is not None:
            with self._lock:
                hold = self._holds(program)
                check_hold = self._holds_for_check(request.template, program)
            if hold or check_hold:
                # the answer will wait for the audit, so its race starts with the program
                early = self.router.start_prompt_race(
                    planner.build_task_prompt(request.description, request.inputs))
            ok, value, readings, uncertain = self.run_program_flagged(program, request.inputs)
            if ok:
                with self._lock:
                    record["jobs"] += 1
                    # probation: every answer of a newly adopted program is audited until it has
                    # served ``probation_jobs`` answers; after that, the ``plan_audit_rate`` sample.
                    program["served"] = program.get("served", 0) + 1
                    on_probation = (self._probation_left(program) if self.settings.get("probation_confirmed")
                                    else program["served"] <= self.settings.get("probation_jobs", 0))
                request_id = str(uuid.uuid4())
                if on_probation or check_hold or should_shadow(
                        request_id, self.settings.get("plan_audit_rate", 0.0), self.settings.get("audit_salt", "")):
                    futures = early if early is not None else self.router.start_prompt_race(
                        planner.build_task_prompt(request.description, request.inputs))
                    if (on_probation and hold) or check_hold:
                        return self._held(request, started, futures, value, program["sha256"], readings,
                                          uncertain, check_pending=check_hold)
                    self._submit(self._audit, request, futures, value, program["sha256"])
                rule = self.settings.get("flag_fallback")
                if uncertain and rule == "review":
                    # no retry and no extra time: the answer is returned, marked for review
                    return self._finish(started, value, REVIEW_ROUTE, None, readings, True)
                if uncertain and rule:
                    # Phase B: a flagged program answer is not served; a whole-task race decides instead
                    decided = fast_path.decide(self.router.start_prompt_race(
                        planner.build_task_prompt(request.description, request.inputs)), rule)
                    if decided["ok"]:
                        result = self._finish(started, decided["value"], FALLBACK_ROUTE, decided["model"],
                                              readings, decided["uncertain"])
                        result["program_value"] = value
                        return result
                return self._finish(started, value, PROGRAM_ROUTE, None, readings, uncertain)
        futures = early if early is not None else self.router.start_prompt_race(
            planner.build_task_prompt(request.description, request.inputs))
        model, value, uncertain, disagreed = self._race_answer(futures)
        self._submit(self._observe, request, futures)
        if model is None:
            return self._finish(started, None, planner.NO_ANSWER, None, None)
        result = self._finish(started, value, planner.RACE_ROUTE, model, None, uncertain)
        if disagreed:
            result["disagreed"] = True  # the race's first two answers differed
        return result

    def _alongside(self, request, program, record, started):
        """``race_alongside``: start the whole-task race and the program together and
        serve whichever first gives an answer worth trusting: the program's, if no
        reading was flagged, or the race's, once two racers agree. If neither is
        trusted when everything has finished, serve the program's flagged answer
        (or the race's majority if the program failed), marked uncertain. Racers
        still running when an answer is served finish in the background.
        Returns None only if nothing answered."""
        race = self.router.start_prompt_race(planner.build_task_prompt(request.description, request.inputs))
        program_future = self._parallel.submit(self.run_program_flagged, program, request.inputs)
        pending, votes, flagged = set(race) | {program_future}, {}, None
        while pending:
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            for future in done:
                if future is program_future:
                    ok, value, readings, uncertain = future.result()
                    if ok and not uncertain:
                        with self._lock:
                            record["jobs"] += 1
                        return self._finish(started, value, PROGRAM_ROUTE, None, readings, False)
                    if ok:
                        flagged = (value, readings)
                    continue
                answer = future.result()
                if not answer["valid"]:
                    continue
                key = sandbox.canonical(answer["value"])
                count, value, model = votes.get(key, (0, answer["value"], answer["model"]))
                votes[key] = (count + 1, value, model)
                if count + 1 >= 2:
                    return self._finish(started, value, planner.RACE_ROUTE, model, None, False)
        if flagged is not None:
            if self.settings.get("flag_fallback") == "review":
                return self._finish(started, flagged[0], REVIEW_ROUTE, None, flagged[1], True)
            return self._finish(started, flagged[0], PROGRAM_ROUTE, None, flagged[1], True)
        if votes:
            count, value, model = max(votes.values(), key=lambda v: v[0])
            return self._finish(started, value, planner.RACE_ROUTE, model, None, True)
        return None

    def _race_answer(self, futures):
        """First valid whole-task answer; with ``uncertainty_gate``, see ``_gate_answer``.
        With ``decision: "majority"``, wait for every racer and take the majority.
        Returns ``(model, value, uncertain, disagreed)``: ``disagreed``, the gate's first
        two answers differed."""
        if self.settings.get("decision") == "majority":
            d = fast_path.decide(futures, "majority")
            return d["model"] if d["ok"] else None, d["value"], d["uncertain"], False
        if not self.settings.get("uncertainty_gate"):
            model, value = fast_path.FastPathRouter._first_valid(futures)
            return model, value, False, False
        return self._gate_answer(future.result() for future in as_completed(futures))

    def _gate_answer(self, answers):
        """``uncertainty_gate`` on the race's ``answers``, in the order they come: serve the
        first valid answer, once a second has come; if the two differ, the answer is
        flagged uncertain. With ``race_third_on_disagree`` (2026-12-13) a third valid
        answer is then waited for: if it gives either earlier value, that value is served,
        not flagged, two racers agreeing on it; if not, the first is served, flagged, as
        before. In task-path smoke tests V1 to V16 the first two answers differed in 4 of
        205 races, and 3 times the first, the one served, was wrong; in V16 the third
        answer came 0.02 s after the second. Learning is unchanged: an example still
        needs every racer to agree. With ``race_agree_across_providers`` see
        ``_gate_across``; with ``race_split_needs_three``, ``_settle_split``.

        ``race_needs_three`` (after bank weekly V11): every race is settled as a split one
        is, by three agreeing answers (from two providers, with
        ``race_agree_across_providers``), not only once two differ. In V11 the first two
        racers, from two providers, missed the same row, and the race served it unflagged
        0.7 s before the first of three right answers. It takes the place of the other
        rules. With fewer than three valid answers the first is served, flagged. Returns
        ``(model, value, uncertain, disagreed)``."""
        answers = iter(answers)  # a split hands the rest on to ``_settle_split``
        if self.settings.get("race_needs_three"):
            valid = []
            model, value, uncertain, _ = self._settle_split(
                valid, answers, across=bool(self.settings.get("race_agree_across_providers")))
            return model, value, uncertain, len({sandbox.canonical(a["value"]) for a in valid}) > 1
        if self.settings.get("race_agree_across_providers"):
            return self._gate_across(answers)
        valid = []
        for answer in answers:
            if not answer["valid"]:
                continue
            valid.append(answer)
            if len(valid) == 2:
                if sandbox.canonical(valid[1]["value"]) == sandbox.canonical(valid[0]["value"]):
                    return valid[0]["model"], valid[0]["value"], False, False
                if self.settings.get("race_split_needs_three"):
                    return self._settle_split(valid, answers, across=False)
                if not self.settings.get("race_third_on_disagree"):
                    return valid[0]["model"], valid[0]["value"], True, True
            elif len(valid) == 3:
                third = sandbox.canonical(valid[2]["value"])
                for earlier in valid[:2]:
                    if sandbox.canonical(earlier["value"]) == third:
                        return earlier["model"], earlier["value"], False, True
                return valid[0]["model"], valid[0]["value"], True, True
        if not valid:
            return None, None, False, False
        # one valid answer, or two that differ and no third
        return valid[0]["model"], valid[0]["value"], True, len(valid) == 2

    def _gate_across(self, answers):
        """``race_agree_across_providers`` (2026-12-20, after bank weekly V4): the gate as
        ``_gate_answer``, but two answers settle a value only if their models come from
        different providers (the name before "/"). When two answers from one provider agree,
        whether as the first two or as a third settling a split, the gate waits for the
        next valid answer from another provider. If it gives the same value, that value is
        served, not flagged. If it differs, or none comes, the first answer is served,
        flagged. Answers from the waiting pair's provider are passed over. In bank weekly
        V4 a split was settled by the same provider's second model with the same wrong
        figure, served unflagged; of 25 recorded splits a third racer settled, the 22
        settled across providers were all right."""
        answers = iter(answers)
        valid, pair, disagreed = [], None, False

        def provider(answer):
            return str(answer.get("model") or "").split("/")[0]

        def first(uncertain):
            return valid[0]["model"], valid[0]["value"], uncertain, disagreed

        for answer in answers:
            if not answer["valid"]:
                continue
            valid.append(answer)
            key = sandbox.canonical(answer["value"])
            if pair is not None:  # waiting for another provider to confirm the pair
                if provider(answer) == provider(pair):
                    continue
                if key == sandbox.canonical(pair["value"]):
                    return pair["model"], pair["value"], False, disagreed
                return first(True)
            if len(valid) == 2:
                if key == sandbox.canonical(valid[0]["value"]):
                    if provider(valid[0]) != provider(answer):
                        return valid[0]["model"], valid[0]["value"], False, False
                    pair = valid[0]
                    continue
                disagreed = True
                if self.settings.get("race_split_needs_three"):
                    return self._settle_split(valid, answers, across=True)
                if not self.settings.get("race_third_on_disagree"):
                    return first(True)
            elif len(valid) == 3:
                match = next((e for e in valid[:2] if sandbox.canonical(e["value"]) == key), None)
                if match is None:
                    return first(True)
                if provider(match) != provider(answer):
                    return match["model"], match["value"], False, True
                pair = match
        if not valid:
            return None, None, False, False
        # one valid answer, a split with no third, or a pair from one provider left unconfirmed
        return first(True)

    @staticmethod
    def _settle_split(valid, answers, across):
        """``race_split_needs_three`` (2026-12-24, after bank weekly V7): once the race's first
        two valid answers differ, a value is served unflagged only when three valid answers
        give it, and, with ``across``, from at least two providers. Until then the gate
        keeps reading. If every racer has answered without that, the first answer is
        served, flagged. ``valid`` holds the two that differ; ``answers`` the rest, as
        they come. Replayed on bank weekly V7's 30 weeks, where every racer's answer was
        kept, it served 29 right and 1 wrong flagged, against 27 and 3 for a third racer
        settling the split. It waited a median 3.4 s more on split weeks, at most 10.3 s.
        Returns ``(model, value, uncertain, disagreed)``."""

        def provider(answer):
            return str(answer.get("model") or "").split("/")[0]

        for answer in answers:
            if not answer["valid"]:
                continue
            valid.append(answer)
            key = sandbox.canonical(answer["value"])
            agreeing = [a for a in valid if sandbox.canonical(a["value"]) == key]
            if len(agreeing) >= 3 and (not across or len({provider(a) for a in agreeing}) >= 2):
                return agreeing[0]["model"], agreeing[0]["value"], False, True
        if not valid:  # only with ``race_needs_three``, which starts it from nothing
            return None, None, False, False
        return valid[0]["model"], valid[0]["value"], True, True

    def _finish(self, started, value, route, model, readings, uncertain=False):
        return {"value": value, "route": route, "model": model, "readings": readings,
                "uncertain": uncertain, "total_ms": (time.perf_counter() - started) * 1000}

    def _read(self, spec, text):
        return self.router.handle({
            "schema_version": fast_path.SCHEMA_VERSION,
            "task": {"spec": spec, "signature": "def solve(text: str) -> str:"},
            "args": [text],
        }, learn=False)

    # Readings with the optional fixes of 2026-11-19: ``batch_readings`` (one
    # race reads every item of a list), ``uncertainty_gate`` (wait for a
    # second answer and flag disagreement) and ``adaptive_width`` (race fewer
    # models on a reading that keeps agreeing).

    def _width_models(self, key):
        models = list(self.settings["race_models"])
        width = self.settings.get("adaptive_width")
        if not width:
            return models
        with self._lock:
            stats = self._width.setdefault(key, {"streak": 0, "wins": {}})
            if stats["streak"] < width["after"]:
                return models
            ranked = sorted(models, key=lambda m: (-stats["wins"].get(m, 0), models.index(m)))
        return ranked[: max(2, width["width"])]

    def _note_width(self, key, futures, winner):
        """Background: wait for every racer, then update the agreement streak
        and win counts that ``_width_models`` uses."""
        answers = [f.result() for f in futures]
        valid = [a for a in answers if a["valid"]]
        agreed = len(valid) >= 2 and len({sandbox.canonical(a["value"]) for a in valid}) == 1
        with self._lock:
            stats = self._width.setdefault(key, {"streak": 0, "wins": {}})
            stats["streak"] = stats["streak"] + 1 if agreed else 0
            if winner:
                stats["wins"][winner] = stats["wins"].get(winner, 0) + 1

    def _race_reading(self, spec, signature, arg, check):
        """Race one reading. Returns ``(ok, value, uncertain)``. An answer
        counts only if ``check`` accepts it."""
        key = hashlib.sha256(json.dumps([spec, signature]).encode()).hexdigest()
        prompt = fast_path.build_answer_prompt(spec, signature, [arg])
        models = self._width_models(key)
        futures = {self.router._pool().submit(self.router._ask, m, prompt): m for m in models}
        if self.settings.get("decision") == "majority":
            d = fast_path.decide(futures, "majority", check)
            if self.settings.get("adaptive_width"):
                self._submit(self._note_width, key, list(futures), d["model"])
            return (True, d["value"], d["uncertain"]) if d["ok"] else (False, None, False)
        gate = self.settings.get("uncertainty_gate")
        first = second = None
        winner = None
        for future in as_completed(futures):
            answer = future.result()
            if not (answer["valid"] and check(answer["value"])):
                continue
            if first is None:
                first, winner = answer["value"], answer["model"]
                if not gate:
                    break
            else:
                second = answer["value"]
                break
        if self.settings.get("adaptive_width"):
            self._submit(self._note_width, key, list(futures), winner)
        if first is None:
            return False, None, False
        uncertain = bool(gate) and (second is None or sandbox.canonical(second) != sandbox.canonical(first))
        return True, first, uncertain

    def _reading_value(self, reading, texts):
        """``(ok, value, uncertain)`` for one reading of a program."""
        labels = set(reading["labels"])
        fixes = any(self.settings.get(k) for k in ("batch_readings", "uncertainty_gate", "adaptive_width")) \
            or self.settings.get("decision") == "majority"
        if not reading.get("each"):
            if not fixes:
                result = self._read(reading["spec"], texts)
                return result["route"] != "none", result["value"], False
            return self._race_reading(reading["spec"], "def solve(text: str) -> str:", texts,
                                      lambda v: isinstance(v, str))
        if self.settings.get("batch_readings"):
            spec = (reading["spec"] + " Apply this to every text in the list, in order, and return a list "
                    "with exactly one label per text.")
            return self._race_reading(
                spec, "def solve(texts: list) -> list:", texts,
                lambda v: isinstance(v, list) and len(v) == len(texts) and all(x in labels for x in v))
        if not fixes:
            results = list(self._items.map(lambda t: self._read(reading["spec"], t), texts))
            if any(r["route"] == "none" for r in results):
                return False, None, False
            return True, [r["value"] for r in results], False
        results = list(self._items.map(
            lambda t: self._race_reading(reading["spec"], "def solve(text: str) -> str:", t,
                                         lambda v: isinstance(v, str)), texts))
        if not all(ok for ok, _, _ in results):
            return False, None, False
        return True, [v for _, v, _ in results], any(u for _, _, u in results)

    def run_program(self, program, inputs, background=False):
        """Race every reading in parallel, then run the code. Returns
        ``(ok, value, readings)``; see ``run_program_flagged``."""
        ok, value, readings, _ = self.run_program_flagged(program, inputs, background)
        return ok, value, readings

    def run_program_flagged(self, program, inputs, background=False):
        """As ``run_program``, plus whether any reading was uncertain (racers
        disagreed, with ``uncertainty_gate``). ``background=True`` (trials and
        probes) puts the races on the background pool."""
        def read(reading):
            texts = _texts(reading, inputs)
            if texts is None:
                return reading["id"], (False, None, False)
            if background:
                with self.router.background_context():
                    return reading["id"], self._reading_value(reading, texts)
            return reading["id"], self._reading_value(reading, texts)

        readings, uncertain = {}, False
        for reading_id, (ok, value, flag) in self._readers.map(read, program["readings"]):
            if not ok:
                return False, None, readings, uncertain
            readings[reading_id] = value
            uncertain = uncertain or flag
        run = sandbox.run_function(program["code"], [[inputs, readings]],
                                   self.settings["sandbox_timeout_seconds"])
        if not (run.ok and run.results[0]["ok"]):
            return False, None, readings, uncertain
        return True, run.results[0]["value"], readings, uncertain

    # ---- background -----------------------------------------------------

    def _submit(self, fn, *args):
        entry = {"kind": fn.__name__, "submitted": _now(),
                 "template": getattr(args[0], "template", None) if args else None}
        self._queue_log.append(entry)

        def timed(*inner):
            entry["started"] = _now()
            try:
                return fn(*inner)
            finally:
                entry["finished"] = _now()
        self._pending.append(self._background.submit(self.router._in_background, timed, *args))

    def drain(self):
        while self._pending:
            self._pending.pop().result()
        self.router.drain()

    def close(self, leave_calls_after=None):
        """Finish background work, save every record, and return how many model calls
        were left behind.

        With ``leave_calls_after`` (seconds; ``main.py`` passes ``exit_grace_seconds``),
        model calls still running that long after the background work has finished are
        not waited for. Nothing uses their answers except a quorum audit's all-racer
        count, which is then counted from the racers that answered, its log entry noting
        how many were left behind (task-path smoke test V3: a reading's racer kept a
        2.3 s job's process alive for 61 s). Without it, every call is waited for, as
        before."""
        self.drain()
        self._background.shutdown(wait=True)
        self._readers.shutdown(wait=True)
        self._items.shutdown(wait=True)
        self._parallel.shutdown(wait=True)
        if self._writer is not None:
            self._writer.shutdown(wait=True)
        left = set()
        if leave_calls_after is not None:
            left = self.router.wait_for_calls(leave_calls_after)
            with self._lock:
                unsettled = list(self._unsettled.values())
            for futures, settle, settled in unsettled:
                settle([f for f in futures if f.done()])
                settled.wait(5.0)  # a settle that began on a racer's thread finishes its save
        # Save every task record once its work has finished. A program's served count
        # and the audit counts changed without a save of their own, so they were lost when
        # the process ended. ``main.py --task-json`` runs each job in a new process, so
        # probation never ended there (task-path smoke test V1: all 13 program answers
        # held, the last three included). A quorum audit's all-racer count comes later, on
        # the inner router's race threads, and saves the record itself (``_audit_at_quorum``).
        with self._lock:
            templates = list(self._records)
        for template in templates:
            self._save(template)
        return len(left)

    def _attempts_left(self, record):
        """Whether another program may be written. With ``second_programs_uncounted`` on,
        a rule check's second program tried on a drop does not count: it costs no
        program-writing call of its own (rule probes V19: a rejected second program,
        recorded at the drop, used the last of 2 attempts, and no rewrite followed).

        With ``not_needed_uncounted`` on, an attempt recorded ``NOT_NEEDED`` does not
        count either: it was overtaken by another program, not tried and failed (rule
        probes V23: the rewrite started at a drop ended ``NOT_NEEDED`` on every task and
        left none with an attempt for a later drop)."""
        free = self.settings.get("second_programs_uncounted", False)
        unneeded = self.settings.get("not_needed_uncounted", False)
        used = sum(a["outcome"] != "REMOTE_ERROR"
                   and not (free and a.get("source") == "second_program")
                   and not (unneeded and a["outcome"] == "NOT_NEEDED")
                   for a in record["attempts"])
        return used < self.settings["max_plan_attempts"]

    def _observe(self, request, futures):
        agreed, value, distinct = planner.PlanningRouter._agreement(
            futures, self.settings["agreement_quorum"], self.settings.get("job_agreement_min"))
        with self._lock:
            record = self._records[request.template]
            if agreed:
                key = sandbox.canonical(request.inputs)
                if all(sandbox.canonical(e["inputs"]) != key for e in record["examples"]):
                    record["examples"].append({"inputs": request.inputs, "expected": value})
            elif distinct > 1:
                record["disagreements"] += 1
            self._save(request.template)
        self._start_write(request)

    def _write_ready(self, record):
        return (record["program"] is None and len(record["examples"]) >= self.settings["plan_examples"]
                and self._attempts_left(record))

    def _start_write(self, request, inline=True):
        """Write a program for the task if none serves, none is being written (by this
        process, or by another that holds a live claim), enough examples exist and
        attempts are left. ``inline``: when there is no writer pool, write on this thread
        (from ``_observe``); otherwise queue it in the background (from a drop, so the
        second program's trial is not kept waiting)."""
        with self._lock:
            record = self._records[request.template]
            if request.template in self._busy or not self._write_ready(record):
                return
            claim = self._claim_write(request.template, self._write_ready)
            if claim is None:
                return
            self._busy[request.template] = "writing"
            # a rewrite after a failed audit must also reproduce every case an audit caught
            examples = _with_counterexamples(record["examples"][: self.settings["plan_examples"]],
                                             record.get("counterexamples", []))
            candidate, record["candidate"] = record["candidate"], None
        if self._writer is not None:
            self._pending.append(self._writer.submit(
                self.router._in_background, self._attempt, request, candidate, examples, claim))
            return
        if inline:
            self._attempt(request, candidate, examples, claim)
        else:
            self._submit(self._attempt, request, candidate, examples, claim)

    def _attempt(self, request, candidate, examples, claim=None):
        check = False
        started = _now()
        try:
            if candidate is not None:
                attempt = self._judge_candidate(candidate, examples)
            else:
                with self._lock:
                    record = self._records[request.template]
                    rule_cases = list(record.get("rule_cases", []))
                    rewrite = bool(record["demotions"])  # a program for this task was dropped
                attempt = self._write(request.description, examples, rule_cases, rewrite=rewrite)
                attempt = self._plant(request, attempt, examples)
            attempt["times"] = {"started": started, **attempt.get("times", {})}
            if claim:
                attempt["claim"] = copy.deepcopy(claim)
            # the recorded outcome: NOT_NEEDED if another program was adopted meanwhile
            outcome = self._record_attempt(request.template, attempt)
            check = (outcome == "ADOPTED" and self.settings.get("rule_probes", 0)
                     and self.settings.get("rule_probes_after", False))
        finally:
            with self._lock:
                self._busy.pop(request.template, None)
                self._release_write(request.template, claim)
        if check:
            # already off the answer path: the program serves while this runs. It runs
            # after the busy flag is cleared, so if an audit drops the program meanwhile,
            # a rewrite can start at once (rule probes V9: the rewrite waited for the
            # dropped program's check and served almost nothing).
            self._rule_check(request, attempt["program"], examples[0]["inputs"])

    def _plant(self, request, attempt, examples):
        """Test only (``plant_faults``, keyed by task description): the first program
        adopted for the task is swapped for a known-wrong one before it serves. The
        model's readings are kept, so only the calculation is planted. The swap is
        recorded on the attempt, with how the planted code does on the trial examples."""
        code = (self.settings.get("plant_faults") or {}).get(request.description)
        if code is None or attempt.get("outcome") != "ADOPTED":
            return attempt
        with self._lock:
            record = self._records[request.template]
            if record.get("planted"):
                return attempt
            record["planted"] = True
        written = attempt["program"]
        program = {**written, "code": code, "sha256": hashlib.sha256(code.encode("utf-8")).hexdigest()}
        return {**attempt, "program": program, "sha256": program["sha256"],
                "planted": {"over": written["sha256"],
                            "trial_passed": self._trial(program, examples), "trial_examples": len(examples)}}

    def _adopt_second(self, request, dropped_sha, rewrite=True):
        """``adopt_second_on_drop``: when a program is dropped, adopt at once the second
        program its rule check wrote, if it reproduces the audit's answer on the dropped
        job (for an audit drop), every trial example and counterexample, and every known
        rule case. It is then on probation and rule-checked like any adopted program.
        Rule probes V10: a rewrite after a drop took 14 to 24 jobs to serve.

        ``rewrite_at_drop``: the model's rewrite is queued here, at the drop, alongside
        this trial, instead of from the first race job after the drop once all its racers
        have answered (rule probes V21: the rewrite started 4.1 to 6.4 s after the drop).
        If the second program is adopted first, the rewrite is recorded ``NOT_NEEDED``.
        ``rewrite=False``: another process dropped the program, and started the rewrite
        there; only the second program is tried here."""
        if rewrite and self.settings.get("rewrite_at_drop", False):
            self._start_write(request, inline=False)
        if not self.settings.get("adopt_second_on_drop"):
            return
        started = _now()
        with self._lock:
            record = self._records[request.template]
            second = record.get("seconds", {}).get(dropped_sha)
            drop = next((d for d in reversed(record["demotions"]) if d["sha256"] == dropped_sha), None)
            if (second is None or drop is None or record["program"] is not None
                    or record.get("second_tried", {}).get(dropped_sha)):
                return
            record.setdefault("second_tried", {})[dropped_sha] = True
            examples = _with_counterexamples(record["examples"][: self.settings["plan_examples"]],
                                             record.get("counterexamples", []))
            rule_cases = list(record.get("rule_cases", []))
        checks = list(examples)
        if drop["reason"] == "AUDIT_MISMATCH" and all(
                sandbox.canonical(e["inputs"]) != sandbox.canonical(drop["inputs"]) for e in checks):
            checks.append({"inputs": drop["inputs"], "expected": drop["audit"]})
        passed = self._trial(second, checks)
        known = rule_probes.check(self, request.description, checks[0]["inputs"], second, rule_cases,
                                  known_only=True)
        outcome = "ADOPTED" if passed == len(checks) and not known["failed"] else "REJECTED"
        attempt = {"outcome": outcome, "source": "second_program", "replaces": dropped_sha,
                   "sha256": second["sha256"], "readings": len(second["readings"]),
                   "code_lines": second["code"].count("\n"), "probes": None, "rule_probes": known,
                   "trial": {"examples": len(checks), "passed": passed},
                   "program": {**second, "source": "second_program"},
                   "times": {"started": started, "checked": _now()}}
        if outcome == "REJECTED":
            attempt["rejected_program"] = second
        recorded = self._record_attempt(request.template, attempt)
        with self._lock:
            adopted = (self._records[request.template]["program"] or {}).get("sha256") == second["sha256"]
        if adopted and self.settings.get("rule_probes", 0) and self.settings.get("rule_probes_after", False):
            self._rule_check(request, second, checks[0]["inputs"])
        elif recorded == "ADOPTED":
            with self._lock:
                self._check_done(request.template, second["sha256"])  # dropped before its check

    def _record_attempt(self, template, attempt):
        """Record an attempt, and adopt its program if it passed and none serves. Decided
        on the record as merged with the disk (task-path smoke test V6), so a program
        another process adopted meanwhile is kept and this one is ``NOT_NEEDED``."""
        def decide(record):
            nonlocal attempt
            if attempt["outcome"] == "ADOPTED" and record["program"] is not None:
                # another program was adopted while this one was written (adopt_second_on_drop,
                # or another process): the serving program is kept
                attempt = {**attempt, "outcome": "NOT_NEEDED"}
            attempt["times"] = {**attempt.get("times", {}), "recorded": _now()}
            record["attempts"].append({k: v for k, v in attempt.items() if k != "program"})
            if attempt["outcome"] == "ADOPTED":
                # kept so every adopted program can be scored against gold afterwards
                record["attempts"][-1]["adopted_program"] = attempt["program"]
            # cases rule probes decided against a program bar any rewrite that repeats them
            known = record.setdefault("rule_cases", [])
            seen = {sandbox.canonical([c["inputs"], c["labels"]]) for c in known}
            for case in (attempt.get("rule_probes") or {}).get("rule_cases", []):
                if sandbox.canonical([case["inputs"], case["labels"]]) not in seen:
                    known.append(case)
                    seen.add(sandbox.canonical([case["inputs"], case["labels"]]))
            if attempt["outcome"] == "ADOPTED":
                record["program"] = attempt["program"]
                if self.settings.get("rule_probes", 0) and self.settings.get("rule_probes_after", False):
                    # its rule check follows (_attempt, _adopt_second); until it finishes,
                    # ``hold_until_checked`` holds the program's answers
                    record.setdefault("checks_pending", []).append(attempt["program"]["sha256"])
            return attempt["outcome"]
        with self._lock:
            return self._save(template, decide)

    def _dropped_elsewhere(self, template, sha):
        """Whether the task record on disk shows the program with ``sha`` no longer
        serving: another process dropped it, or adopted another in its place. This
        process learns of that only when it next saves. False with no store, or no
        readable record."""
        if self.store_dir is None:
            return False
        try:
            disk = json.loads((self.store_dir / f"{template}.json").read_text("utf-8"))
        except (OSError, ValueError):
            return False
        program = disk.get("program")
        return program is None or program.get("sha256") != sha

    def _rule_check(self, request, program, inputs):
        """``rule_probes_after``: the full rule-probe check of an adopted program. On a
        decided disagreement the program is dropped, as on an audit mismatch, and the
        case is kept so no rewrite repeats it. If no second program could be written,
        the check could not run: the program keeps serving, and the check is logged as
        not run (rule probes V5 dropped a right program that way). If the program stops
        serving (an audit dropped it) the check stops at its next step, logged as
        ``abandoned``; cases already decided are still kept.

        A drop made in another process counts too: ``serving`` also reads the record on
        disk (task-path smoke tests V10 and V11: a check waiting in the writing process
        never saw an audit's drop in another, ran on the dropped program 60 s later and
        logged a second drop). The second program, if this check wrote one, is then
        still tried; the rewrite is left to the process that dropped the program.

        ``rule_check_retries``: a check that could not run is run again, that many times
        at most, each ``rule_check_retry_seconds`` after the last, while the program still
        serves; with ``hold_until_checked`` its answers stay held meanwhile.
        ``hold_unchecked``: once no try is left, a program whose check could not run stays
        held, instead of serving unheld (rule probes V31: in V30 a check that could not
        run released the hold)."""
        elsewhere = {}  # "dropped": the record on disk showed the program no longer serving

        def serving():
            with self._lock:
                current = self._records[request.template]["program"]
            if current is None or current["sha256"] != program["sha256"]:
                return False
            if self._dropped_elsewhere(request.template, program["sha256"]):
                elsewhere["dropped"] = True
                return False
            return True

        # test only: the check on a planted program gets the next planted program as its
        # second program. plant_faults -> plant_second_faults (rule probes V19: one that
        # shares the fault, so the check finds nothing to judge); plant_second_faults ->
        # plant_third_faults (rule probes V24: the planted second program, once adopted,
        # is checked against a planted third)
        chain = [self.settings.get(k) or {} for k in ("plant_faults", "plant_second_faults", "plant_third_faults")]
        second_code = None
        for this, after in zip(chain, chain[1:]):
            planted = this.get(request.description)
            if planted is not None and program["code"] == planted:
                second_code = after.get(request.description)
                break
        # test only: the check on the planted second program meets a provider outage of
        # that many seconds when it writes its own second program (rule probes V29: in V28
        # three writes hit provider errors, and the program served on unchecked). A check
        # run again meets what is left of it, counted from the first check's first write.
        outage = None
        if program["code"] == (self.settings.get("plant_second_faults") or {}).get(request.description):
            outage = (self.settings.get("plant_second_write_outage") or {}).get(request.description)
        # test only: every check on this task starts that many seconds late, as it would
        # behind a slow provider (rule probes V34: what the holds cost when a check outlasts
        # probation; in V33 checks finished in 5 to 10 s, inside probation). The program
        # stays pending meanwhile; a program that stops serving is not waited for.
        delay = (self.settings.get("plant_check_delay") or {}).get(request.description)
        retries = self.settings.get("rule_check_retries", 0) or 0
        wait = self.settings.get("rule_check_retry_seconds", 0) or 0
        sha, outage_until = program["sha256"], None
        try:
            if delay:
                delayed = {"seconds": delay, "started": _now()}
                deadline = time.monotonic() + delay
                while serving() and time.monotonic() < deadline:
                    time.sleep(min(0.25, max(0.0, deadline - time.monotonic())))
                delayed["ended"] = _now()
            for round_ in range(retries + 1):
                write_outage = outage
                if round_ and outage_until is not None:
                    left = outage_until - time.time()
                    write_outage = left if left > 0 else None
                summary = self._rule_check_once(request, program, inputs, serving, second_code, write_outage,
                                                elsewhere)
                tries = summary.get("second_tries") or []
                if not round_ and outage and tries:
                    outage_until = tries[0]["at"] + outage
                if not round_ and delay:
                    summary["planted_delay"] = delayed
                if round_:
                    summary["round"] = round_
                unchecked = summary.get("not_run", False)
                # the same made-up cases would come again: a check with too few compared is not retried
                retry = unchecked and not summary.get("too_few_compared") and round_ < retries and serving()
                if retry:
                    summary["retry_in"] = wait
                keep = unchecked and not retry and self.settings.get("hold_unchecked", False)
                if keep:
                    summary["held_unchecked"] = True
                dropped, entry = self._record_check(request, sha, summary, done=not (retry or keep))
                if dropped:
                    self._adopt_second(request, sha)
                elif elsewhere.get("dropped"):
                    # another process dropped it while this check ran: its second program,
                    # if written and not yet tried, may still be adopted
                    self._adopt_second(request, sha, rewrite=False)
                if not retry:
                    return
                time.sleep(wait)
                if not serving():
                    # dropped during the wait (by its held audit): not checked again
                    with self._lock:
                        entry["retry_abandoned"] = True
                        self._check_done(request.template, sha)
                        self._save(request.template)
                    return
        except BaseException:
            with self._lock:
                self._check_done(request.template, sha)
            raise

    def _rule_check_once(self, request, program, inputs, serving, second_code, write_outage, elsewhere=None):
        """One run of the rule check; ``not_run`` if no second program could be written.
        ``elsewhere``: set by ``serving`` when another process dropped the program."""
        times = {"started": _now()}

        def on_second(second):
            times["second_written"] = _now()
            with self._lock:
                self._records[request.template].setdefault("seconds", {})[program["sha256"]] = second
            if not serving():  # dropped while it was written
                if (elsewhere or {}).get("dropped"):
                    with self._lock:
                        self._save(request.template)  # learn of the drop made in another process
                    self._adopt_second(request, program["sha256"], rewrite=False)
                else:
                    self._adopt_second(request, program["sha256"])

        summary = rule_probes.check(self, request.description, inputs, program, serving=serving,
                                    on_second=on_second, second_code=second_code, write_outage=write_outage)
        times["finished"] = _now()
        summary = {**summary, "times": times}
        if summary.get("error") == "NO_SECOND_PROGRAM":
            summary = {**summary, "failed": 0, "not_run": True}
        floor = self.settings.get("rule_min_compared_share", 0) or 0
        if (not summary.get("not_run") and not summary["failed"] and summary.get("generated")
                and summary["compared"] < floor * summary["generated"]):
            # too few made-up cases ran on both programs for the check to count: it is
            # not passed but not run, so with ``hold_unchecked`` the program's answers stay
            # held and audited (bank weekly V1: 1 of 200 compared, and the check passed;
            # rule probes V4: 0 of 600)
            summary = {**summary, "not_run": True, "too_few_compared": True}
        return summary

    def _record_check(self, request, sha, summary, done):
        """Log a rule check, keep its decided cases, and drop the program if it failed.
        ``done``: the check is no longer pending (``hold_until_checked``). Returns
        ``(dropped, the logged entry)``. The drop is decided on the record as merged with
        the disk, so a program another process dropped already is not dropped again
        (task-path smoke tests V10 and V11)."""
        def decide(record):
            dropped = bool(summary["failed"] and record["program"] is not None
                           and record["program"]["sha256"] == sha)
            if dropped:
                record["demotions"].append({"sha256": sha, "reason": "RULE_PROBE", "at": _now()})
                record["program"] = None
            return dropped

        with self._lock:
            record = self._records[request.template]
            entry = {"sha256": sha, **summary}
            record.setdefault("rule_checks", []).append(entry)
            if done:
                self._check_done(request.template, sha)
            known = record.setdefault("rule_cases", [])
            seen = {sandbox.canonical([c["inputs"], c["labels"]]) for c in known}
            for case in summary["rule_cases"]:
                if sandbox.canonical([case["inputs"], case["labels"]]) not in seen:
                    known.append(case)
                    seen.add(sandbox.canonical([case["inputs"], case["labels"]]))
            dropped = self._save(request.template, decide)
        return dropped, entry

    def _early(self, request):
        """Write and probe the first program at once, without examples. It is
        tried against the examples when they exist (in ``_observe``)."""
        try:
            attempt = self._compose(request.description, request.inputs)
            if attempt.get("program") is not None and self.settings.get("program_probes", 0):
                attempt["probes"] = self._probe(request.description, request.inputs, attempt["program"])
            attempt["early"] = True
            with self._lock:
                record = self._records[request.template]
                if attempt.get("program") is None or (attempt.get("probes") or {}).get("failed"):
                    if (attempt.get("probes") or {}).get("failed"):
                        attempt.update({"outcome": "REJECTED", "rejected_program": attempt["program"]})
                    record["attempts"].append({k: v for k, v in attempt.items() if k != "program"})
                else:
                    record["candidate"] = attempt
                self._save(request.template)
        finally:
            with self._lock:
                self._busy.pop(request.template, None)
            # Examples may already be waiting for this candidate.
            self._try_candidate(request)

    def _try_candidate(self, request):
        with self._lock:
            record = self._records[request.template]
            if (record["program"] is not None or record["candidate"] is None
                    or request.template in self._busy
                    or len(record["examples"]) < self.settings["plan_examples"]):
                return
            self._busy[request.template] = "writing"
            # a rewrite after a failed audit must also reproduce every case an audit caught
            examples = _with_counterexamples(record["examples"][: self.settings["plan_examples"]],
                                             record.get("counterexamples", []))
            candidate, record["candidate"] = record["candidate"], None
        try:
            self._record_attempt(request.template, self._judge_candidate(candidate, examples))
        finally:
            with self._lock:
                self._busy.pop(request.template, None)

    def _judge_candidate(self, candidate, examples):
        passed = self._trial(candidate["program"], examples)
        outcome = "ADOPTED" if passed == len(examples) else "REJECTED"
        return {**candidate, "outcome": outcome, "trial": {"examples": len(examples), "passed": passed},
                **({"rejected_program": candidate["program"]} if outcome == "REJECTED" else {})}

    def _compose(self, description, inputs, model=None, repair=None):
        """One model call for a program (by ``planner_model`` unless ``model`` is
        given). Returns an attempt dict with a ``program`` or a failure outcome.
        ``repair``: ``(program, failures)``, to ask for a corrected program instead."""
        config = {**self.router.remote_config, "model": model or self.settings["planner_model"],
                  "max_tokens": self.settings["planner_max_tokens"]}
        started = time.perf_counter()
        try:
            prompt = (build_program_prompt(description, inputs) if repair is None
                      else build_repair_prompt(description, inputs, *repair))
            result = self.router.remote_fn(prompt, config, self.router.api_key)
        except Exception as exc:
            return {"outcome": "REMOTE_ERROR", "reason": type(exc).__name__}
        write_ms = (time.perf_counter() - started) * 1000
        if not result.success:
            return {"outcome": "REMOTE_ERROR", "reason": result.error, "write_ms": write_ms}
        program, reason = parse_program(result.text, inputs)
        if program is None:
            return {"outcome": "INVALID_PROGRAM", "reason": reason, "write_ms": write_ms,
                    "reply": result.text[:6000]}
        program["sha256"] = hashlib.sha256(program["code"].encode("utf-8")).hexdigest()
        return {"outcome": "WRITTEN", "write_ms": write_ms, "sha256": program["sha256"],
                "readings": len(program["readings"]), "code_lines": program["code"].count("\n"),
                "probes": None, "program": program}

    def _trial(self, program, examples, failures=None):
        """How many examples ``program`` reproduces. ``failures``, if given, collects the
        examples it gets wrong, with what it returned (or its error) and its readings."""
        passed = 0
        for example in examples:
            ok, value, readings = self.run_program(program, example["inputs"], background=True)
            right = ok and sandbox.canonical(value) == sandbox.canonical(example["expected"])
            passed += right
            if failures is not None and not right:
                failure = {"inputs": example["inputs"], "expected": example["expected"], "ok": ok,
                           "got": value, "readings": readings}
                if not ok and len(readings) == len(program["readings"]):
                    run = sandbox.run_function(program["code"], [[example["inputs"], readings]],
                                               self.settings["sandbox_timeout_seconds"])
                    failure["error"] = (run.results[0].get("error") if run.results else run.error)
                failures.append(failure)
        return passed

    def _write(self, description, examples, rule_cases=(), rewrite=False):
        """Write, try and check one program. ``rewrite``: a program for the task was
        dropped. With ``rewrite_probes`` set (not null), a rewrite is probed with that
        many edge-case jobs instead of ``program_probes`` (rule probes V20: the 6 probes
        and the trial took 18 to 35 s of a 25 to 44 s recovery; a rewrite must already
        reproduce the audit-caught case and is held on probation)."""
        attempt = self._compose(description, examples[0]["inputs"])
        attempt["times"] = {"written": _now()}
        program = attempt.get("program")
        if program is None:
            return attempt
        probes = self.settings.get("program_probes", 0)
        if rewrite:
            attempt["rewrite"] = True
            if self.settings.get("rewrite_probes") is not None:
                probes = self.settings["rewrite_probes"]
            # test only (plant_rewrite_faults): the rewrite as written is swapped for a
            # known-wrong program, its readings kept (rule probes V25)
            code = (self.settings.get("plant_rewrite_faults") or {}).get(description)
            if code is not None:
                attempt["planted_rewrite"] = {"over": program["sha256"]}
                program = {**program, "code": code, "sha256": hashlib.sha256(code.encode("utf-8")).hexdigest()}
                attempt.update({"program": program, "sha256": program["sha256"], "code_lines": code.count("\n")})
        failures = []
        passed = self._trial(program, examples, failures)
        attempt["times"]["tried"] = _now()
        # ``rewrite_repairs``: a rewrite that fails its trial is shown, with the examples it
        # got wrong, to the writer for a corrected program, up to this many times, within
        # the same attempt (rule probes V21 and V24: a rewrite that wrote a '£' sign was
        # rejected, used the task's last attempt, and the task raced to the end)
        for _ in range(self.settings.get("rewrite_repairs", 0) if rewrite else 0):
            if passed == len(examples):
                break
            shown = failures[:3]
            fixed = self._compose(description, examples[0]["inputs"], repair=(program, shown))
            repair = {"from_sha256": program["sha256"], "from_program": program, "shown": len(shown),
                      "shown_cases": [{k: f.get(k) for k in ("inputs", "expected", "got", "readings")}
                                      for f in shown],
                      "first_passed": passed, "outcome": fixed["outcome"], "write_ms": fixed.get("write_ms"),
                      "written": _now()}
            attempt.setdefault("repairs", []).append(repair)
            if fixed.get("program") is None:
                break
            program = fixed["program"]
            # test only (plant_repair_faults): the repaired program, as written, is swapped for
            # a known-wrong program, its readings kept, before its trial (rule probes V28: no
            # repaired program in V25 to V27 was wrong, so nothing tested what stops one)
            code = (self.settings.get("plant_repair_faults") or {}).get(description)
            if code is not None:
                repair["planted"] = {"over": program["sha256"], "over_program": program}
                program = {**program, "code": code, "sha256": hashlib.sha256(code.encode("utf-8")).hexdigest()}
            attempt.update({"program": program, "sha256": program["sha256"], "readings": len(program["readings"]),
                            "code_lines": program["code"].count("\n")})
            failures = []
            passed = self._trial(program, examples, failures)
            # the repaired program is kept here too: an attempt recorded NOT_NEEDED keeps no program
            repair.update({"sha256": program["sha256"], "program": program, "passed": passed, "tried": _now()})
            attempt["times"]["tried"] = repair["tried"]
        outcome = "ADOPTED" if passed == len(examples) else "REJECTED"
        if outcome == "ADOPTED" and probes:
            attempt["probes"] = self._probe(description, examples[0]["inputs"], program, probes)
            attempt["times"]["probed"] = _now()
            if attempt["probes"]["failed"]:
                outcome = "REJECTED"
        if outcome == "ADOPTED" and self.settings.get("rule_probes", 0):
            # a second program and contrastive adjudication: see rule_probes.py. With
            # rule_probes_after, only the known cases (no call) are checked here, and the
            # full check runs after adoption (_rule_check).
            after = self.settings.get("rule_probes_after", False)
            attempt["rule_probes"] = rule_probes.check(self, description, examples[0]["inputs"], program,
                                                       rule_cases, known_only=after)
            if attempt["rule_probes"]["failed"]:
                outcome = "REJECTED"
        attempt.update({"outcome": outcome, "trial": {"examples": len(examples), "passed": passed}})
        attempt["times"]["checked"] = _now()
        if outcome == "REJECTED":
            attempt["rejected_program"] = program
        return attempt

    def _probe(self, description, inputs, program, limit=None):
        """Edge-case jobs: the probe model proposes up to ``limit`` inputs (by default
        ``program_probes``; prose inputs held at the example's values), the whole-task
        race answers them, and the program must reproduce every agreed answer. No model
        judges the program; the probes only add agreed examples."""
        limit = limit or self.settings["program_probes"]
        fixed = sorted({r["input"] for r in program["readings"]})
        summary = {"proposed": 0, "agreed": 0, "failed": 0, "error": None, "failures": []}
        if not [n for n in inputs if n not in fixed]:
            summary["error"] = "NO_PROBE_INPUTS"
            return summary
        config = {**self.router.remote_config, "model": self.settings["probe_model"],
                  "max_tokens": self.settings["probe_max_tokens"]}
        try:
            result = self.router.remote_fn(build_job_probe_prompt(description, inputs, fixed, limit),
                                           config, self.router.api_key)
        except Exception as exc:
            summary["error"] = type(exc).__name__
            return summary
        if not result.success:
            summary["error"] = result.error
            return summary
        probes = parse_job_probes(result.text, inputs, fixed, limit,
                                  self.settings.get("job_probe_same_precision", False))
        summary["proposed"] = len(probes)
        races = [self.router.start_prompt_race(planner.build_task_prompt(description, p)) for p in probes]
        for probe, futures in zip(probes, races):
            agreed, value, _ = planner.PlanningRouter._agreement(
                futures, self.settings["agreement_quorum"], self.settings.get("job_agreement_min"))
            if not agreed:
                continue
            summary["agreed"] += 1
            ok, got, _ = self.run_program(program, probe, background=True)
            if not (ok and sandbox.canonical(got) == sandbox.canonical(value)):
                summary["failed"] += 1
                summary["failures"].append({"inputs": probe, "expected": value, "got": got})
        return summary

    def _audit(self, request, futures, served, sha):
        agreed, value = self._audit_verdict(request, futures, served, sha)
        if self._audit_act(request, served, sha, agreed, value) == "dropped":
            self._adopt_second(request, sha)

    def _holds(self, program):
        """``probation_hold``: whether this program's next answer waits for its audit. With
        ``hold_second_programs`` off, a second program adopted on a drop is audited on
        probation in the background but not held (rule probes V14: second programs were
        36 of 59 held jobs, and all 15 adopted in V11 to V14 were right on gold). Caller
        holds the lock."""
        if not self.settings.get("probation_hold", False):
            return False
        if program.get("source") == "second_program" and not self.settings.get("hold_second_programs", True):
            return False
        return self._probation_left(program)

    def _probation_left(self, program):
        """Whether a program is still on probation. With ``probation_confirmed``, only an
        audit that agreed with its answer counts, so undecided audits do not end it (bank
        weekly V1: 7 of 11 audits undecided, and probation ended after 10 answers); else
        every answer served counts. Caller holds the lock."""
        if self.settings.get("probation_confirmed"):
            return program.get("confirmed", 0) < self.settings.get("probation_jobs", 0)
        return program.get("served", 0) < self.settings.get("probation_jobs", 0)

    def _confirm(self, template, sha):
        """Count an audit that agreed with the answer of the program with ``sha``."""
        with self._lock:
            program = self._records[template].get("program")
            if program is not None and program["sha256"] == sha:
                program["confirmed"] = program.get("confirmed", 0) + 1

    def _holds_for_check(self, template, program):
        """``hold_until_checked``: whether this program's next answer waits for its audit
        because the rule check made after its adoption has not finished. A second program
        is not held on probation (``hold_second_programs`` off), so until then it served
        unchecked (rule probes V29: with the write retried, one check dropped its program a
        single job before the fault). Caller holds the lock."""
        if not self.settings.get("hold_until_checked", False):
            return False
        return program["sha256"] in self._records[template].get("checks_pending", [])

    def _check_done(self, template, sha):
        """The rule check on the program with ``sha`` has finished, run or not. Caller
        holds the lock."""
        pending = self._records[template].get("checks_pending", [])
        if sha in pending:
            pending.remove(sha)

    def _held(self, request, started, futures, served, sha, readings, uncertain, check_pending=False):
        """``probation_hold``: a program answer on probation waits for its audit. If the
        audit finds it wrong, the audit's answer is served instead, the program is
        dropped, and the second program is tried in the background (rule probes V13: with
        a drop 2.4 to 3.6 s after the job, two consecutive fault jobs still served 2
        wrong answers). Otherwise the program's answer is served. Takes precedence over
        ``flag_fallback`` on probation.

        ``flag_undecided_audits`` (after bank weekly V10): if the audit ends with neither a
        match nor a mismatch, the program's answer is still served, but flagged uncertain,
        as a race that cannot settle is. Before, it went out unmarked."""
        waited, report = time.perf_counter(), {}
        agreed, value = self._audit_verdict(request, futures, served, sha, held=True, report=report)
        outcome = self._audit_act(request, served, sha, agreed, value)
        held_ms = (time.perf_counter() - waited) * 1000
        if outcome == "dropped":
            self._submit(self._adopt_second, request, sha)
        if outcome in ("dropped", "found"):
            result = self._finish(started, value, HELD_ROUTE, None, readings)
            result["program_value"] = served
        else:
            if report.get("undecided") and self.settings.get("flag_undecided_audits", False):
                uncertain = True
            result = self._finish(started, served, PROGRAM_ROUTE, None, readings, uncertain)
        result["held_ms"] = held_ms
        if check_pending:
            # held because its rule check had not finished (``hold_until_checked``)
            result["check_pending"] = True
            with self._lock:
                self._records[request.template].setdefault("check_holds", []).append(
                    {"sha256": sha, "at": _now(), "held_ms": round(held_ms, 1), "outcome": outcome})
        return result

    def _audit_verdict(self, request, futures, served, sha, held=False, report=None):
        """``(agreed, value)``: whether the racers agreed, and on what. ``report``, a dict,
        gets ``undecided``: whether the audit found neither a match nor a mismatch."""
        report = {} if report is None else report
        if self.settings.get("audit_decide_at_quorum", False):
            return self._audit_at_quorum(request, futures, served, sha, held, report)
        agreed, value, _ = planner.PlanningRouter._agreement(
            futures, self.settings["agreement_quorum"], self.settings.get("job_agreement_min"))
        self._count_audit(request.template, agreed, value, served)
        report["undecided"] = not agreed
        if (agreed and self.settings.get("audit_agree_across_providers", False)
                and sandbox.canonical(value) != sandbox.canonical(served)):
            key = sandbox.canonical(value)
            backing = [a for a in (f.result() for f in futures)
                       if a["valid"] and sandbox.canonical(a["value"]) == key]
            if _providers(backing) < 2:
                report["undecided"] = True
                return False, None  # one provider's models alone do not drop a program
        return agreed, value

    def _audit_act(self, request, served, sha, agreed, value):
        """Act on an audit's verdict, short of the second program. Returns "none" (no
        mismatch), "excused" (the reading check explains it), "dropped" (the program with
        ``sha`` was dropped) or "found" (a mismatch, but that program no longer serves,
        here or, as the record on disk shows, in another process)."""
        if not agreed:
            return "none"
        if sandbox.canonical(value) == sandbox.canonical(served):
            self._confirm(request.template, sha)
            return "none"
        if self.settings.get("audit_reading_check", False) and self._reading_explains(request, sha, value):
            # the program gives the audit's answer under another reading: the reading
            # step disagreed with the audit, not the program, so the program stays
            with self._lock:
                record = self._records[request.template]
                # with audit_decide_at_quorum the counts may not exist yet (set once all racers answer)
                audits = record.setdefault("audits", {"checked": 0, "inconclusive": 0, "mismatches": 0})
                audits["reading_mismatches"] = audits.get("reading_mismatches", 0) + 1
                record.setdefault("reading_mismatch_cases", []).append(
                    {"sha256": sha, "inputs": request.inputs, "audit": value, "served": served})
            return "excused"
        def decide(record):
            dropped = record["program"] is not None and record["program"]["sha256"] == sha
            if dropped:
                record["demotions"].append({"sha256": sha, "reason": "AUDIT_MISMATCH",
                                            "inputs": request.inputs, "audit": value, "served": served,
                                            "at": _now()})
                record["program"] = None
            return dropped

        with self._lock:
            record = self._records[request.template]
            # keep the case the program got wrong, so no rewrite that repeats it is adopted
            known = {sandbox.canonical(c["inputs"]) for c in record.setdefault("counterexamples", [])}
            if sandbox.canonical(request.inputs) not in known:
                record["counterexamples"].append({"inputs": request.inputs, "expected": value})
            # decided on the record as merged with the disk, so a program another process
            # dropped already is not dropped again, and its rewrite is left to that process
            # (task-path smoke test V13: two held jobs in two processes each logged a drop)
            dropped = self._save(request.template, decide)
        return "dropped" if dropped else "found"

    def _count_audit(self, template, agreed, value, served):
        with self._lock:
            audits = self._records[template].setdefault(
                "audits", {"checked": 0, "inconclusive": 0, "mismatches": 0})
            audits["checked"] += 1
            audits["inconclusive"] += not agreed
            audits["mismatches"] += bool(agreed and sandbox.canonical(value) != sandbox.canonical(served))

    def _audit_at_quorum(self, request, futures, served, sha, held=False, report=None):
        """``audit_decide_at_quorum``: decide an audit as racers answer, not after the
        slowest (rule probes V11: waiting for all five racers took 5-10 s, in which a
        wrong program served 2-4 more answers). Mismatch: ``agreement_quorum`` valid
        answers agree on a value other than the served one, with no valid answer so far
        disagreeing. Match: any valid answer equals the served value (the all-racer rule
        could then never find a mismatch). Otherwise the all-racer rule decides. Once
        every racer has answered, what the all-racer rule would have decided is added to
        the audit's log entry, and the ``audits`` counts are kept by that rule as before.
        The decision itself is ``_quorum_verdict``'s.
        Returns ``(agreed, value)``: a mismatch, or ``(False, None)``."""
        started = time.monotonic()
        quorum = self.settings["agreement_quorum"]
        served_key = sandbox.canonical(served)
        kind, agreed, value, answers = self._quorum_verdict(
            (future.result() for future in as_completed(futures)), served,
            lambda: [future.result() for future in futures])
        if report is not None:
            report["undecided"] = kind == "all_racers_no_mismatch"
        if kind == "match":
            self._confirm(request.template, sha)  # a racer gave the served answer (``probation_confirmed``)
        entry = {"sha256": sha, "inputs": request.inputs, "served": served, "decision": kind,
                 "audit": value, "answers": answers, "seconds": round(time.monotonic() - started, 3),
                 "held": held, "at": _now()}
        with self._lock:
            self._records[request.template].setdefault("audit_log", []).append(entry)

        claimed, settled = [], threading.Event()

        def all_answered(answered=None):
            """Count the audit by the all-racer rule once every racer has answered, or,
            from ``close`` leaving calls behind, over the racers in ``answered``. Runs
            once."""
            with self._lock:
                if claimed:
                    return
                claimed.append(True)
            try:
                racers = list(futures) if answered is None else answered
                full, full_value, _ = planner.PlanningRouter._agreement(
                    racers, quorum, self.settings.get("job_agreement_min"))
                self._count_audit(request.template, full, full_value, served)
                with self._lock:
                    entry["all_racers"] = {
                        "agreed": full, "value": full_value,
                        "mismatch": bool(full and sandbox.canonical(full_value) != served_key),
                        "at": _now()}
                    if len(racers) < len(futures):
                        entry["all_racers"]["left_behind"] = len(futures) - len(racers)
                    self._unsettled.pop(id(entry), None)
                # this can run after ``close`` has saved the record, so it saves its own count
                self._save(request.template)
            finally:
                settled.set()

        with self._lock:
            self._unsettled[id(entry)] = (list(futures), all_answered, settled)
        _when_all_done(list(futures), all_answered)
        return agreed, value

    def _quorum_verdict(self, answers, served, everything):
        """An audit at quorum's decision, apart from what it records: ``(kind, mismatch,
        value, read)``. ``answers`` gives the racers' answers as they finish;
        ``everything()`` gives all of them once every racer has answered, for the
        all-racer rule; ``read`` counts the valid answers read. Kept apart so that kept
        answers can be replayed (``score_bank_weekly_audits.py``).

        ``audit_agree_across_providers`` (after bank weekly V9): a mismatch also needs
        the answers agreeing on the other value to come from at least two providers (the
        part of the model's name before ``/``), at quorum and under the all-racer rule,
        as a race needs with ``race_agree_across_providers``. Two models of one provider
        agreeing on another value wait for more answers. In 120 bank races such a pair
        agreed on a wrong figure once (V6 week 21), which would have dropped a right
        program. A match is unchanged: any valid answer equal to the served value.

        ``audit_split_needs_three`` (after bank weekly V9): once the answers that differ
        from the served value differ among themselves, three of them agreeing (from two
        providers, with ``audit_agree_across_providers``) find a mismatch, as a split race
        settles with ``race_split_needs_three``. Without it a dissent leaves the decision
        to the all-racer rule, which needs every valid answer to agree: with the provider
        rule on, one provider's pair followed by a dissent would let a wrong program stay
        however many racers then agree against it.

        ``audit_match_needs_two`` (after bank weekly V10): a match needs two answers equal
        to the served value (from two providers, with ``audit_agree_across_providers``).
        One such answer no longer ends the audit; it counts as a dissent from the others,
        so a mismatch then needs three agreeing. Without it a wrong program sharing one
        racer's slip is passed by that racer. An audit that ends with neither is undecided:
        the program stays, unconfirmed."""
        quorum = self.settings["agreement_quorum"]
        across = self.settings.get("audit_agree_across_providers", False)
        split = self.settings.get("audit_split_needs_three", False)
        match_two = self.settings.get("audit_match_needs_two", False)
        served_key = sandbox.canonical(served)
        groups, read = {}, 0
        for answer in answers:
            if not answer["valid"]:
                continue
            read += 1
            key = sandbox.canonical(answer["value"])
            if key == served_key and not match_two:
                return "match", False, None, read
            agreeing = groups.setdefault(key, [])
            agreeing.append(answer)
            spread = not across or _providers(agreeing) >= 2
            if key == served_key:
                if len(agreeing) >= 2 and spread:
                    return "match", False, None, read
                continue
            if len(groups) == 1 and len(agreeing) >= quorum and spread:
                return "mismatch", True, answer["value"], read
            if split and len(groups) > 1 and len(agreeing) >= 3 and spread:
                return "mismatch", True, answer["value"], read
        everyone = everything()
        agreed, value, _ = planner.PlanningRouter._agreement_of(
            everyone, quorum, self.settings.get("job_agreement_min"))
        mismatch = agreed and sandbox.canonical(value) != served_key
        if mismatch and across:
            key = sandbox.canonical(value)
            mismatch = _providers([a for a in everyone if a["valid"]
                                   and sandbox.canonical(a["value"]) == key]) >= 2
        return ("all_racers_mismatch" if mismatch else "all_racers_no_mismatch",
                mismatch, value if mismatch else None, read)

    def _reading_explains(self, request, sha, value):
        """True if the program with ``sha`` reproduces the audit's ``value`` on this job
        under some choice of labels for its readings (no model call). Rule probes V2:
        an audit dropped a right program because the note was read as ``deluxe`` where
        the racers read ``valet``. Readings over each item of a list are not tried."""
        with self._lock:
            program = self._records[request.template]["program"]
        if program is None or program["sha256"] != sha:
            return False
        readings = program["readings"]
        if not readings or any(r.get("each") for r in readings):
            return False
        sets = [{}]
        for reading in readings:
            sets = [{**s, reading["id"]: label} for s in sets for label in reading["labels"]]
            if len(sets) > 64:
                return False
        run = sandbox.run_function(program["code"], [[request.inputs, s] for s in sets],
                                   self.settings["sandbox_timeout_seconds"])
        if not run.ok:
            return False
        return any(r.get("ok") and sandbox.canonical(r.get("value")) == sandbox.canonical(value)
                   for r in run.results)

    def summary(self, template):
        with self._lock:
            record = self._records.get(template)
            if record is None:
                return None
            program = record["program"]
            return {"examples": len(record["examples"]), "disagreements": record["disagreements"],
                    "attempts": record["attempts"], "adopted": program is not None,
                    "program_jobs": record["jobs"], "demotions": record["demotions"],
                    "rule_checks": record.get("rule_checks", []),
                    "check_holds": record.get("check_holds", []),
                    "reading_mismatch_cases": record.get("reading_mismatch_cases", []),
                    "audits": record.get("audits", {"checked": 0, "inconclusive": 0, "mismatches": 0}),
                    "audit_log": record.get("audit_log", []),
                    "queue": [q for q in self._queue_log if q.get("template") in (template, None)],
                    "program": program}
