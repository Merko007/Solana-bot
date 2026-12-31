"""Filtre, stratégia a simulované obchody s memecoinmi."""
import calendar
import copy
import logging
import threading
import time

import learn
from api import ApiError, NetworkError
from indicators import atr, ema, rsi

log = logging.getLogger("bot")
QUOTES = ("SOL", "USDC", "USDT", "WSOL")
NOT_MEMES = ("SOL", "WSOL", "USDC", "USDT", "PYUSD", "JITOSOL", "MSOL", "JUPSOL", "CBBTC", "WBTC", "WETH")


def age_hours(created, now):
    return (now - calendar.timegm(time.strptime(created[:19], "%Y-%m-%dT%H:%M:%S"))) / 3600


def pool_filter(p, cfg, now):
    """Vráti dôvod odmietnutia alebo None."""
    if p["quote"] not in QUOTES or p["name"].upper() in NOT_MEMES:
        return "nie je memecoin pár"
    try:
        age = age_hours(p["created"], now)
    except (ValueError, TypeError):
        return "neznámy vek"
    if age < cfg["min_age_hours"]:
        return "príliš nový"
    if p["liquidity"] < cfg["min_liquidity_usd"]:
        return "malá likvidita"
    if p["volume"] < cfg["min_volume_usd"]:
        return "malý objem"
    if p["change_h24"] > cfg["max_change_h24"]:
        return "už priveľmi vyletel"
    if p["buys"] <= p["sells"]:
        return "prevažujú predaje"
    return None


def late_problem(candles, price, cfg, now):
    """Neoplatí sa naháňať mincu, ktorá už vyletela alebo padá z vrcholu."""
    recent = [c for c in candles if c["time"] >= now - 6 * 3600]
    if not recent:
        return "chýbajú čerstvé údaje"
    high, low = max(c["high"] for c in recent), min(c["low"] for c in recent)
    if price < high * (1 - cfg["max_drop_from_high"]):
        return "už spadla %.0f %% z vrcholu" % ((1 - price / high) * 100)
    if low > 0 and price > low * (1 + cfg["max_rise_6h"]):
        return "už vyletela %.1f-násobne" % (price / low)
    return None


def levels(p):
    """Zisk 1 a zisk 2: tretina a dve tretiny cesty od nákupu k cieľu."""
    step = (p["take"] - p["entry"]) / 3
    return p["entry"] + step, p["entry"] + 2 * step


def sell_line(p, peak, cfg):
    """Cena, pod ktorou sa predá po poklese, a dôvod. Po zisku 1 sa stráži tesnejšie."""
    first, second = levels(p)
    if p.get("free"):              # tvoju mincu predávaš iba ty
        return 0.0, ""
    if peak >= p["take"]:          # nad cieľom drží, kým rastie; predá pri prvom poklese
        return peak * (1 - p.get("lock", cfg["lock_trail"])), "klesá po cieli"
    if "lock" in p:                # kúpené podľa teba: pod tvojím obvyklým ziskom sa neponáhľa
        return p["stop"], "stop-loss"
    if peak >= first:
        return peak * (1 - cfg["lock_trail"]), "poistený zisk %d" % (2 if peak >= second else 1)
    return peak * (1 - cfg["trailing_stop"]), "začal klesať"


def quick_safety(info, report, cfg):
    """Pre nové a prudko rastúce mince: chýbajúce info nevadí, varovanie áno."""
    for key in ("mint_authority", "freeze_authority"):
        if str(info.get(key)).lower() not in ("no", "none", "null"):
            return "dá sa dotlačiť alebo zmraziť"
    if str(info.get("is_honeypot")).lower() in ("true", "yes"):
        return "honeypot"
    risks, score = report.get("risks"), report.get("score_normalised")
    if not isinstance(risks, list) or not isinstance(score, (int, float)):
        return "kontrola tokenu bez výsledku"
    danger = [x.get("name", "?") for x in risks if str(x.get("level")).lower() == "danger"]
    if danger:
        return "Kontrola tokenu: " + str(danger[0])[:30]
    return "Kontrola tokenu skóre %d" % score if score > cfg["max_rug_score"] else None


