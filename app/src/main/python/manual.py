"""Vyhodnotenie mince na požiadanie a simulovaný nákup za sumu od používateľa."""
import logging
import math
import time

import economy
import learn
import pro
import report
from api import ApiError, check
from engine import age_hours, ema, late_problem, pool_filter, safety_problem, signal_from

log = logging.getLogger("bot")


def own_result(bot, mint):
    """Tvoj aktuálny zisk/strata v %, ak mincu máš."""
    with bot.lock:
        for pool, p in bot.state["positions"].items():
            if p["mint"] == mint and bot.price(pool):
                return (bot.price(pool) / p["entry"] - 1) * 100
    return None


def search(bot, text):
    text = str(text).strip()[:60]
    if not text:
        raise ApiError("Napíš názov mince.")
    found = sorted(bot.client.search(text), key=lambda p: -p["liquidity"])
    matches, seen = [], set()
    for p in found:
        if p["mint"] not in seen:
            seen.add(p["mint"])
            row = {k: p[k] for k in ("pool", "mint", "name", "quote", "liquidity", "volume",
                                     "price", "change_h1", "change_h24")}
            row["own"] = own_result(bot, p["mint"])
            matches.append(row)
    if not matches:
        raise ApiError("Na Solane som nič nenašiel.")
    return {"type": "search", "matches": matches[:5]}


def evaluate(bot, pool, quick=False):
    cfg = bot.cfg
    p = bot.client.pools([check(pool)]).get(pool)
    if not p:
        raise ApiError("Údaje o minci sa nepodarilo načítať.")
    pro, con = [], []
    if quick:
        return _quick(bot, p, pool, pro, con)
    reason = pool_filter(p, cfg, bot.clock())
    (con if reason else pro).append("Trh: " + (reason or "likvidita, objem, vek a obchody vyhovujú"))
    try:
        problem = safety_problem(bot.client.token_info(p["mint"]), bot.client.rugcheck(p["mint"]), cfg)
    except ApiError:
        problem = "kontrolu sa nepodarilo vykonať"
    (con if problem else pro).append("Bezpečnosť: " + (problem or "kontroly prešli (nie je to záruka)"))
    try:
        candles = bot.client.candles(pool, cfg["candle_minutes"], bot.clock())
    except ApiError as e:
        log.warning("Graf: %s", e)
        candles = []
    sig = signal_from(candles, cfg, bot.clock())
    late = late_problem(candles, p["price"], cfg, bot.clock()) if candles else None
    if late:
        con.append("Načasovanie: " + late)
    if not sig:
        con.append("Graf: málo čerstvých údajov")
    elif sig["action"] == "BUY":
        pro.append("Graf: cena rastie, RSI %.0f" % sig["rsi"])
    else:
        con.append("Graf: teraz nie je nákupný signál (RSI %.0f)" % sig["rsi"])
    out = _result(bot, p, pool, pro, con)
    if sig:
        closes = [c["close"] for c in candles]
        short, long = ema(closes, 9)[-1], ema(closes, 21)[-1]
        out["facts"].update(rsi=sig["rsi"], trend=closes[-1] > short > long)
    return out


def _quick(bot, p, pool, pro, con):
    """Bez grafu: iba trh a RugCheck, aby bola odpoveď hneď."""
    reason = pool_filter(p, bot.cfg, bot.clock())
    (con if reason else pro).append("Trh: " + (reason or "likvidita, objem, vek a obchody vyhovujú"))
    try:
        report = bot.client.rugcheck(p["mint"])
        danger = [x.get("name", "?") for x in report.get("risks", [])
                  if str(x.get("level")).lower() == "danger"]
        score = report.get("score_normalised")
        if danger:
            con.append("Kontrola tokenu: " + str(danger[0])[:40])
        elif not isinstance(score, (int, float)) or score > bot.cfg["max_rug_score"]:
            con.append("Kontrola tokenu: rizikové skóre alebo bez výsledku")
        else:
            pro.append("Kontrola tokenu: bez vážneho varovania")
    except ApiError:
        con.append("Kontrola tokenu: teraz nedostupný")
    out = _result(bot, p, pool, pro, con)
    out["quick"] = True
    return out


def _result(bot, p, pool, pro, con):
    cfg = bot.cfg
    cost = 50.0 * (2 * (cfg["fee_rate"] + cfg["slippage"])) + 2 * cfg["network_fee_eur"]
    try:
        age = age_hours(p["created"], bot.clock())
    except (ValueError, TypeError):
        age = None
    facts = {"volume": p["volume"], "age": age, "buys": p["buys"], "sells": p["sells"], "rsi": None,
             "trend": None, "minLiq": cfg["min_liquidity_usd"], "minVol": cfg["min_volume_usd"]}
    return {"type": "eval", "facts": facts, "pool": pool, "name": p["name"], "mint": p["mint"],
            "usd": p["price"], "change": p["change_h24"], "change1": p["change_h1"],
            "own": own_result(bot, p["mint"]), "liquidity": p["liquidity"],
            "yes": not con, "pro": pro, "con": con, "cost50": cost, "cash": bot.state["cash"]}


