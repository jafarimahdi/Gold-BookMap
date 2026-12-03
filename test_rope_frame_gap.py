"""A13-deep companion, and the test the ROPE fix was written against.

The night this file exists for (diary `2026-12-03`, tickets `104625168` and friends, read off the
user's own paste): the shop's bracket is computed in EYE currency - the far dock - while the trade
happens at the BANK's quote, the near dock. The two golds sat ~25.75 apart. `factory2_exec.py:179-182`
already owns a rope for that gap (`_mp` = `x + self._basis`), and its docstring even names the wound:
"a rope tied in eye-numbers sat 0.87 from the bank's true entry. Never again." The rope was never
CUT until after the fill (`:405` measures `_basis`, `:188` zeroes it at every new trade), so on the
first knock its length is zero and the eye's ladder reaches the broker whole.

That is exactly why `104625168` - the ONE row with `attempts: 1`, i.e. the bank said yes first time -
carried a take-profit of `3667.47` into a fill of `3667.35` and died inside one beat, while its three
siblings survived fifteen minutes purely because a REJECTED first send made `_send:466-479` re-quote
and slide the bracket by the difference. Safety lived in a failure path.

Run:  python3 -m pytest test_rope_frame_gap.py -q
"""

import test_factory2 as T


EYE = 3900.0                    # the far dock's price for the same metal
BANK_BID, BANK_ASK = 3874.25, 3874.40      # the near dock: 25.75 lower, the night's real gap
GAP = BANK_BID - EYE                        # -25.75, the `basis` the diary recorded
SELL_SL, SELL_TP = 3906.83, 3877.23          # the diary's `104640258` ladder, in EYE currency
BANK_FILL = 3874.40                         # what the broker would book as price_open


class _CfgTight(T._Cfg):
    """Same fixture config, one knob tightened. Subclassed by INHERITANCE of the method, so
    `mt5_initialize` keeps its instance binding (a class-attribute rebind, not a call)."""
    BASIS_MAX = 1.0


def _mirror_on_the_far_dock(cfg_cls=None):
    """The existing fake broker, with the tick MOVED to the near dock and the fill reported back.

    Only two facts are added to the fixture, and both are facts the real broker sends and the old
    fixture was blind to: the bank quotes its own price, and its position record carries
    `price_open`. Everything else is the repo's own harness, unchanged.
    """
    fake = T.FakeMT5(trade_mode=0)
    fake.tick = T._Tick(BANK_BID, BANK_ASK)
    _send = fake.order_send

    def order_send(req):
        res = _send(req)
        if getattr(res, "order", 0) and req.get("action") == fake.TRADE_ACTION_DEAL:
            for p in fake.positions:
                if p.ticket == res.order:
                    p.price_open = float(req.get("price") or 0.0)
        return res

    fake.order_send = order_send
    pen = []
    import tools.factory2_exec as fx
    m = fx.DemoMirror(mt5mod=fake, config_mod=(cfg_cls() if cfg_cls is not None else T._Cfg()),
                      pen=lambda rec: pen.append(rec), print_fn=lambda s: None)
    return m, pen, fake


def test_born_broken_the_killer_shape_is_reproduced():
    """RED BY CONSTRUCTION: with a 25.75 frame gap the SELL target must not sit ABOVE the fill.

    The assertion below is the PATCHED law. Today's code fails it - which is the point of the file:
    it is the test the fix was written against, and if anyone re-introduces the eye anchor this test
    goes red again in under a second.
    """
    m, pen, fake = _mirror_on_the_far_dock()
    m.arm()
    shadow = {"pos": {"side": "SELL", "sl": SELL_SL, "tp": SELL_TP, "tp_at_open": SELL_TP,
                      "sl_at_open": SELL_SL, "volume": 0.01, "ticket": "SHADOW/rope:1"}}
    assert m.sync(shadow, EYE) == ["OPENED"], "the shadow asked for a ticket and did not get one"

    sent = fake.sends[0]
    # 1 · the order is priced at the dock we actually trade on, not the one we merely LOOK at
    assert sent["price"] == round(BANK_BID, 2), (
        f"the order went out at {sent['price']} while the bank quoted {BANK_BID}: the eye anchor "
        "is back - the broker answers a price nobody trades at")
    # 2 · the ladder keeps its DISTANCES but changes its ANCHOR: the same 6.83 above the bank price
    #     and the same 22.77 below it that the paper asked for above and below the eye.
    assert sent["sl"] == round(BANK_BID + (SELL_SL - EYE), 2)
    assert sent["tp"] == round(BANK_BID - (EYE - SELL_TP), 2)
    # 3 · a SELL's target must be BELOW its fill and its stop ABOVE it - born legal, or no trade.
    assert sent["tp"] < BANK_FILL < sent["sl"], (
        f"BORN BROKEN: sl {sent['sl']} / tp {sent['tp']} against a fill of {BANK_FILL} - the "
        "bracket was carried across the frame gap unmapped")
    # 4 · the Book now shows BOTH frames, so a reader can never again ask "who moved this?"
    row = [r for r in pen if r.get("act") == "OPEN"][-1]
    assert row["px"] == sent["price"] and row["sl"] == sent["sl"] and row["tp"] == sent["tp"]
    #     (the fake broker echoes our own price as the fill, so px_bank == the price we sent; the
    #      real bank would answer its own number, and BOTH would now be visible)
    assert row["px_eye"] == EYE and row["px_bank"] == sent["price"]
    assert row["gap"] == round(GAP, 2)
    # 5 · and the rope that `modify_sl` will keep using is pinned to the PRICE WE SENT, not to the
    #     fill - otherwise every later repair inherits a number measured against a stranger.
    assert abs(m._basis - round(BANK_BID - EYE, 6)) < 1e-9, (
        f"basis {m._basis} is measured against the fill, not the quote we sent")


def test_the_docks_too_far_apart_refuses_by_name():
    """A guard that refuses must say WHY, in the name of the guard (the house's own law)."""
    m, pen, fake = _mirror_on_the_far_dock(_CfgTight)
    m.arm()
    shadow = {"pos": {"side": "SELL", "sl": SELL_SL, "tp": SELL_TP, "tp_at_open": SELL_TP,
                      "sl_at_open": SELL_SL, "volume": 0.01, "ticket": "SHADOW/rope:2"}}
    assert m.sync(shadow, EYE) == ["OPEN-FAILED"]
    assert not fake.positions, "a refused frame gap must not leave a ticket at the broker"
    row = [r for r in pen if r.get("act") == "OPEN"][-1]
    assert row["bucket"] == "REFUSED" and "BASIS" in str(row.get("reason", "")).upper()


def test_no_gap_no_change_the_pure_ladder_is_untouched():
    """The fix must be inert when there is no frame gap - 173 tests of law, none of them rewritten."""
    m, pen, fake = _mirror_on_the_far_dock()
    m.arm()
    shadow = {"pos": {"side": "BUY", "sl": 3899.0, "tp": 3905.0, "tp_at_open": 3905.0,
                      "sl_at_open": 3899.0, "volume": 0.1, "ticket": "SHADOW/rope:3"}}
    assert m.sync(shadow, BANK_ASK) == ["OPENED"]      # eye == bank: nothing to slide
    sent = fake.sends[0]
    assert sent["price"] == round(BANK_ASK, 2)
    assert sent["sl"] == round(BANK_ASK - (BANK_ASK - 3899.0), 2) == 3899.0
    assert sent["tp"] == 3905.0 + (BANK_ASK - BANK_ASK)