def group_of(p, cfg, now):
    """'nová', 'raketa' (+200 % za 24 h) alebo None."""
    if p["quote"] not in QUOTES or p["name"].upper() in NOT_MEMES or p["buys"] <= p["sells"]:
        return None
    try:
        age = age_hours(p["created"], now) * 60
    except (ValueError, TypeError):
        return None
    if age <= cfg["new_max_age_minutes"] and p["liquidity"] >= cfg["new_min_liquidity_usd"]:
        return "nová"
    if p["change_h24"] >= cfg["hot_change_h24"] and p["liquidity"] >= cfg["hot_min_liquidity_usd"]:
        return "raketa"
    return None


def signal_from(candles, cfg, now):
    """Momentum na krátkych sviečkach."""
    if len(candles) < cfg["min_candles"] or now - candles[-1]["time"] > 3 * cfg["candle_minutes"] * 60:
        return None
    closes = [c["close"] for c in candles]
    e9, e21, r = ema(closes, 9), ema(closes, 21), rsi(closes, 14)
    a = atr([c["high"] for c in candles], [c["low"] for c in candles], closes, 14)
    close = closes[-1]
    if close <= 0 or a[-1] <= 0:
        return None
    avg_volume = sum(c["volume"] for c in candles[-21:-1]) / 20
    buy = (close > e9[-1] > e21[-1] and cfg["rsi_min"] <= r[-1] <= cfg["rsi_max"]
           and candles[-1]["volume"] > avg_volume * cfg["min_volume_ratio"] and close - e9[-1] <= 1.5 * a[-1])
    return {"action": "BUY" if buy else "WAIT", "close": close, "atr": a[-1], "rsi": r[-1],
            "candle": candles[-1]["time"],
            "score": candles[-1]["volume"] / avg_volume if avg_volume else 0}


def safety_problem(info, report, cfg):
    """Pri chýbajúcom údaji token radšej odmietne."""
    if str(info.get("mint_authority")).lower() != "no":
        return "dá sa dotlačiť (mint)"
    if str(info.get("freeze_authority")).lower() != "no":
        return "dá sa zmraziť"
    if str(info.get("is_honeypot")).lower() in ("true", "yes"):
        return "honeypot"
    try:
        top10 = float(info["holders"]["distribution_percentage"]["top_10"])
    except (KeyError, TypeError, ValueError):
        top10 = None      # nové tokeny tento údaj často ešte nemajú
    if top10 is not None and top10 > cfg["max_top10_percent"]:
        return "top 10 drží %.0f %%" % top10
    risks, score = report.get("risks"), report.get("score_normalised")
    if not isinstance(risks, list) or not isinstance(score, (int, float)):
        return "kontrola tokenu bez výsledku"
    danger = [x.get("name", "?") for x in risks if str(x.get("level")).lower() == "danger"]
    if danger:
        return "Kontrola tokenu: " + str(danger[0])[:30]
    if score > cfg["max_rug_score"]:
        return "Kontrola tokenu skóre %d" % score
    return None