def buy(bot, pool, amount):
    cfg = bot.cfg
    try:
        amount = float(str(amount).replace(",", "."))
    except ValueError:
        raise ApiError("Suma musí byť číslo.")
    if not math.isfinite(amount) or amount < 1:
        raise ApiError("Najmenšia suma je 1 €.")
    p = bot.client.pools([check(pool)]).get(pool)
    if not p or p["price"] <= 0:
        raise ApiError("Cena nie je dostupná.")
    fx = bot.client.eurusd()
    fee = amount * cfg["fee_rate"] + cfg["network_fee_eur"]
    with bot.lock:
        if any(x["mint"] == p["mint"] for x in bot.state["positions"].values()):
            raise ApiError("Túto mincu už máš.")
        if amount + fee > bot.state["cash"]:
            raise ApiError("Nemáš toľko hotovosti (%.2f €)." % bot.state["cash"])
        bot.update_day()
        bot.add_position(p, amount, fx, cfg["stop_min"], manual=True)
    bot.load_chart(pool)
    after = ("Predáš ju iba ty, bot na ňu nesiahne." if learn.settings(bot.state)["myexit"]
             else "Predá ju bot podľa nastavení.")
    return {"type": "buy", "message": "Kúpené: %s za %.2f €. %s" % (p["name"], amount, after)}


def sell(bot, pool):
    """Simulovaný predaj na pokyn používateľa za aktuálnu cenu."""
    d = bot.client.pools([check(pool)]).get(pool)
    with bot.lock:
        p = bot.state["positions"].get(pool)
        if not p:
            raise ApiError("Túto mincu už nemáš.")
        if not d and p["missing_since"] and bot.clock() - p["missing_since"] >= 3600:
            bot.close_position(pool, 0.0, "token zmizol, strata 100 %")     # odpísal si ju sám
            return {"type": "sell", "message": "Minca zmizla, odpísaná so stratou 100 %."}
        if not d or d["price"] <= 0:
            raise ApiError("Cena nie je dostupná, nepredané.")
        bot.close_position(pool, d["price"] / p["fx"] * (1 - bot.cfg["slippage"]), "predal si ručne")
        trade = bot.state["trades"][-1]
    return {"type": "sell", "message": "Predané: %s, výsledok %+.2f €." % (trade["pair"], trade["pnl"])}


def virtual_money(bot, amount, direction):
    """Vklad (+1) alebo výber (-1) VIRTUÁLNYCH peňazí. Žiadna banka ani peňaženka."""
    try:
        amount = float(str(amount).replace(",", "."))
    except ValueError:
        raise ApiError("Suma musí byť číslo.")
    if not math.isfinite(amount) or not 1 <= amount <= 1_000_000:
        raise ApiError("Zadaj sumu od 1 do 1 000 000 €.")
    with bot.lock:
        if direction < 0 and amount > bot.state["cash"]:
            raise ApiError("Voľná hotovosť je len %.2f €." % bot.state["cash"])
        bot.update_day()

        def mutate():
            s = bot.state
            s["cash"] += direction * amount
            s["day"]["start_equity"] += direction * amount     # nie je to zisk ani strata
            if direction > 0:
                s["initial_capital"] += amount
            else:
                s["withdrawn"] = s.get("withdrawn", 0) + amount
        bot.commit(mutate)
    word = "Pridané" if direction > 0 else "Vybrané"
    return {"type": "money", "message": "%s: %.2f €." % (word, amount)}


def set_learning(bot, key, on):
    if key not in ("buy", "myexit", "kelly", "auto"):
        raise ApiError("Neznáme nastavenie.")
    with bot.lock:
        def mutate():
            s = bot.state
            values = learn.settings(s)
            values[key] = bool(on)
            if key == "buy" and on:
                values["since"] = len(s["trades"])          # po zapnutí sa hodnotí odznova
            if key == "myexit":
                for p in s["positions"].values():
                    if p.get("manual"):
                        p["free"] = bool(on)
            s["learn"] = values
        bot.commit(mutate)
    return {"type": "learn"}


def basis(bot, action, amount):
    stamp = lambda x: time.strftime("%Y-%m-%d %H:%M", time.localtime(x))
    if action == "open":
        pro.open_basis(bot, amount)
    elif action == "close":
        pro.close_basis(bot, stamp)
    else:
        raise ApiError("Neznáma požiadavka.")
    return {"type": "basis"}


def handle(bot, job):
    try:
        kind = job.get("type")
        if kind == "search":
            out = search(bot, job.get("text", ""))
        elif kind == "eval":
            out = evaluate(bot, job.get("pool"), bool(job.get("quick")))
        elif kind in ("deposit", "withdraw"):
            out = virtual_money(bot, job.get("amount"), 1 if kind == "deposit" else -1)
        elif kind == "answer":
            out = economy.answer(bot, job.get("id"), job.get("ok") is True)
        elif kind == "learn":
            out = set_learning(bot, job.get("key"), job.get("on") is True)
        elif kind == "basis":
            out = basis(bot, job.get("action"), job.get("amount"))
        elif kind == "report":
            year = int(job.get("year") or time.localtime().tm_year)
            with bot.lock:
                text = report.build(bot.state["trades"], year)
            out = {"type": "report", "name": "drax-demo-%d.csv" % year, "text": text}
        elif kind == "sell":
            out = sell(bot, job.get("pool"))
        elif kind == "buy":
            out = buy(bot, job.get("pool"), job.get("amount"))
        else:
            raise ApiError("Neznáma požiadavka.")
    except (ApiError, OSError) as e:
        log.warning("Požiadavka z panela: %s", e)
        out = {"type": "error", "message": str(e)[:150]}
    return out
