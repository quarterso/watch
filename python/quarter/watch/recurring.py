# SPDX-License-Identifier: Apache-2.0
"""Quarter Watch recurring monitors: alerts over a folder of bank and card statements.

Where ``quarter.watch.engine`` watches a flows pipeline's outputs, this watches what the vendored
``quarter.nickel.recurring`` finds in a folder of statements. One scheduled run reads every file in
the folder through the one Rust reader (``quarter.files``), runs ``recurring.check`` once, and
decides three monitor kinds:

  * ``new_subscription``  -- a newly-seen recurring payee, first seen in the last cycle of the period
                             (the proofs ``new_recurring`` answer, never a refund or a variable payee).
  * ``price_rise``        -- a recurring payee whose amount only ever rose (the proofs ``price_rise``).
  * ``duplicate_charge``  -- the same payee and amount, same direction, within three days (``duplicate``).

The classification is the vendored proofs engine's, so the cases that must never alarm are never
raised here: a refund (opposite sign for a recurring payee) is a ``refund``, a utility whose amount
swings is a ``variable``, and a payee whose only moving part is a store number (``BEAN THERE COFFEE
#1234``) normalises to one payee with irregular gaps and never recurs at all.

Alerts are appended to ``alerts.jsonl`` (hash-chained) and one state line per run to ``runs.jsonl``,
exactly as the pipeline engine does, so ``alerts``, ``alerts verify``, ``mute``/``unmute`` and
``dashboard`` all work unchanged. The same masking rule holds: an amount or counterparty figure is
never written to ``alerts.jsonl`` and never leaves on an email or Slack message unless an ``[[alert]]``
sets ``send_amounts = true``. A secret in the file is refused at its line, as in the pipeline engine.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from quarter import money
from quarter.nickel import recurring as nickel_recurring
from quarter.watch import engine
from quarter.watch.engine import Refused

# Each monitor kind maps to the proofs answer kind it fires on.
WHENS = {
    "new_subscription": "new_recurring",
    "price_rise": "price_rise",
    "duplicate_charge": "duplicate",
}
SECTIONS = {"pipeline", "statements", "monitor", "alert", "schedule"}
STATEMENTS_KEYS = {"dir", "as", "date_format", "fees"}


@dataclass(frozen=True)
class Statements:
    root: Path
    dir: Path
    kind: str
    date_format: str | None
    fees: Path | None


@dataclass(frozen=True)
class Config:
    name: str
    statements: Statements
    monitors: list[engine.Monitor]
    alerts: list[engine.Alert] = field(default_factory=list)


def is_statements_file(path) -> bool:
    """True when ``path`` is a recurring-statements watch file (has a ``[statements]`` table)."""
    path = Path(path)
    if path.suffix != ".toml":
        return False
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return False
    return isinstance(raw, dict) and isinstance(raw.get("statements"), dict)


def _inside(root: Path, text, where: str) -> Path:
    if not isinstance(text, str) or not text:
        raise Refused(f"{where}: want a path")
    resolved = (root / text).resolve()
    if Path(text).is_absolute() or not resolved.is_relative_to(root):
        raise Refused(f"{where}: {text} must stay inside the watch folder")
    return root / text


def _statements(raw: dict, root: Path) -> Statements:
    table = raw.get("statements")
    if not isinstance(table, dict):
        raise Refused("statements: want a table ([statements])")
    for key in table:
        if key not in STATEMENTS_KEYS:
            raise Refused(f"statements: unknown key {key}; use {', '.join(sorted(STATEMENTS_KEYS))}")
    folder = _inside(root, table.get("dir"), "statements dir")
    kind = table.get("as", "csv")
    if not isinstance(kind, str):
        raise Refused("statements: as must be a reader kind, e.g. csv")
    date_format = table.get("date_format")
    if date_format is not None and not isinstance(date_format, str):
        raise Refused('statements: date_format must be a string, e.g. "%m/%d/%Y"')
    fees = _inside(root, table["fees"], "statements fees") if "fees" in table else None
    return Statements(root, folder, kind, date_format, fees)


def _monitors(raw: dict) -> list[engine.Monitor]:
    out: list[engine.Monitor] = []
    seen: set[str] = set()
    from quarter.pipeline import spec

    for i, m in enumerate(raw.get("monitor", []), start=1):
        if not isinstance(m, dict):
            raise Refused(f"monitor {i}: want a table")
        mid = m.get("id")
        if not isinstance(mid, str) or not spec.NAME.fullmatch(mid):
            raise Refused(f"monitor {mid or i}: needs an id of lower-case letters, digits, - and _")
        if mid in seen:
            raise Refused(f"monitor {mid} is named twice")
        seen.add(mid)
        when = m.get("when")
        if when not in WHENS:
            raise Refused(f"monitor {mid}: when = {when!r} is not known; use {', '.join(WHENS)}")
        severity = m.get("severity", "warning")
        if severity not in engine.SEVERITIES:
            raise Refused(f"monitor {mid}: severity {severity!r} is not one of {', '.join(engine.SEVERITIES)}")
        for key in m:
            if key not in {"id", "when", "severity"}:
                raise Refused(f"monitor {mid}: unknown key {key}")
        out.append(engine.Monitor(mid, when, severity, {}))
    return out


def _load(path) -> Config:
    """Read and check a recurring-statements watch file; raise ``Refused`` on a secret or a bad key."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        raise Refused(f"{path}: {e.strerror}") from None

    secret = engine._secret_line(text)
    if secret is not None:
        line, key = secret
        raise Refused(f"alert {key}: {engine.SECRET_SAYS} (line {line})")

    try:
        raw = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise Refused(f"{path.name}: not a valid watch file: {e}") from None
    if not isinstance(raw, dict):
        raise Refused(f"{path.name}: want a table at the top")
    for section in raw:
        if section not in SECTIONS:
            raise Refused(f"unknown section {section}; a statements watch has {', '.join(sorted(SECTIONS))}")

    root = path.parent.resolve()
    statements = _statements(raw, root)
    monitors = _monitors(raw)
    alerts = engine._alerts(raw)

    head = raw.get("pipeline", {})
    if not isinstance(head, dict) or set(head) - {"name"}:
        raise Refused("pipeline: a statements watch takes only an optional name")
    name = head.get("name") or statements.dir.name or path.stem
    return Config(name, statements, monitors, alerts)