class Bot:
    def __init__(self, cfg, client, store, clock=time.time):
        self.cfg, self.client, self.store, self.clock = cfg, client, store, clock
        self.state = store.load()
        self.pairs, self.tickers, self.signals, self.charts = {}, {}, {}, {}
        self.connection, self.scan_info = "ešte nepripojené", ""
        self.last_check = 0
        self.last_new = 0
        self.lock = threading.RLock()  # panel a sken bežia súčasne
        self.on_update = lambda: None  # prekreslí panel
        self.watch = []       # všetky mince z posledného skenu a ich stav

    # ---------- účet (všetky ceny pozícií sú v EUR kurzom z nákupu) ----------
    def price(self, pool):
        return self.state["prices"].get(pool, 0.0)

    def equity(self):
        fee = self.cfg["fee_rate"]
        with self.lock:
            basis = self.state.get("basis")
            return (basis["amount"] + basis["earned"] if basis else 0) + self.state["cash"] + sum(p["qty"] * self.price(k) * (1 - fee)
                                            for k, p in self.state["positions"].items())

    def update_day(self):
        day, equity = self.state["day"], self.equity()
        today = time.strftime("%Y-%m-%d", time.localtime(self.clock()))
        if day["date"] != today:
            day.update(date=today, start_equity=equity, halted=False)
        if day["start_equity"] > 0 and day["start_equity"] - equity >= day["start_equity"] * self.cfg["daily_loss_limit"] - 1e-9:
            day["halted"] = True

    def daily_loss(self):
        return max(0.0, self.state["day"]["start_equity"] - self.equity())

    def daily_remaining(self):
        day = self.state["day"]
        if day["halted"]:
            return 0.0
        return max(0.0, day["start_equity"] * self.cfg["daily_loss_limit"] - self.daily_loss())

    def commit(self, mutate):
        with self.lock:
            before = copy.deepcopy(self.state)
            try:
                mutate()
                self.store.save(self.state)
            except BaseException:
                self.state = before
                raise

    # ---------- obchody ----------
    def open_position(self, p, sig, fx, kind="signál"):
        with self.lock:
            return self._open_position(p, sig, fx, kind)

    def _open_position(self, p, sig, fx, kind):
        cfg, st, now, pool = self.cfg, self.state, self.clock(), p["pool"]
        self.update_day()
        if kind != "podľa teba" and not learn.settings(st)["auto"]:
            return False
        if (pool in st["positions"] or st["day"]["halted"]
                or self.auto_count() >= cfg["max_positions"]
                or any(x["mint"] == p["mint"] for x in st["positions"].values())
                or now - st["last_exit_ts"].get(p["mint"], 0) < cfg["cooldown_hours"] * 3600):
            return False
        # cena medzi sviečkou a nákupom nesmie utiecť ani sa zrútiť
        if abs(p["price"] / sig["close"] - 1) > cfg["max_chase"]:
            return False
        fee, slip, net = cfg["fee_rate"], cfg["slippage"], cfg["network_fee_eur"]
        entry = p["price"] / fx * (1 + slip)
        stop_pct = min(max(2 * sig["atr"] / sig["close"], cfg["stop_min"]), cfg["stop_max"])
        stop, take = entry * (1 - stop_pct), entry * (1 + cfg["reward_risk"] * stop_pct)
        loss_share = (1 + fee) - (1 - stop_pct) * (1 - slip) * (1 - fee)
        equity = self.equity()
        risk = cfg["risk_per_trade"]
        if learn.settings(st)["kelly"]:
            f = learn.kelly(st["trades"], kind)
            if f is not None:                  # riziko iba znižuje, nikdy nezvyšuje
                if f <= 0:
                    return False
                risk = min(risk, f * learn.KELLY_PART)
        cost = min((equity * risk - 2 * net) / loss_share,
                   equity * cfg["max_position_fraction"], (st["cash"] - net) / (1 + fee))
        if cost < cfg["min_trade_eur"] or cost * loss_share + 2 * net > self.daily_remaining() + 1e-9:
            return False
        self.add_position(p, cost, fx, stop_pct, kind=kind)
        return True

    def auto_count(self):
        return sum(1 for x in self.state["positions"].values() if not x.get("manual"))

    def buy_like_you(self, pools, fx):
        """Kúpi mince podobné tvojim ziskovým ručným nákupom. Vráti {pool: stav}."""
        result, checked, trades = {}, 0, self.state["trades"]
        if not learn.settings(self.state)["buy"] or learn.paused(self.state) or not learn.ready(trades):
            return result
        for p in pools:
            if checked >= 3 or self.state["day"]["halted"] or self.auto_count() >= self.cfg["max_positions"]:
                break
            if (p["quote"] not in QUOTES or p["name"].upper() in NOT_MEMES or p["pool"] in self.state["positions"]
                    or p["liquidity"] < self.cfg["new_min_liquidity_usd"]
                    or not learn.matches(trades, learn.features(p, self.clock()))):
                continue
            checked += 1
            try:
                problem = safety_problem(self.client.token_info(p["mint"]),
                                         self.client.rugcheck(p["mint"]), self.cfg)
                if problem:
                    result[p["pool"]] = "podobá sa na tvoje, ale: " + problem
                    continue
                fresh = self.client.pools([p["pool"]]).get(p["pool"])
                if fresh and self.open_position(fresh, {"close": p["price"], "atr": 0}, fx, learn.KIND):
                    self.use_your_exits(p["pool"])
                    result[p["pool"]] = "KÚPENÉ (%s)" % learn.KIND
                    self.on_update()
            except NetworkError:
                raise
            except ApiError as e:
                log.warning("%s: %s", p["name"], e)
        return result

    def use_your_exits(self, pool):
        yours = learn.exits(self.state["trades"])

        def mutate():
            p = self.state["positions"][pool]
            if "loss" in yours:
                p["stop"] = p["entry"] * (1 - yours["loss"])
            if "gain" in yours:
                p.update(take=p["entry"] * (1 + yours["gain"]), lock=yours["drop"],
                         hold=max(2 * yours["minutes"] / 60, 0.25))
        self.commit(mutate)

    def add_position(self, p, cost, fx, stop_pct, manual=False, kind="signál"):
        cfg, now, pool = self.cfg, self.clock(), p["pool"]
        entry = p["price"] / fx * (1 + cfg["slippage"])
        stop, take = entry * (1 - stop_pct), entry * (1 + cfg["reward_risk"] * stop_pct)
        qty, entry_fee = cost / entry, cost * cfg["fee_rate"] + cfg["network_fee_eur"]

        def mutate():
            s = self.state
            s["cash"] -= cost + entry_fee
            s["positions"][pool] = {
                "id": s["next_id"], "name": p["name"], "mint": p["mint"], "qty": qty,
                "entry": entry, "stop": stop, "take": take, "entry_fee": entry_fee, "fx": fx,
                "liquidity": p["liquidity"], "opened_ts": now, "scanned_until": now,
                "missing_since": 0, "peak": p["price"] / fx, "manual": manual,
                "kind": "ručne" if manual else kind}
            if manual:
                s["positions"][pool].update(f=learn.features(p, now), free=learn.settings(s)["myexit"])
            s["prices"][pool] = p["price"] / fx
            s["next_id"] += 1
        self.commit(mutate)
        log.info("SIM NÁKUP %s za %.2f € (%s)%s", p["name"], cost, p["mint"],
                 " ručne" if manual else "")

    def close_position(self, pool, fill, reason):
        with self.lock:
            if pool in self.state["positions"]:
                self._close(pool, fill, reason)

    def _close(self, pool, fill, reason):
        now = self.clock()

        def mutate():
            s = self.state
            p = s["positions"].pop(pool)
            proceeds = p["qty"] * fill
            exit_fee = proceeds * self.cfg["fee_rate"] + (self.cfg["network_fee_eur"] if proceeds else 0)
            s["cash"] += proceeds - exit_fee
            stamp = lambda x: time.strftime("%Y-%m-%d %H:%M", time.localtime(x))
            sold = fill / (1 - self.cfg["slippage"])      # cena pred sklzom
            extra = {}
            if p.get("f"):
                extra["f"] = p["f"]
            if reason == "predal si ručne":            # z toho sa učí, kedy predávaš
                extra.update(gain=sold / p["entry"] - 1, held=(now - p["opened_ts"]) / 60,
                             drop=max(0.0, 1 - sold / max(p.get("peak", sold), sold)))
            s["trades"].append(dict(extra, **{
                "id": p["id"], "pair": p["name"], "qty": p["qty"], "entry": p["entry"],
                "exit": fill, "fees": p["entry_fee"] + exit_fee, "reason": reason,
                "pnl": proceeds - exit_fee - p["qty"] * p["entry"] - p["entry_fee"],
                "kind": p.get("kind", "ručne" if p.get("manual") else "signál"),
                "opened": stamp(p["opened_ts"]), "closed": stamp(now)}))
            s["last_exit_ts"][p["mint"]] = now
        self.commit(mutate)
        log.info("SIM PREDAJ %s (%s)", self.state["trades"][-1]["pair"], reason)
        try:
            self.store.export_csv(self.state["trades"])
        except OSError as e:
            log.warning("CSV: %s", e)

    def replay(self, pool):
        """Po výpadku skontroluje 5 min sviečky, ktoré bot nevidel."""
        p = self.state["positions"].get(pool)
        if not p or p.get("free") or self.clock() - p["scanned_until"] < 600:
            return
        slip = self.cfg["slippage"]
        peak = p.get("peak", p["entry"])
        for c in self.client.candles(pool, 5, self.clock()):
            if c["time"] < p["scanned_until"]:
                continue
            if c["low"] / p["fx"] <= p["stop"]:
                return self.close_position(pool, min(c["open"] / p["fx"], p["stop"]) * (1 - slip),
                                           "stop-loss (spätne)")
            line, why = sell_line(p, peak, self.cfg)
            if c["low"] / p["fx"] <= line:
                return self.close_position(pool, min(c["open"] / p["fx"], line) * (1 - slip),
                                           why + " (spätne)")
            peak = max(peak, c["high"] / p["fx"])
        with self.lock:
            if pool in self.state["positions"]:
                self.commit(lambda: self.state["positions"][pool].update(peak=peak))

    def check_exits(self):
        cfg, held = self.cfg, list(self.state["positions"])
        self.last_check = self.clock()
        if not held:
            self.commit(self.update_day)
            return
        self.commit(self.update_day)
        for pool in held:
            try:
                self.replay(pool)
            except NetworkError:
                raise
            except ApiError as e:
                log.warning("História: %s", e)
        held = list(self.state["positions"])
        if not held:
            return
        live = self.client.pools(held)
        self.tickers = live
        self.connection = "OK (online)"
        now, slip = self.clock(), cfg["slippage"]
        for pool in held:
            with self.lock:
                p, d = self.state["positions"].get(pool), live.get(pool)
                if not p:
                    continue      # medzitým predané z panela
                if not d:
                    if not p["missing_since"]:
                        self.commit(lambda: self.state["positions"][pool].update(missing_since=now))
                    elif now - p["missing_since"] >= 3600 and not p.get("free"):
                        self.close_position(pool, 0.0, "token zmizol, strata 100 %")
                    continue
                price = d["price"] / p["fx"]

                peak = max(p.get("peak", price), price)

                def mutate():
                    self.state["prices"][pool] = price
                    self.state["positions"][pool].update(missing_since=0, scanned_until=now, peak=peak)
                self.commit(mutate)
                if p.get("free"):          # žiadny automatický predaj, ani stop
                    continue
                if d["liquidity"] < p["liquidity"] * 0.5:
                    # likvidita sa vyparila: predaj s oveľa väčším sklzom
                    self.close_position(pool, price * 0.8, "pokles likvidity")
                elif price <= p["stop"]:
                    self.close_position(pool, price * (1 - slip), "stop-loss")
                elif price <= sell_line(p, peak, cfg)[0]:
                    self.close_position(pool, price * (1 - slip), sell_line(p, peak, cfg)[1])
                elif (not p.get("free") and peak < p["take"]
                      and now - p["opened_ts"] >= p.get("hold", cfg["max_hold_hours"]) * 3600):
                    self.close_position(pool, price * (1 - slip), "časový limit")
        self.commit(self.update_day)

    @staticmethod
    def chart(candles, fx):
        return [{"time": c["time"], "close": c["close"] / fx} for c in candles[-90:]]

    def load_chart(self, pool):
        """Doplní históriu pre kúpenú mincu; chyba nesmie zastaviť obchodovanie."""
        p = self.state["positions"].get(pool)
        if not p or self.charts.get(pool):
            return
        try:
            candles = self.client.candles(pool, self.cfg["candle_minutes"], self.clock())
        except ApiError as e:
            log.warning("Graf %s: %s", p["name"], e)
            return
        if candles:
            self.charts[pool] = self.chart(candles, p["fx"])
            self.on_update()

    def buy_groups(self, pools, fx):
        """Kúpi všetky nové a prudko rastúce mince, ktoré prejdú kontrolou. Vráti {pool: stav}."""
        result, checked = {}, 0
        for p in pools:
            kind = group_of(p, self.cfg, self.clock())
            held = self.state["positions"]
            if not kind or p["pool"] in held:
                continue
            if kind not in self.cfg["auto_kinds"]:       # strácali, preto sú predvolene vypnuté
                result[p["pool"]] = "%s: automatický nákup je vypnutý" % kind
                continue
            if self.auto_count() >= self.cfg["max_positions"] or self.state["day"]["halted"]:
                break
            if checked >= 10:        # limit zdroja dát
                break
            checked += 1
            try:
                try:
                    info = self.client.token_info(p["mint"])
                except NetworkError:
                    raise
                except ApiError:
                    info = {}        # úplne nový token: rozhodne RugCheck
                if not info:
                    info = {"mint_authority": "no", "freeze_authority": "no"}
                problem = quick_safety(info, self.client.rugcheck(p["mint"]), self.cfg)
                if problem:
                    result[p["pool"]] = "%s: %s" % (kind, problem)
                    continue
                fresh = self.client.pools([p["pool"]]).get(p["pool"])
                if fresh and self.open_position(fresh, {"close": fresh["price"], "atr": 0},
                                                fx, kind):
                    result[p["pool"]] = "KÚPENÉ (%s)" % kind
                    self.on_update()
                    self.load_chart(p["pool"])
            except NetworkError:
                raise
            except ApiError as e:
                log.warning("%s: %s", p["name"], e)
        return result

    def check_new(self):
        """Každú minútu pozrie práve vytvorené pooly."""
        if "nová" not in self.cfg["auto_kinds"] or self.clock() - self.last_new < self.cfg["new_scan_seconds"]:
            return
        self.last_new = self.clock()
        now = self.clock()
        fresh = [p for p in self.client.new_pools() if group_of(p, self.cfg, now) == "nová"]
        if fresh:
            self.buy_groups(fresh, self.client.eurusd())

    def buy_best(self, candidates, fx):
        """Keď nič nemá signál: najsilnejšia rastúca minca, ktorá prejde kontrolami."""
        rising = sorted((p for p in candidates if p["change_h1"] > 0), key=lambda p: -p["change_h1"])
        for p in rising[:5]:
            try:
                if safety_problem(self.client.token_info(p["mint"]),
                                  self.client.rugcheck(p["mint"]), self.cfg):
                    continue
                fresh = self.client.pools([p["pool"]]).get(p["pool"])
                if not fresh or pool_filter(fresh, self.cfg, self.clock()):
                    continue
                candles = self.client.candles(p["pool"], self.cfg["candle_minutes"], self.clock())
                if late_problem(candles, fresh["price"], self.cfg, self.clock()):
                    continue
                if self.open_position(fresh, {"close": fresh["price"], "atr": 0}, fx):
                    self.charts[p["pool"]] = self.chart(candles, fx)
                    return p["pool"]
            except NetworkError:
                raise
            except ApiError as e:
                log.warning("%s: %s", p["name"], e)
        return None

    def preview(self, pools, now):
        rows = []
        for p in pools:
            reason = pool_filter(p, self.cfg, now)
            rows.append({"pool": p["pool"], "name": p["name"], "mint": p["mint"], "usd": p["price"],
                         "change": p["change_h24"], "status": reason or "kontroluje sa…",
                         "passed": not reason})
        self.watch = sorted(rows, key=lambda r: -r["change"])
        self.on_update()

    def scan(self):
        cfg, now = self.cfg, self.clock()
        fx = self.client.eurusd()      # rýchla odpoveď: spojenie funguje
        self.connection = "OK (online)"
        self.on_update()
        found = {}
        early = not self.watch         # prvý sken: zoznam ukazovať priebežne
        loaded, failed = False, None
        for load in (lambda: self.client.trending(1), lambda: self.client.trending(2),
                     self.client.new_pools):
            try:
                for p in load():
                    found.setdefault(p["mint"], p)
                loaded = True
            except ApiError as e:           # výpadok jedného zoznamu nezastaví sken
                failed = e
                log.warning("Zoznam mincí: %s", e)
                continue
            if early:
                self.preview(found.values(), now)
        if not loaded:
            raise failed
        self.connection = "OK (online)"
        good = sorted((p for p in found.values() if not pool_filter(p, cfg, now)),
                      key=lambda p: -p["volume"])[:cfg["max_candidates"]]
        signals, names, charts = {}, {}, {}
        rows = {}
        chosen = {p["pool"] for p in good}
        for p in found.values():
            status = pool_filter(p, cfg, now) or (
                "málo údajov o sviečkach" if p["pool"] in chosen else "nízke poradie podľa objemu")
            rows[p["pool"]] = {"pool": p["pool"], "name": p["name"], "mint": p["mint"], "usd": p["price"],
                               "change": p["change_h24"], "status": status,
                               "passed": not pool_filter(p, cfg, now)}

        def mark(pool, text):
            if pool in rows:
                rows[pool]["status"] = text
        for pool, text in self.buy_groups(sorted(found.values(), key=lambda p: -p["change_h24"]),
                                          fx).items():
            mark(pool, text)
        for pool, text in self.buy_like_you(list(found.values()), fx).items():
            mark(pool, text)
        held = self.state["positions"]
        wanted = [(p["pool"], p) for p in good if p["pool"] not in held] + [(k, None) for k in list(held)]
        for pool, p in wanted:
            try:
                if self.clock() - self.last_check >= cfg["exit_check_seconds"]:
                    self.check_exits()
                self.check_new()
                candles = self.client.candles(pool, cfg["candle_minutes"], self.clock())
                if not candles:
                    continue
                mine = self.state["positions"].get(pool)
                if mine:
                    fxp = mine["fx"]
                    charts[pool] = self.chart(candles, fxp)
                if p is None:
                    continue
                sig = signal_from(candles, cfg, self.clock())
                if not sig:
                    continue
                signals[pool], names[pool] = sig, {"name": p["name"]}
                mark(pool, "čaká na signál" if sig["action"] != "BUY" else "signál, nekúpené (limity)")
                if sig["action"] != "BUY" or self.auto_count() >= cfg["max_positions"]:
                    continue
                late = late_problem(candles, sig["close"], cfg, self.clock())
                problem = late or safety_problem(self.client.token_info(p["mint"]),
                                                 self.client.rugcheck(p["mint"]), cfg)
                if problem:
                    sig.update(action="SELL", why=problem)     # SELL = na paneli odmietnutý
                    log.info("Odmietnutý %s: %s", p["name"], problem)
                    mark(pool, problem)
                    continue
                fresh = self.client.pools([pool]).get(pool)
                if (fresh and not pool_filter(fresh, cfg, self.clock())
                        and not late_problem(candles, fresh["price"], cfg, self.clock())
                        and self.open_position(fresh, sig, fx)):
                    charts[pool] = self.charts[pool] = self.chart(candles, fx)
                    self.on_update()
            except NetworkError:
                raise
            except ApiError as e:
                log.warning("%s: %s", p["name"] if p else pool, e)
        for pool in list(self.state["positions"]):
            if pool not in charts and pool in self.charts:
                charts[pool] = self.charts[pool]
        self.signals, self.pairs, self.charts = signals, names, charts
        if cfg["always_one"] and not self.auto_count():
            bought = self.buy_best(good, fx)
            if bought:
                charts[bought] = self.charts[bought]
                mark(bought, "KÚPENÉ bez signálu")
        for pool, row in rows.items():
            if pool in self.state["positions"] and not row["status"].startswith("KÚPENÉ"):
                row["status"] = "KÚPENÉ"
        for row in rows.values():
            if row["status"].startswith("KÚPENÉ"):
                row["passed"] = True
        self.watch = sorted(rows.values(), key=lambda r: (not r["status"].startswith("KÚPENÉ"), -r["change"]))
        self.scan_info = "%s, %d trendov, %d prešlo filtrom" % (
            time.strftime("%H:%M", time.localtime(now)), len(found), len(good))
