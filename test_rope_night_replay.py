"""The night, replayed as a LAW. No market, no terminal, no live anything - the four real tickets
of 2026-12-03, fed through the mirror with their own numbers, from the user's own paste.

Why this file exists: the rope fix was proven on ONE planted shape (a SELL, accepted on the first
knock). Tonight's four tickets cover all four corners - SELL/BUY x broken-tp/broken-sl - and each
one failed for a DIFFERENT reason:

  104625168  SELL  eye 3693.10  bank 3667.35  sl 3701.60  tp 3667.47   attempts 1  -> -0.12, one beat
  104632664  BUY   eye 3692.80  bank 3667.62  sl 3680.10  tp 3699.15   attempts 2  -> +6.36
  104635813  BUY   eye 3696.40  bank 3670.56  sl 3683.67  tp 3702.76   attempts 2  -> -12.73
  104640258  SELL  eye 3696.80  bank 3671.90  sl 3703.63  tp 3674.03   attempts 2  -> +0.57

Three of the four only SURVIVED because the broker rejected the first send and `_send:339-347`
re-quoted and slid the bracket by the difference. That is not a law, it is a coin. This file makes
it a law: after the patch the distances hold and the brackets are legal **whether or not the bank
says no first**.

Run:  python3 -m pytest test_rope_night_replay.py -q
"""

import test_factory2 as T

# (ticket, side, eye, bank quote we would trade at, paper sl, paper tp, gap the diary recorded)
NIGHT = [
    ("104625168", "SELL", 3693.10, 3667.35, 3701.60, 3667.47, -25.75),
    ("104632664", "BUY", 3692.80, 3667.62, 3680.10, 3699.15, -25.18),
    ("104635813", "BUY", 3696.40, 3670.56, 3683.67, 3702.76, -25.84),
    ("104640258", "SELL", 3696.80, 3671.90, 3703.63, 3674.03, -24.90),
]


class _Retry(T._Cfg):
    """The house's own pattern (test_factory2.py:2515-2517): subclass for ONE knob, pass an INSTANCE.
    `MT5_RETRY_MAX=0` in the base fixture means a rejected first knock is never retried - which would
    silently turn the 'bank said no' leg of the test below into a copy of the other leg."""
    MT5_RETRY_MAX = 1


def _run(ticket, side, eye, bank, sl, tp, seq=None, shift=False, cfg=None):
    fake = T.FakeMT5()
    bid, ask = (bank, bank + 0.01) if side == "SELL" else (bank - 0.01, bank)
    fake.tick = T._Tick(bid, ask)
    if seq:
        fake._seq = list(seq)
        if shift:
            fake._shift = True
    pen = []
    import tools.factory2_exec as fx
    m = fx.DemoMirror(mt5mod=fake, config_mod=cfg or T._Cfg(), pen=lambda r: pen.append(r),
                      print_fn=lambda s: None)
    m.arm()
    shadow = {"pos": {"side": side, "sl": sl, "tp": tp, "tp_at_open": tp, "sl_at_open": sl,
                      "volume": 0.01, "ticket": "SHADOW/night:" + ticket}}
    acts = m.sync(shadow, eye)
    return fake, pen, acts


def test_the_ladder_keeps_its_distances_and_its_side_legality_for_every_ticket():
    for ticket, side, eye, bank, sl, tp, gap in NIGHT:
        fake, pen, acts = _run(ticket, side, eye, bank, sl, tp)
        assert acts == ["OPENED"], (ticket, acts)
        sent = fake.sends[0]
        dsl = sl - eye                      # what the PAPER asked for, measured from the EYE
        dtp = eye - tp
        assert round(sent["sl"] - sent["price"], 2) == round(dsl, 2), (
            f"{ticket}: asked for {dsl:+.2f} above/below, the broker got {sent['sl'] - sent['price']:+.2f}")
        assert round(sent["price"] - sent["tp"], 2) == round(dtp, 2), (
            f"{ticket}: asked for {dtp:.2f} of target, the broker got {sent['price'] - sent['tp']:.2f}")
        if side == "SELL":
            assert sent["tp"] < sent["price"] < sent["sl"], (
                f"{ticket} BORN BROKEN: a SELL's target must sit BELOW its price")
        else:
            assert sent["sl"] < sent["price"] < sent["tp"], (
                f"{ticket} BORN BROKEN: a BUY's stop must sit BELOW its price")
        row = [r for r in pen if r.get("act") == "OPEN"][-1]
        assert row["px_eye"] == round(eye, 2) and row["gap"] == round(gap, 2) or abs(
            row["gap"] - gap) <= 0.02, (ticket, row)          # both frames, or the Book is blind again


def test_safety_does_not_depend_on_the_broker_saying_no():
    """The exact asymmetry that cost the night: attempts 1 vs attempts 2 must land on the SAME ladder."""
    for ticket, side, eye, bank, sl, tp, gap in NIGHT:
        calm, _, a1 = _run(ticket, side, eye, bank, sl, tp)
        storm, _, a2 = _run(ticket, side, eye, bank, sl, tp, seq=[10004, 10009], shift=True,
                            cfg=_Retry())                      # REQUOTE then DONE, price moves 1.00
        assert a1 == a2 == ["OPENED"], (ticket, a1, a2)
        assert len(storm.sends) == 2, "the retry never happened - the test would be a mirror of itself"
        s1, s2 = calm.sends[0], storm.sends[-1]
        assert round(s1["sl"] - s1["price"], 2) == round(s2["sl"] - s2["price"], 2), (ticket, "sl drift")
        assert round(s1["price"] - s1["tp"], 2) == round(s2["price"] - s2["tp"], 2), (ticket, "tp drift")


def test_the_gap_is_visible_in_the_book_not_only_in_the_price():
    ticket, side, eye, bank, sl, tp, gap = NIGHT[0]
    fake, pen, _ = _run(ticket, side, eye, bank, sl, tp)
    row = [r for r in pen if r.get("act") == "OPEN"][-1]
    assert {"px", "px_eye", "px_bank", "sl", "tp", "gap"} <= set(row), sorted(row)
    assert row["px"] == row["px_bank"], "the sent price must BE the bank quote, or the map is a wish"