def check(path) -> None:
    """Validate a recurring-statements watch file; raise ``Refused`` (with its line) on a problem."""
    _load(path)


def describe(path) -> str:
    """One line describing the file, for ``quarter-watch check``."""
    cfg = _load(path)
    rel = cfg.statements.dir.relative_to(cfg.statements.root).as_posix()
    return (
        f"{cfg.name}: {engine_n(len(cfg.monitors), 'monitor')}, "
        f"{engine_n(len(cfg.alerts), 'alert channel')}, statements in {rel}/"
    )


def engine_n(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


# --------------------------------------------------------------------------- reading the folder


def _read_folder(st: Statements) -> list:
    """Every record in the statements folder, files read in sorted order through the one reader."""
    from quarter import files

    records: list = []
    if not st.dir.is_dir():
        raise Refused(f"statements dir {st.dir} is not a folder")
    for path in sorted(st.dir.iterdir()):
        if not path.is_file() or path.name.startswith("."):
            continue
        records += files.read(path, kind=st.kind or None, date_format=st.date_format)
    return records


# --------------------------------------------------------------------------- the amount, masked


def _amount(answer: dict) -> str | None:
    """The human amount for an answer, shown only when an alert allows amounts. Never written to the log."""
    cur = answer.get("currency") or "USD"
    kind = answer["kind"]
    if kind == "price_rise":
        new = answer.get("new_amount_minor")
        old = answer.get("old_amount_minor")
        change = answer.get("change_minor")
        if new is None:
            return None
        parts = money.fmt(new, cur)
        if old is not None and change is not None:
            parts += f" (was {money.fmt(old, cur)}, +{money.fmt(change, cur)})"
        return parts
    minor = answer.get("amount_minor")
    return money.fmt(minor, cur) if minor is not None else None


def _location(answer: dict) -> str | None:
    lines = answer.get("lines") or []
    if not lines:
        return None
    if answer["kind"] == "duplicate":
        return " and ".join(lines[:2])
    return lines[0]


def _why(answer: dict) -> str:
    """A masked one-line reason: carries the cadence, the citations and the shape, never an amount."""
    kind = answer["kind"]
    payee = answer.get("payee")
    if kind == "new_recurring":
        return f"{payee} is newly recurring ({answer.get('cadence')}), first seen at {_location(answer)}"
    if kind == "price_rise":
        old_line = answer.get("old_line")
        new_line = answer.get("new_line")
        return f"{payee} ({answer.get('cadence')}) rose: {old_line} then {new_line}"
    return f"{payee}: same amount twice within {nickel_recurring.DUPLICATE_DAYS} days ({_location(answer)})"


# --------------------------------------------------------------------------- the run


def run_once(path, now):
    """Perform one scheduled run at the fixed clock ``now`` (aware UTC) over the statements folder."""
    path = Path(path)
    cfg = _load(path)
    folder = path.parent.resolve()
    state = engine._load_state(folder)

    run_no = state["run_counter"] + 1
    state["run_counter"] = run_no
    day = now.astimezone(engine.UTC).date().isoformat()

    records = _read_folder(cfg.statements)
    fees = str(cfg.statements.fees) if cfg.statements.fees else None
    result = nickel_recurring.check(records, fees=fees)

    # Group the answers that each monitor kind cares about, by payee (the entity).
    by_kind: dict[str, dict[str, dict]] = {k: {} for k in WHENS.values()}
    for ans in result["answers"]:
        bucket = by_kind.get(ans["kind"])
        if bucket is not None and ans.get("payee"):
            bucket[ans["payee"]] = ans

    existing = engine._read_jsonl(folder / engine.ALERTS_FILE)
    chain = {"seq": len(existing) + 1, "prev": existing[-1]["hash"] if existing else None}
    new_lines: list[dict] = []

    def emit(body: dict) -> dict:
        full = {"format": engine.ALERTS_FORMAT, "seq": chain["seq"], **body, "prev_hash": chain["prev"]}
        full["hash"] = engine._sha(engine._canon({k: v for k, v in full.items()}).encode())
        new_lines.append(full)
        chain["seq"] += 1
        chain["prev"] = full["hash"]
        return full

    def dedup(mid: str, entity: str, suffix: str | None = None) -> str:
        key = f"{mid}:{entity}:{day}"
        if suffix:
            key += f":{suffix}"
        return key.lower()

    def page(severity: str) -> tuple[str, str | None]:
        if severity not in engine.PAGE_AT_ONCE:
            return "digest", None
        budget = state["budget"]
        if budget.get("day") != day:
            budget["day"], budget["used"] = day, 0
        if budget["used"] >= engine.PAGING_BUDGET:
            return "digest", f"paging budget of {engine.PAGING_BUDGET} used today"
        budget["used"] += 1
        return "now", None

    def muted(mid: str) -> bool:
        m = state["mutes"].get(mid)
        if not m:
            return False
        return engine._parse(m["from"]) <= now < engine._parse(m["until"])

    def base(mid, status, entity, severity, notify, kind, suffix=None) -> dict:
        return {
            "run": run_no,
            "monitor": mid,
            "status": status,
            "entity": entity,
            "kind": kind,
            "day": day,
            "dedup_key": dedup(mid, entity, suffix),
            "severity": severity,
            "notify": notify,
        }

    def deliver(line: dict, location: str | None, amount: str | None) -> None:
        if line["notify"] != "now":
            return
        for ch in cfg.alerts:
            if ch.to == "file":
                continue
            message = engine._message(line, location, amount if ch.send_amounts else None)
            ok, why = engine._send_email(message) if ch.to == "email" else engine._send_slack(message)
            if not ok:
                emit(
                    {
                        "run": run_no,
                        "monitor": "watch-delivery",
                        "status": "delivery_failed",
                        "channel": ch.to,
                        "why": why,
                        "for_alert": line["dedup_key"],
                        "notify": "none",
                    }
                )

    def fire(mon, entity, answer) -> None:
        key = f"{mon.id}\x00{entity}"
        tr = state["events"].get(key)
        location, amount, why = _location(answer), _amount(answer), _why(answer)
        if tr is None or not tr["firing"]:
            notify, budget_why = ("muted", None) if muted(mon.id) else page(mon.severity)
            line = base(mon.id, "fired", entity, mon.severity, notify, mon.when)
            line["why"] = budget_why or why
            emit(line)
            deliver(line, location, amount)
            state["events"][key] = {"firing": True, "first_fired_day": day, "last_line_day": day}
            return
        if day == tr["last_line_day"]:
            return  # a same-day repeat only raises the count, never a new line
        notify = "muted" if muted(mon.id) else "digest"
        line = base(mon.id, "still_firing", entity, mon.severity, notify, mon.when)
        line["why"] = why
        emit(line)
        tr["last_line_day"] = day

    def resolve(mon, entity) -> None:
        key = f"{mon.id}\x00{entity}"
        tr = state["events"].get(key)
        if not tr or not tr["firing"]:
            return
        notify, budget_why = page(mon.severity)
        line = base(mon.id, "resolved", entity, mon.severity, notify, mon.when, suffix="resolved")
        line["cleared_by_run"] = run_no
        if budget_why:
            line["why"] = budget_why
        emit(line)
        deliver(line, None, None)
        tr["firing"] = False

    runs_status: dict[str, str] = {}
    firing_now: dict[str, bool] = {}
    for mon in cfg.monitors:
        current = by_kind[WHENS[mon.when]]
        for entity, answer in sorted(current.items()):
            fire(mon, entity, answer)
        for key, tr in list(state["events"].items()):
            mid, entity = key.split("\x00", 1)
            if mid == mon.id and tr["firing"] and entity not in current:
                resolve(mon, entity)
        firing = any(tr["firing"] for k, tr in state["events"].items() if k.startswith(f"{mon.id}\x00"))
        runs_status[mon.id] = ("firing, muted" if muted(mon.id) else "firing") if firing else "clean"
        firing_now[mon.id] = firing

    counts: dict[str, int] = {}
    for mon in cfg.monitors:
        if not firing_now.get(mon.id):
            continue
        dc = state["day_counts"].setdefault(mon.id, {"day": None, "n": 0})
        dc["n"] = dc["n"] + 1 if dc["day"] == day else 1
        dc["day"] = day
        counts[mon.id] = dc["n"]

    if new_lines:
        with (folder / engine.ALERTS_FILE).open("a", encoding="utf-8") as fh:
            for line in new_lines:
                fh.write(engine.json.dumps(line, sort_keys=True, ensure_ascii=False) + "\n")

    run_line = {"format": engine.RUNS_FORMAT, "run": run_no, "monitors": runs_status}
    if counts:
        run_line["count"] = counts
    with (folder / engine.RUNS_FILE).open("a", encoding="utf-8") as fh:
        fh.write(engine.json.dumps(run_line, sort_keys=True, ensure_ascii=False) + "\n")

    engine._save_state(folder, state)
    return run_line
