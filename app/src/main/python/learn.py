"""Učenie z ručných obchodov (virtuálnych). Žiadna záruka zisku: hľadá podobnosť s tvojimi nákupmi.

Nákup: z 5 najpodobnejších tvojich obchodov musia byť aspoň 4 ziskové.
Predaj: typický zisk, pokles od vrcholu a strata, pri ktorých predávaš.
Poistka: ak posledné nákupy „podľa teba“ spolu prerobili, ďalšie sa zastavia.
"""
import calendar
import math
import statistics
import time

KIND = "podľa teba"
BOT_KINDS = ("signál", KIND)
KELLY_MIN, KELLY_PART = 30, 0.25       # od koľkých obchodov a aká časť Kellyho (štvrtina)
NEED_TRADES, NEED_WINS, NEIGHBOURS, GUARD = 10, 5, 5, 8
SCALE = {"h1": 20.0, "h24": 100.0, "liq": 0.5, "vol": 0.5, "age": 0.7, "ratio": 0.5}


def features(p, now):
    """Ako minca vyzerala v chvíli nákupu."""
    try:
        age = (now - calendar.timegm(time.strptime(p["created"][:19], "%Y-%m-%dT%H:%M:%S"))) / 3600
    except (ValueError, TypeError, KeyError):
        return None
    return {"h1": p["change_h1"], "h24": p["change_h24"], "liq": math.log10(max(p["liquidity"], 1)),
            "vol": math.log10(max(p["volume"], 1)), "age": math.log10(max(age, 0) + 0.1),
            "ratio": min(p["buys"] / (p["sells"] + 1), 5.0)}


def settings(state):
    return dict({"buy": True, "myexit": False, "since": 0, "kelly": True, "auto": True}, **state.get("learn", {}))


def examples(trades):
    return [t for t in trades if t.get("kind") == "ručne" and t.get("f")]


def distance(a, b):
    return math.sqrt(sum(((a[k] - b[k]) / s) ** 2 for k, s in SCALE.items()))


def ready(trades):
    done = examples(trades)
    return len(done) >= NEED_TRADES and sum(t["pnl"] > 0 for t in done) >= NEED_WINS


def matches(trades, f):
    """True, ak sa minca podobá na tvoje ziskové nákupy."""
    if not f or not ready(trades):
        return False
    near = sorted(examples(trades), key=lambda t: distance(f, t["f"]))[:NEIGHBOURS]
    wins = [t for t in near if t["pnl"] > 0]
    return len(wins) >= NEIGHBOURS - 1 and distance(f, wins[0]["f"]) <= 2.0


def exits(trades):
    """Tvoje zvyky pri predaji. Kým je málo príkladov, hodnota chýba a platia nastavenia bota."""
    sold = [t for t in trades if t.get("reason") == "predal si ručne" and "gain" in t]
    win = [t for t in sold if t["gain"] > 0]
    loss = [-t["gain"] for t in sold if t["gain"] <= 0]
    out = {}
    if len(win) >= NEED_WINS:
        out["gain"] = min(max(statistics.median(t["gain"] for t in win), 0.03), 2.0)
        out["drop"] = min(max(statistics.median(t["drop"] for t in win), 0.01), 0.15)
        out["minutes"] = statistics.median(t["held"] for t in win)
    if len(loss) >= 3:
        out["loss"] = min(max(statistics.median(loss), 0.03), 0.2)
    return out


def own_trades(state):
    """Nákupy podľa teba od posledného zapnutia."""
    return [t for t in state["trades"][settings(state)["since"]:] if t.get("kind") == KIND]


def paused(state):
    last = own_trades(state)[-GUARD:]
    return len(last) >= GUARD and sum(t["pnl"] for t in last) < 0


def kelly(trades, kind):
    """Kellyho kritérium f = W - (1 - W) / R z posledných obchodov; None, kým je ich málo."""
    last = [t for t in trades if t.get("kind") == kind and t.get("qty") and t.get("entry")][-100:]
    if len(last) < KELLY_MIN:
        return None
    results = [t["pnl"] / (t["qty"] * t["entry"]) for t in last]
    wins = [r for r in results if r > 0]
    losses = [-r for r in results if r <= 0]
    if not wins:
        return -1.0
    if not sum(losses):
        return 1.0
    share = len(wins) / len(results)
    ratio = (sum(wins) / len(wins)) / (sum(losses) / len(losses))
    return share - (1 - share) / ratio


def status(state):
    done, own = examples(state["trades"]), own_trades(state)
    return dict(settings(state), examples=len(done), wins=sum(t["pnl"] > 0 for t in done),
                need=NEED_TRADES, needWins=NEED_WINS, ready=ready(state["trades"]),
                paused=paused(state), exits=exits(state["trades"]),
                own=len(own), ownPnl=sum(t["pnl"] for t in own), kellyMin=KELLY_MIN,
                kellyBy={k: {"n": sum(t.get("kind") == k for t in state["trades"]),
                             "f": kelly(state["trades"], k)} for k in BOT_KINDS})
