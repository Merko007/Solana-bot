"""Profesionálne nástroje ako SIMULÁCIA z verejných údajov bez kľúčov. Žiadne príkazy na burzu."""
import logging
import math
import statistics

from api import DEX, ApiError, NetworkError

log = logging.getLogger("bot")
KRAKEN = "https://api.kraken.com/0/public/OHLC?interval=60&pair="
FUTURES = "https://futures.kraken.com/derivatives/api/v3/tickers"
COINS = {"SOL": "SOLUSD", "BTC": "XBTUSD", "ETH": "ETHUSD", "JUP": "JUPUSD", "RAY": "RAYUSD", "WIF": "WIFUSD"}
Z99 = 2.326                # 99 % pri normálnom rozdelení
TAKER = 0.0026             # poplatok za každý obchod jednej nohy
ARB_COST = 0.008           # poplatky a sklz na oboch burzách
SOL_MINT = "So11111111111111111111111111111111111111112"   # pravý SOL, nie menovec
MIN_BASIS = 20.0


def returns(closes):
    return [b / a - 1 for a, b in zip(closes, closes[1:]) if a > 0]


def correlation(a, b):
    n = min(len(a), len(b))
    a, b = a[-n:], b[-n:]
    if n < 20:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    top = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    bottom = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return top / bottom if bottom else None


def var99(closes, periods):
    """Strata, ktorú by cena za deň nemala prekročiť v 99 % dní (podiel z hodnoty). Odhad."""
    moves = returns(closes)
    if len(moves) < 20:
        return None
    return min(Z99 * statistics.pstdev(moves) * math.sqrt(periods), 1.0)


def funding(client):
    """Hodinová sadzba SOL perpetuálu. Kraken ju udáva v USD na kus, preto sa delí cenou."""
    data = client._get(FUTURES, 1.0)
    try:
        row = next(t for t in data["tickers"] if str(t.get("symbol")).upper() == "PF_SOLUSD")
        rate = float(row["fundingRate"]) / float(row["markPrice"])
    except (KeyError, TypeError, ValueError, StopIteration, ZeroDivisionError):
        raise ApiError("sadzba financovania nie je dostupná")
    if not math.isfinite(rate) or abs(rate) > 0.005:
        raise ApiError("nezmyselná sadzba financovania")
    return rate


def hourly_closes(client, pair):
    data = client._get(KRAKEN + pair, 1.1)
    try:
        rows = next(v for k, v in data["result"].items() if k != "last")
        return [float(r[4]) for r in rows[-168:]]          # posledný týždeň
    except (KeyError, TypeError, ValueError, StopIteration, IndexError, AttributeError):
        raise ApiError("ceny %s nie sú dostupné" % pair)


def spread(client, cex):
    """Rozdiel ceny SOL na decentralizovanej a centralizovanej burze."""
    data = client._get(DEX + "tokens/" + SOL_MINT, 0.3)
    best = None
    for pair in (data.get("pairs") or []) if isinstance(data, dict) else []:
        try:
            if (pair["chainId"] == "solana" and pair["baseToken"]["address"] == SOL_MINT
                    and pair["quoteToken"]["symbol"] == "USDC"):
                row = (float(pair["volume"]["h24"]), float(pair["priceUsd"]))
                best = max(best or row, row)
        except (KeyError, TypeError, ValueError):
            continue
    if best is None or cex <= 0:
        raise ApiError("cena na DEX nie je dostupná")
    gap = best[1] / cex - 1
    if not abs(gap) <= 0.05:             # taký rozdiel pri SOL znamená zlý údaj
        raise ApiError("nezmyselná cena na DEX")
    return gap


def refresh(bot):
    """Doplní bot.pro; čo sa nepodarí načítať, ostane prázdne."""
    out, series = {"time": bot.clock()}, {}
    for name, pair in COINS.items():
        try:
            series[name] = hourly_closes(bot.client, pair)
        except NetworkError:
            raise
        except ApiError as e:
            log.warning("Profi: %s", e)
    sol = returns(series.get("SOL", []))
    out["coins"] = [{"name": name, "corr": correlation(sol, returns(closes)), "var": var99(closes, 24)}
                    for name, closes in series.items()]
    try:
        out["funding"] = funding(bot.client)
    except ApiError as e:
        log.warning("Profi: %s", e)
    try:
        out["spread"] = spread(bot.client, series["SOL"][-1])
    except (ApiError, KeyError, IndexError) as e:
        log.warning("Profi: %s", e)
    bot.pro = out


def position_var(bot):
    """VaR otvorených pozícií v €, pri predpoklade, že padnú naraz. None bez údajov."""
    total, known = 0.0, False
    for pool, p in list(bot.state["positions"].items()):
        value = p["qty"] * bot.price(pool)
        share = var99([c["close"] for c in bot.charts.get(pool, [])], 288)     # 5 min sviečky
        total += value * (share if share is not None else 1.0)                  # bez údajov celá suma
        known = True
    return total if known else None


def status(bot):
    out = dict(getattr(bot, "pro", {}))
    out.update(basis=bot.state.get("basis"), positionVar=position_var(bot),
               arbCost=ARB_COST, basisCost=2 * TAKER)
    return out


# ---------- basis trade: polovica sumy spot, polovica short, smer ceny sa vyruší ----------
def accrue(bot):
    """Pripíše financovanie. Za výpadok najviac jednu hodinu, staré sadzby bot nepozná."""
    rate = getattr(bot, "pro", {}).get("funding")
    with bot.lock:
        b = bot.state.get("basis")
        if not b or rate is None:
            return
        now = bot.clock()
        hours = min(max(now - b["last_ts"], 0) / 3600, 1.0)
        bot.commit(lambda: bot.state["basis"].update(
            earned=b["earned"] + b["amount"] / 2 * rate * hours, last_ts=now))


def open_basis(bot, amount):
    try:
        amount = float(str(amount).replace(",", "."))
    except ValueError:
        raise ApiError("Suma musí byť číslo.")
    if getattr(bot, "pro", {}).get("funding") is None:
        raise ApiError("Sadzba ešte nie je načítaná, skús o chvíľu.")
    with bot.lock:
        fee = amount * TAKER                     # dve nohy po polovici sumy
        if bot.state.get("basis"):
            raise ApiError("Basis obchod už beží.")
        if not math.isfinite(amount) or amount < MIN_BASIS or amount + fee > bot.state["cash"]:
            raise ApiError("Zadaj aspoň %.0f € a najviac voľnú hotovosť." % MIN_BASIS)
        bot.update_day()
        now = bot.clock()

        def mutate():
            bot.state["cash"] -= amount + fee
            bot.state["basis"] = {"amount": amount, "earned": 0.0, "fee": fee,
                                  "opened_ts": now, "last_ts": now}
        bot.commit(mutate)


def close_basis(bot, stamp):
    accrue(bot)
    with bot.lock:
        b = bot.state.get("basis")
        if not b:
            raise ApiError("Žiadny basis obchod nebeží.")

        def mutate():
            s = bot.state
            fee_out = b["amount"] * TAKER
            s["cash"] += b["amount"] + b["earned"] - fee_out
            fees = b["fee"] + fee_out
            s["trades"].append({
                "id": s["next_id"], "pair": "SOL basis", "kind": "basis", "qty": 1.0,
                "entry": b["amount"], "exit": b["amount"] + b["earned"], "fees": fees,
                "pnl": b["earned"] - fees, "reason": "zavrel si basis",
                "opened": stamp(b["opened_ts"]), "closed": stamp(bot.clock())})
            s["next_id"] += 1
            del s["basis"]
        bot.commit(mutate)
