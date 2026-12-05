# SPDX-License-Identifier: Apache-2.0
"""Recurring statement monitors (new_subscription, price_rise, duplicate_charge).

These were written test-first, from the W1 contract and the simulated people, before
``quarter.watch.recurring`` existed: the monitors must fire on the right payees AND must not
false-alarm on the three decoys the proofs engine classifies apart:

  * a refund (CLOUDBOX STORAGE credited back) -- an opposite-sign line for a recurring payee;
  * a variable utility (CITY POWER AND LIGHT) -- recurs, but its amount swings;
  * a store-number coffee (BEAN THERE COFFEE #NNNN) -- one payee once normalised, irregular gaps.

The reader-backed cases need the real quarter-ingest binary (QUARTER_INGEST_BIN), as the pipeline
scenarios do; they skip cleanly without it. The simulated people live under QUARTER_SIM_PERSONAL
(default /home/martin/sim-personal/simulated/personal); those cases skip if the folder is absent.
"""

import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples" / "watch-personal"
# The committed fixtures are copies of the four simulated people (made up). QUARTER_SIM_PERSONAL may
# point at the original simulated-people folder instead; both lay a person out the same way.
SIM = Path(os.environ.get("QUARTER_SIM_PERSONAL", str(ROOT / "fixtures" / "watch-personal")))
PEOPLE = ("avery", "blake", "casey", "drew")
CLOCK = datetime(2026, 12, 1, 6, 0, 0, tzinfo=UTC)
# BEAN THERE COFFEE #NNNN is the changing-store decoy; it is not in answers.json (it never recurs).
STORE_CHURN_DECOY = "BEAN THERE"

PIPELINE = """\
[pipeline]
name = "sim-watch"

[statements]
dir = "statements"
as = "csv"

[[monitor]]
id = "new-subscriptions"
when = "new_subscription"
severity = "warning"

[[monitor]]
id = "price-rises"
when = "price_rise"
severity = "warning"

[[monitor]]
id = "duplicate-charges"
when = "duplicate_charge"
severity = "error"

[[alert]]
to = "file"
"""


def _require_reader(test):
    if not os.environ.get("QUARTER_INGEST_BIN"):
        test.skipTest("QUARTER_INGEST_BIN not set: the real reader is needed")


def _engine():
    from quarter.watch import recurring

    return recurring


def _alerts(folder):
    path = Path(folder) / "alerts.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _fired(lines, monitor):
    return sorted(
        {line["entity"] for line in lines if line.get("monitor") == monitor and line.get("status") == "fired"}
    )


def _sim_folder(test, person):
    tmp = tempfile.TemporaryDirectory()
    test.addCleanup(tmp.cleanup)
    folder = Path(tmp.name).resolve()
    (folder / "statements").mkdir()
    (folder / "pipeline.toml").write_text(PIPELINE, encoding="utf-8")
    shutil.copy(SIM / person / "card-signed.csv", folder / "statements" / "card.csv")
    shutil.copy(SIM / person / "checking-signed.csv", folder / "statements" / "checking.csv")
    return folder


def _norm(raw):
    from quarter.nickel.recurring import normalise

    return normalise(raw)


class RecurringExampleTest(unittest.TestCase):
    """The committed example fires all three monitors and none of the decoys."""

    def setUp(self):
        _require_reader(self)
        if not (EXAMPLE / "statements" / "card.csv").is_file():
            self.skipTest("example statements not present")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        shutil.copytree(EXAMPLE, self.folder, dirs_exist_ok=True)

    def test_fires_three_and_no_false_alarms(self):
        eng = _engine()
        eng.run_once(self.folder / "pipeline.toml", now=CLOCK)
        lines = _alerts(self.folder)
        self.assertEqual(_fired(lines, "new-subscriptions"), ["AURORA CLOUD VPN"])
        self.assertEqual(_fired(lines, "price-rises"), ["TUNEWAVE MUSIC"])
        self.assertEqual(_fired(lines, "duplicate-charges"), ["LAKESIDE PHARMACY"])
        text = (self.folder / "alerts.jsonl").read_text(encoding="utf-8")
        for decoy in ("CLOUDBOX", "CITY POWER", STORE_CHURN_DECOY):
            self.assertNotIn(decoy, text, f"decoy {decoy} must not alarm")

    def test_no_amount_leaks_into_the_log(self):
        eng = _engine()
        eng.run_once(self.folder / "pipeline.toml", now=CLOCK)
        text = (self.folder / "alerts.jsonl").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\d+\.\d{2}", text), "no money figure may be written to alerts.jsonl")
        self.assertNotIn("USD", text)

    def test_chain_verifies(self):
        eng = _engine()
        from quarter.watch import engine

        eng.run_once(self.folder / "pipeline.toml", now=CLOCK)
        ok, _detail = engine.verify_chain(self.folder)
        self.assertTrue(ok)


