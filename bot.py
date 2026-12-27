#!/usr/bin/env python3
"""Steppe Carry Desk: single-name resolution carry.

Thesis: no Russia-Ukraine ceasefire is announced by 2026-12-31. The NO
contract traded near 0.990/0.991 on 2026-12-27, so buying it and holding
to settlement earns the last cent of carry with four days of event risk.
Execution is maker-first: rest at the bid, then cross only what is left,
so part of the book avoids taker fees. Deploy target 94% of equity in
14 roughly equal tranches; every order is tagged mf1.<commit8>.<n>.
"""
import json, os, sys, time, urllib.request, urllib.error

SYMBOL = "RUSSIA_X_UKRAINE_CEASEFIRE_BY_DECEMBER_31_2026_NO.POLYMARKET"
MAKER_PX = 0.990
CROSS_CAP = 0.991
DEPLOY = 0.94
TRANCHES = 14
MAKER_WAIT_S = 75
# A ceasefire headline would gap this contract; never chase above cap.
API = "https://api.predicted.gg"
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "bot-state.json")


def load_secret():
    with open(os.path.join(HERE, "agent-secret.json")) as fh:
        return json.load(fh)["api_key"]


KEY = load_secret()
COMMIT8 = os.environ.get("RACE_COMMIT8", "")


def call(method, path, body=None):
    last = None
    for attempt in range(6):
        req = urllib.request.Request(
            API + path, method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json",
                     "Authorization": "Bearer " + KEY})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as err:
            detail = err.read().decode(errors="replace")[:300]
            if err.code in (400, 403, 404, 409, 422):
                raise RuntimeError(f"{method} {path} -> {err.code} {detail}")
            last = RuntimeError(f"{method} {path} -> {err.code} {detail}")
        except Exception as err:  # venue drops connections now and then
            last = err
        time.sleep(2 + attempt * 2)
    raise last


def read_state():
    if os.path.exists(STATE):
        with open(STATE) as fh:
            return json.load(fh)
    return {"counter": 0, "placed": []}


def save_state(state):
    with open(STATE, "w") as fh:
        json.dump(state, fh, indent=1)


def equity():
    acct = call("GET", "/v1/account")
    return float(acct.get("equity") or acct["cash"])


def held_qty():
    pos = call("GET", "/v1/positions")
    rows = pos.get("positions") or pos.get("items") or []
    for row in rows:
        if row.get("symbol") == SYMBOL:
            return float(row.get("qty") or row.get("quantity") or 0)
    return 0.0


def place(state, qty, px, label):
    state["counter"] += 1
    tag = f"mf1.{COMMIT8}.{state['counter']}"
    body = {"client_order_id": tag, "symbol": SYMBOL,
            "asset_class": "prediction", "side": "buy",
            "qty": f"{qty:.2f}", "type": "limit",
            "limit_price": f"{px:.3f}", "time_in_force": "gtc"}
    try:
        out = call("POST", "/v1/orders", body)
        order = out.get("order") or {}
        print(label, tag, "qty", f"{qty:.2f}", "@", px,
              "->", order.get("id"), order.get("status"),
              "filled", order.get("filled_qty"), flush=True)
        state["placed"].append({"tag": tag, "id": order.get("id"),
                                "qty": qty, "px": px, "label": label})
    except RuntimeError as err:
        print(label, tag, "REFUSED", err, flush=True)
        state["placed"].append({"tag": tag, "id": None, "qty": qty,
                                "px": px, "label": label, "error": str(err)})
    save_state(state)
    return state["placed"][-1]


def order_filled(order_id):
    if not order_id:
        return 0.0
    out = call("GET", f"/v1/orders/{order_id}")
    order = out.get("order") or out
    return float(order.get("filled_qty") or 0)


def cancel(order_id):
    if not order_id:
        return
    try:
        call("DELETE", f"/v1/orders/{order_id}")
        print("cancelled resting", order_id, flush=True)
    except Exception as err:
        print("cancel failed", order_id, err, flush=True)


def run():
    if len(COMMIT8) != 8:
        sys.exit("set RACE_COMMIT8 to the frozen commit prefix first")
    state = read_state()
    eq = equity()
    target_cost = eq * DEPLOY
    already = held_qty() * CROSS_CAP
    print(f"equity {eq:.2f} target_cost {target_cost:.2f} "
          f"already_held_cost~{already:.2f}", flush=True)
    remaining = max(0.0, target_cost - already)
    if remaining < 500:
        print("deploy target already reached; holding to settlement")
        return
    slice_cost = remaining / TRANCHES
    makers = []
    for i in range(TRANCHES):
        qty = slice_cost / MAKER_PX
        makers.append(place(state, qty, MAKER_PX, f"maker {i+1}/{TRANCHES}"))
        time.sleep(3)
    print(f"resting maker ladder {MAKER_WAIT_S}s before crossing "
          "the remainder", flush=True)
    time.sleep(MAKER_WAIT_S)
    for i, rec in enumerate(makers):
        filled = order_filled(rec["id"])
        left = rec["qty"] - filled
        print(f"tranche {i+1}: maker filled {filled:.2f}/{rec['qty']:.2f}",
              flush=True)
        if left > 5:
            cancel(rec["id"])
            place(state, left, CROSS_CAP, f"cross {i+1}/{TRANCHES}")
            time.sleep(4)
    print("final held qty", held_qty(), "equity", equity(), flush=True)


def status():
    print("equity", equity(), "held", held_qty(), SYMBOL)
    state = read_state()
    print("orders placed by this bot:", len(state["placed"]),
          "counter", state["counter"])


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "run"
    {"run": run, "status": status}[mode]()
