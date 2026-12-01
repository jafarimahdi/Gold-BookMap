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
import gzip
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

STAMP = "gates.statement.2026-12-01.6"           # .6 = MIXED-DAY TRUTH: soften needs NOTHING unwatched left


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






def prior_diary_tickets(ddir, day, wanted, back_days=14):
    """v.3 helper, PURE on (folder, day): read the diary notebooks of the PREVIOUS days
    (raw or folded .gz coat - a finished day is usually folded) newest-first, and report
    which wanted tickets they named and on which day. No broker, no clock - the sea of
    torn pages, testable in a temp folder."""
    want = {str(w) for w in wanted}
    found_days, named = [], set()
    a = datetime.strptime(day.replace("-", ""), "%Y%m%d")
    for k in range(1, back_days + 1):
        if not want:
            break
        pn = (a - timedelta(days=k)).strftime("%Y%m%d")
        for cand in (Path(ddir) / f"gates_shadow_{pn}.jsonl",
                     Path(ddir) / f"gates_shadow_{pn}.jsonl.gz"):
            if not cand.exists():
                continue
            try:
                fh = (gzip.open(cand, "rt", encoding="utf-8", errors="replace")
                      if cand.suffix == ".gz" else
                      open(cand, "r", encoding="utf-8", errors="replace"))
                with fh as f:
                    for ln in f:
                        try:
                            rec = json.loads(ln)
                        except Exception:
                            continue
                        if rec.get("line_kind") == "order" and rec.get("ticket") is not None:
                            t = str(rec["ticket"])
                            if t in want:
                                named.add(t)
                                if pn not in found_days:
                                    found_days.append(pn)
            except OSError:
                continue
    return {"named": sorted(named), "days": found_days}


def attribute_overnight(unwatched, prior_named):
    """v.3, THE OVERNIGHT RULE - born the night 103925889 came home at the broker while the
    hall slept (2026-12-01): a coin born YESTERDAY and buried TODAY is not automatically a
    smuggler - the crumb-law read only TODAY's notebook, where a ticket opened on an earlier
    day was never written. prior_named = tickets our diaries named on PREVIOUS days.
    A match there means TORN PAGE (the finding moves to the tool's scope, not the shop's
    conduct); no match anywhere means the wolf is real. The verdict word UNWATCHED is never
    softened for a coin no notebook ever named - fail-closed stays the floor."""
    prior = {str(x) for x in (prior_named or [])}
    overnight = [u for u in (unwatched or []) if str(u) in prior]
    still = [u for u in (unwatched or []) if str(u) not in prior]
    return {"overnight": overnight, "unwatched": still}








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
    overnight = []
    if r["unwatched"]:
        pv = prior_diary_tickets(dpath.parent, day, r["unwatched"])
        overnight = attribute_overnight(r["unwatched"], pv["named"])["overnight"]
        if overnight:
            r["unwatched"] = [u for u in r["unwatched"] if str(u) not in
                              {str(x) for x in overnight}]
            print(f"  [overnight] {', '.join(str(x) for x in overnight)}: ticket(s) NAMED in the "
                  f"notebook(s) of {', '.join(pv['days']) or '?'} - torn page, not a crime; "
                  f"the catch-up line lands in TODAY's diary when the organ syncs")
    tail = f" | torn lines in our diary: {torn}" if torn else ""
    # v.6 THE MIXED-DAY TRUTH (self-caught at the certification ask, 12:3x): soften ONLY
    # when the filter left NOTHING unwatched. v.5's bare `if overnight:` let a day holding
    # one torn coin AND one true wolf print "all named" above its own FINDING. Fail-closed
    # never broke (exit stayed 4) - but a headline that lies at a skimmer is still a lie.
    verdict = r["verdict"]
    if overnight and not r["unwatched"]:
        verdict = (f"AGREEMENT (with torn page) - the bank's {r['bank_out']} closed coin(s) "
                   f"are all named in our notebooks, {len(overnight)} of them on EARLIER days")
    elif overnight and r["unwatched"]:
        # v.6 mixed day: name ONLY the true wolves; the torn ones are already honored above.
        verdict = (f"NOT-HEALTHY - {len(r['unwatched'])} coin(s) came home UNWATCHED: "
                   f"{', '.join(str(u) for u in r['unwatched'])} "
                   f"(+{len(overnight)} torn-page coin(s) named on EARLIER days - honored)")
    print(f"  [verdict] bank {r['bank_out']} closed vs our {r['ours']} ticket(s){tail}: "
          f"{verdict}   [{STAMP}]")
    if r["unwatched"] or (r["bank_out"] and not r["ours"] and not overnight):   # v.5
        print("  [verdict] THIS LINE IS THE FINDING - a graded day must not close HEALTHY "
              "while the two notebooks disagree (the +15.18 law, 2026-11-26)")
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