class RecurringSimPeopleTest(unittest.TestCase):
    """Every simulated person: the right price-rise and duplicate payees (per answers.json), no new
    subscription, and none of the three decoys (the refund, the variable utility, the store churn)."""

    def setUp(self):
        _require_reader(self)
        if not (SIM / "avery" / "answers.json").is_file():
            self.skipTest(f"simulated people not present at {SIM}")

    def test_each_person(self):
        eng = _engine()
        for person in PEOPLE:
            with self.subTest(person=person):
                answers = json.loads((SIM / person / "answers.json").read_text(encoding="utf-8"))
                price_rise = _norm(answers["price_rise"][0]["payee"])
                duplicate = _norm(answers["duplicate"][0]["payee"])
                refund = _norm(answers["refund"][0]["payee"])
                variable = _norm(next(r["payee"] for r in answers["recurring"] if r.get("variable")))

                folder = _sim_folder(self, person)
                eng.run_once(folder / "pipeline.toml", now=CLOCK)
                lines = _alerts(folder)

                self.assertEqual(_fired(lines, "price-rises"), [price_rise])
                self.assertEqual(_fired(lines, "duplicate-charges"), [duplicate])
                # No steady, full-period subscription is a *new* subscription.
                self.assertEqual(_fired(lines, "new-subscriptions"), [])

                entities = {line.get("entity") for line in lines}
                self.assertNotIn(refund, entities, f"{person}: the refund must not alarm")
                self.assertNotIn(variable, entities, f"{person}: the variable utility must not alarm")
                text = (folder / "alerts.jsonl").read_text(encoding="utf-8")
                self.assertNotIn(STORE_CHURN_DECOY, text, f"{person}: the store-number churn must not alarm")


class RecurringMaskingTest(unittest.TestCase):
    """An amount rides an email only when the [[alert]] sets send_amounts = true."""

    def setUp(self):
        _require_reader(self)
        if not (EXAMPLE / "statements" / "card.csv").is_file():
            self.skipTest("example statements not present")

    def _run_with_email(self, send_amounts):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name).resolve()
        shutil.copytree(EXAMPLE, folder, dirs_exist_ok=True)
        pipeline = (folder / "pipeline.toml").read_text(encoding="utf-8")
        tail = '\n[[alert]]\nto = "email"\n'
        if send_amounts:
            tail += "send_amounts = true\n"
        (folder / "pipeline.toml").write_text(pipeline + tail, encoding="utf-8")

        sent = []
        from quarter.watch import engine

        def fake(message):
            sent.append(message)
            return True, None

        with mock.patch.object(engine, "_send_email", fake):
            _engine().run_once(folder / "pipeline.toml", now=CLOCK)
        return "\n".join(sent)

    def test_amount_present_only_when_allowed(self):
        # duplicate-charges is severity error, so it pages at once -> an email is sent.
        with_amount = self._run_with_email(send_amounts=True)
        self.assertIn("LAKESIDE PHARMACY", with_amount)
        self.assertIn("23.50", with_amount)

        without_amount = self._run_with_email(send_amounts=False)
        self.assertIn("LAKESIDE PHARMACY", without_amount)
        self.assertNotIn("23.50", without_amount)


class RecurringRefusalTest(unittest.TestCase):
    """Bad files are refused with a clear reason; no reader needed."""

    def _write(self, body):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name).resolve()
        (folder / "statements").mkdir()
        path = folder / "pipeline.toml"
        path.write_text(body, encoding="utf-8")
        return path

    def test_secret_in_alert_is_refused_at_its_line(self):
        eng = _engine()
        from quarter.watch import engine

        body = (
            '[statements]\ndir = "statements"\n\n'
            '[[monitor]]\nid = "d"\nwhen = "duplicate_charge"\n\n'
            '[[alert]]\nto = "slack"\nwebhook = "https://hooks.example/abc"\n'
        )
        with self.assertRaises(engine.Refused) as cm:
            eng.check(self._write(body))
        self.assertIn("line", str(cm.exception))

    def test_unknown_when_is_refused(self):
        eng = _engine()
        from quarter.watch import engine

        body = '[statements]\ndir = "statements"\n\n[[monitor]]\nid = "x"\nwhen = "payout_late"\n'
        with self.assertRaises(engine.Refused):
            eng.check(self._write(body))

    def test_dir_outside_folder_is_refused(self):
        eng = _engine()
        from quarter.watch import engine

        body = '[statements]\ndir = "../escape"\n\n[[monitor]]\nid = "d"\nwhen = "duplicate_charge"\n'
        with self.assertRaises(engine.Refused):
            eng.check(self._write(body))

    def test_is_statements_file(self):
        eng = _engine()
        stmt = self._write('[statements]\ndir = "statements"\n')
        self.assertTrue(eng.is_statements_file(stmt))
        pipe = self._write('[pipeline]\nname = "x"\n\n[[step]]\nuse = "match"\n')
        self.assertFalse(eng.is_statements_file(pipe))


if __name__ == "__main__":
    unittest.main()
