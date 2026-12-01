#!/usr/bin/env python3
"""tools/gates_statement.py - the bank's own notebook, read ALOUD and HELD AGAINST OURS.

NEW FILE, JUSTIFIED (LAW #14 applies to paper too): the evening is a fixed order of tools and
this one has a different god from every existing one - it does NOT trust our diary OR the sea;
it asks the BROKER what deals actually happened (`history_deals_get`), reads the day's money
from the bank's mouth, AND reads our own diary's order-lines: the two notebooks are matched
position by position. The wise man's crumb-law, in code: a day where they disagree by even one
coin is NOT a healthy day - the +15.18 coin of 2026-11-26 came home UNWATCHED and this file is
the reason that sentence can never again be true by accident.

READ-ONLY BY CONSTRUCTION: `history_deals_get` queries and NOTHING ELSE; no order_send exists in
this file; arming laws (Law 108 family, LAW 115) untouched - a test can never trade through here
because there is no door. If MetaTrader5 cannot be imported (any analysis box, CI, the keeper's
sandbox), the tool prints its honest skip-line and exits 2 - a missing bank is NAMED, never
hidden (law 5). Our diary is optional by the same law: no diary = the verdict says SO.

usage:  python tools/gates_statement.py [YYYY-MM-DD] [diary.jsonl]
        (default day: today; default diary: data/gates_sandbox/gates_shadow_DAY.jsonl)
"""
import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent          # tools/ bootstrap, same as gates_replay:34-38 -
ROOT = HERE.parent                              # a tool tested only by import has never run
for _p in (str(HERE), str(ROOT)):                # as a script (LAW 112's lesson, verbatim)
    if _p not in sys.path:
        sys.path.insert(0, _p)

STAMP = "gates.statement.2026-11-29.2"           # .2 = THE CRUMB-LAW: reconcile() + the verdict


def reconcile(bank_out_pos, act_tickets):
    """The crumb-law, as ONE pure function - no broker, no file, nothing to fake in a test.

    bank_out_pos: position_ids of the bank's OUT deals today (money that came home).
    act_tickets:  every `ticket` our diary's order-lines named today (any act, any bucket).

    UNWATCHED = the bank closed a coin our book never touched  -> the day is NOT healthy.
    A ticket we hold that the bank shows no OUT for is NOT a finding: the position may still be
    open, or came from an earlier day (that half belongs to the morning read, not the evening -
    inventing a crime here would be grading our own homework with borrowed pencils).
    Both sides compare as STRINGS: real broker tickets are ints, the shadow book's carry the
    "F2/" prefix; str() lets both worlds share one honest function."""
    bank = [str(x) for x in (bank_out_pos or [])]
    ours = {str(t) for t in (act_tickets or []) if t is not None}
    unwatched = [x for x in bank if x not in ours]
    if not bank and not ours:
        verdict = "QUIET - both notebooks are empty, they agree on nothing having happened"
    elif unwatched:
        verdict = f"NOT-HEALTHY - {len(unwatched)} coin(s) came home UNWATCHED: {', '.join(unwatched)}"
    elif bank and not ours:
        verdict = f"NOT-HEALTHY - the bank moved {len(bank)} coin(s) and our diary named NONE"
    else:
        verdict = f"AGREEMENT - the bank's {len(bank)} closed coin(s) all appear in our book"
    return {"bank_out": len(bank), "ours": len(ours), "unwatched": unwatched, "verdict": verdict}


def acts_from_diary(path):
    """Read OUR notebook: every order-line's ticket, whatever the act. Broken lines are counted,
    never trusted (the belt's habit): a torn page must speak, not be skipped silently."""
    tickets, torn = [], 0
    p = Path(path)
    if not p.exists():
        return tickets, -1                        # -1 = the diary does not exist: say so loudly
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except Exception:
            torn += 1
            continue
        if rec.get("line_kind") == "order" and rec.get("ticket") is not None:
            tickets.append(rec["ticket"])
    return tickets, torn


def main(day=None, diary=None):
    day = str(day or time.strftime("%Y-%m-%d"))
    try:
        y, m, d = [int(x) for x in day.split("-")]
        a = datetime(y, m, d)
    except Exception:
        print(f"[statement] bad date {day!r} - use YYYY-MM-DD")
        return 2
    b = a + timedelta(days=1)
    try:
        import MetaTrader5 as mt5
    except ImportError:
        print("[statement] MetaTrader5 not importable here - the bank's notebook lives only "
              "where the terminal lives; the organ skips, kindly and loudly")
        return 2
    if not mt5.initialize():
        print(f"[statement] mt5.initialize failed: {mt5.last_error()!r} - terminal not awake?")
        return 3
    deals = mt5.history_deals_get(a, b, group="*") or []   # group='*' - 'selected' (the Market-
    ins = [x for x in deals if int(x.entry or 0) == 0]     # Watch default) once returned 0 deals
    outs = [x for x in deals if int(x.entry or 0) != 0]   # for a day with five. That was MY bug;
    tot = sum(float(x.profit or 0.0) + float(x.commission or 0.0) + float(x.swap or 0.0)        # the
          for x in deals)                                  # default is now the lesson, not the flag
    print(f"[statement] {day}: the bank says {len(ins)} IN / {len(outs)} OUT deal(s); "
          f"profit+fees+swap = {tot:+.2f}")
    for x in outs:
        print(f"  OUT  pos {x.position_id} price {x.price} profit {float(x.profit or 0.0):+.2f} "
              f"comm {float(x.commission or 0.0):+.2f} swap {float(x.swap or 0.0):+.2f}")
    for x in ins:
        print(f"  IN   pos {x.position_id} price {x.price} vol {x.volume} "
              f"comm {float(x.commission or 0.0):+.2f}")
    # ---- THE CRUMB-LAW: hold the two notebooks against each other ----
    dpath = Path(diary) if diary else ROOT / "data" / "gates_sandbox" / f"gates_shadow_{day.replace('-', '')}.jsonl"
    tickets, torn = acts_from_diary(dpath)
    if torn < 0:
        print(f"  [verdict] OUR notebook unreadable ({dpath}) - the match is SKIPPED, named not hidden")
        return 0
    r = reconcile([x.position_id for x in outs], tickets)
    tail = f" | torn lines in our diary: {torn}" if torn else ""
    print(f"  [verdict] bank {r['bank_out']} closed vs our {r['ours']} ticket(s){tail}: "
          f"{r['verdict']}   [{STAMP}]")
    if r["unwatched"] or (r["bank_out"] and not r["ours"]):
        print("  [verdict] THIS LINE IS THE FINDING - a graded day must not close HEALTHY "
              "while the two notebooks disagree (the +15.18 law, 2026-11-26)")
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
