# Watch a folder of personal statements

This example watches a folder of bank and card statements, not a payouts pipeline. Every file in
`statements/` is read once through the one Rust reader (`quarter-ingest`) and handed to the vendored
`quarter.nickel.recurring` analysis; three monitors raise alerts on what it finds.

| Monitor (`when`) | Fires on | In this example |
|---|---|---|
| `new_subscription` | a newly-seen recurring payee, first seen in the last cycle of the period | `AURORA CLOUD VPN` (starts in the last months of the window) |
| `price_rise` | a recurring payee whose amount only ever rose | `TUNEWAVE MUSIC` (monthly charge stepped up partway through the year) |
| `duplicate_charge` | the same payee and amount, same direction, within three days | `LAKESIDE PHARMACY` (charged twice) |

The hard part of a monitor like this is *not* alarming on things that look similar but are not:

- a **refund** (`CLOUDBOX STORAGE` credited back) is an opposite-sign line for a recurring payee, so
  the proofs engine names it a `refund`, never a price change or a new subscription;
- a **variable** bill (`CITY POWER AND LIGHT`) recurs but its amount swings, so it is a `variable`,
  never a `price_rise`;
- a payee whose only moving part is a **store number** (`BEAN THERE COFFEE #2408`, `#7955`, ...)
  normalises to one payee (`BEAN THERE COFFEE`) with irregular gaps, so it never recurs at all.

None of those three fires here, by construction.

## Run it

```sh
export QUARTER_INGEST_BIN=/path/to/quarter-ingest      # https://github.com/quarterso/ingest/releases
sh examples/watch-personal/run.sh
```

The run appends to `alerts.jsonl` (hash-chained, one line per alert) and `runs.jsonl` (one line per
run), beside a copy of this folder in a temp dir. `quarter-watch alerts .`, `alerts verify .`,
`mute`/`unmute` and `dashboard .` all work on it exactly as for a pipeline watch.

## Masking

An amount or counterparty figure is never written to `alerts.jsonl`. To be paged, add an `[[alert]]`
with `to = "email"` or `to = "slack"` (delivery reads `QUARTER_SMTP_URL`, `QUARTER_ALERT_TO`,
`QUARTER_SLACK_WEBHOOK` from the environment only). The message carries no amount unless that
`[[alert]]` sets `send_amounts = true`. A secret written into the file is refused at its line.

## The data is made up

The statements are the four simulated people from the Watch test suite. Every name, amount and date
is invented; nothing here is a real person or account.
