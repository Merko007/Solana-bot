"""Iba čítanie verejných dát. Žiadna peňaženka, kľúče, podpisy ani posielanie transakcií."""
import http.client
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

GECKO = "https://api.geckoterminal.com/api/v2/networks/solana/"
RUG = "https://api.rugcheck.xyz/v1/tokens/"
DEX = "https://api.dexscreener.com/latest/dex/"
FX = "https://api.kraken.com/0/public/Ticker?pair=EURUSD"
ADDRESS = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


class ApiError(Exception):
    pass


class NetworkError(ApiError):
    pass


def _http_get(url, timeout):
    req = urllib.request.Request(url, method="GET", headers={
        "User-Agent": "paper-bot/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def check(address):
    if not isinstance(address, str) or not ADDRESS.match(address):
        raise ApiError("neplatná adresa")
    return address


class Client:
    def __init__(self, transport=_http_get, sleep=time.sleep, clock=time.monotonic):
        self.transport, self.sleep, self.clock = transport, sleep, clock
        self._times = {}
        self._lock = threading.Lock()
        self._local = threading.local()
        self._cache = {}

    def _cached(self, key, seconds, load):
        hit = self._cache.get(key)
        if hit and self.clock() - hit[0] < seconds:
            return hit[1]
        value = load()
        self._cache[key] = (self.clock(), value)
        return value

    def urgent(self):
        """Požiadavky z tohto vlákna majú prednosť pred skenom na pozadí."""
        self._local.urgent = True

    def _wait(self, host, gap):
        urgent = getattr(self._local, "urgent", False)
        with self._lock:
            now = self.clock()
            times = sorted(t for t in self._times.get(host, []) if t > now - 60)
            if host == "api.geckoterminal.com":
                # asi 10 za minútu; pozadie smie 6, zvyšok je rezerva pre teba
                cap = 10 if urgent else 6
                at = now if len(times) < cap else times[-cap] + 60
                done = [t for t in times if t <= now]
                if done:
                    at = max(at, done[-1] + 0.5)
            else:
                at = now if not times else max(now, times[-1] + gap)
            self._times[host] = times + [at]
        if at > now:
            self.sleep(at - now)

    def _get(self, url, gap):
        host = url.split("/")[2]
        error = "?"
        tries = 1 if getattr(self._local, "urgent", False) else 3
        for attempt in range(tries):
            self._wait(host, gap)
            try:
                return json.loads(self.transport(url, 20 if tries > 1 else 8).decode("utf-8"))
            except urllib.error.HTTPError as e:
                error = "HTTP %s" % e.code
                if e.code not in (429, 500, 502, 503, 504):
                    raise ApiError("%s: %s" % (host, error))
            except (OSError, http.client.HTTPException, ValueError) as e:
                error = str(e)
            if attempt < tries - 1:
                self.sleep(15 * (attempt + 1))
        raise NetworkError("%s: %s" % (host, error))

    def _gecko(self, path):
        return self._get(GECKO + path, 6.5)

    @staticmethod
    def _pool(item):
        try:
            a, rel = item["attributes"], item["relationships"]
            tx = a.get("transactions", {}).get("h1", {})
            base, _, quote = a["name"].partition(" / ")
            return {"pool": check(a["address"]), "name": base.strip()[:14],
                    "quote": quote.split()[0] if quote else "",
                    "mint": check(rel["base_token"]["data"]["id"].split("_", 1)[1]),
                    "price": float(a["base_token_price_usd"]),
                    "liquidity": float(a["reserve_in_usd"]),
                    "volume": float(a["volume_usd"]["h24"]),
                    "change_h1": float(a["price_change_percentage"]["h1"]),
                    "change_h24": float(a["price_change_percentage"]["h24"]),
                    "buys": int(tx.get("buys", 0)), "sells": int(tx.get("sells", 0)),
                    "created": a["pool_created_at"]}
        except (KeyError, TypeError, ValueError, AttributeError, IndexError, ApiError):
            return None

    def trending(self, page):
        data = self._gecko("trending_pools?page=%d" % page).get("data", [])
        return [p for p in map(self._pool, data) if p]

    @staticmethod
    def _dex(pair):
        try:
            if pair.get("chainId") != "solana":
                return None
            tx = (pair.get("txns") or {}).get("h1") or {}
            change = pair.get("priceChange") or {}
            return {"pool": check(pair["pairAddress"]),
                    "name": str(pair["baseToken"]["symbol"])[:14],
                    "quote": str(pair["quoteToken"]["symbol"]),
                    "mint": check(pair["baseToken"]["address"]),
                    "price": float(pair["priceUsd"]),
                    "liquidity": float(pair["liquidity"]["usd"]),
                    "volume": float((pair.get("volume") or {}).get("h24") or 0),
                    "change_h1": float(change.get("h1") or 0),
                    "change_h24": float(change.get("h24") or 0),
                    "buys": int(tx.get("buys", 0)), "sells": int(tx.get("sells", 0)),
                    "created": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                             time.gmtime(pair["pairCreatedAt"] / 1000))}
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError, ApiError):
            return None

    def _dex_list(self, path):
        data = self._get(DEX + path, 0.3)
        if not isinstance(data, dict) or not isinstance(data.get("pairs"), list):
            raise ApiError("DexScreener: zlá odpoveď")
        return [p for p in map(self._dex, data["pairs"]) if p]

    def search(self, text):
        try:
            found = self._dex_list("search?" + urllib.parse.urlencode({"q": text}))
            if found:
                return found
        except ApiError:
            pass
        url = GECKO.replace("networks/solana/", "search/pools?")
        data = self._get(url + urllib.parse.urlencode({"query": text, "network": "solana"}), 0.5)
        return [p for p in map(self._pool, data.get("data", [])) if p]

    def new_pools(self):
        data = self._gecko("new_pools?page=1").get("data", [])
        return [p for p in map(self._pool, data) if p]

    def pools(self, addresses):
        """Aktuálne ceny: rýchly DexScreener, pri chybe GeckoTerminal."""
        wanted = [check(a) for a in addresses]
        try:
            found = {p["pool"]: p for p in self._dex_list("pairs/solana/" + ",".join(wanted))}
            if all(a in found for a in wanted):
                return found
        except ApiError:
            pass
        data = self._gecko("pools/multi/" + ",".join(check(a) for a in addresses)).get("data")
        if not isinstance(data, list):
            raise ApiError("zlá odpoveď pools/multi")
        return {p["pool"]: p for p in map(self._pool, data) if p}

    def hourly(self, pool):
        return self._cached(("hour", pool), 300, lambda: self._hourly(pool))

    def _hourly(self, pool):
        """Hodinové zatváracie ceny, asi mesiac dozadu."""
        data = self._gecko("pools/%s/ohlcv/hour?aggregate=1&limit=720&currency=usd" % check(pool))
        try:
            return sorted([int(r[0]), float(r[4])] for r in data["data"]["attributes"]["ohlcv_list"])
        except (KeyError, TypeError, ValueError, IndexError) as e:
            raise ApiError("zlá história: %s" % e)

    TIMEFRAMES = {"1m": ("minute", 1), "5m": ("minute", 5), "15m": ("minute", 15),
                  "1h": ("hour", 1), "4h": ("hour", 4), "1D": ("day", 1)}

    def ohlcv(self, pool, timeframe, before=None):
        """Sviečky pre graf v aplikácii [čas, otvorenie, max, min, zatvorenie, objem], od najstaršej."""
        if timeframe not in self.TIMEFRAMES:
            raise ApiError("neznámy interval")
        unit, step = self.TIMEFRAMES[timeframe]
        path = "pools/%s/ohlcv/%s?aggregate=%d&limit=1000&currency=usd" % (check(pool), unit, step)
        if before:
            path += "&before_timestamp=%d" % int(before)

        def load():
            reply = self._gecko(path)
            try:
                return sorted([int(r[0])] + [float(x) for x in r[1:6]]
                              for r in reply["data"]["attributes"]["ohlcv_list"])
            except (KeyError, TypeError, ValueError, IndexError) as e:
                raise ApiError("zlé sviečky: %s" % e)
        return self._cached(("ohlcv", path), 20, load)

    def candles(self, pool, minutes, now):
        """Iba uzavreté sviečky, od najstaršej."""
        data = self._gecko("pools/%s/ohlcv/minute?aggregate=%d&limit=1000&currency=usd"
                           % (check(pool), minutes))
        try:
            rows = data["data"]["attributes"]["ohlcv_list"]
            out = [{"time": int(r[0]), "open": float(r[1]), "high": float(r[2]),
                    "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])} for r in rows]
        except (KeyError, TypeError, ValueError, IndexError) as e:
            raise ApiError("zlé sviečky: %s" % e)
        return sorted((c for c in out if c["time"] + minutes * 60 <= now), key=lambda c: c["time"])

    def token_info(self, mint):
        return self._cached(("info", mint), 600, lambda: self._token_info(mint))

    def _token_info(self, mint):
        try:
            return dict(self._gecko("tokens/%s/info" % check(mint))["data"]["attributes"])
        except (KeyError, TypeError, ValueError) as e:
            raise ApiError("zlé info o tokene: %s" % e)

    def rugcheck(self, mint):
        return self._cached(("rug", mint), 600, lambda: self._rugcheck(mint))

    def _rugcheck(self, mint):
        data = self._get(RUG + check(mint) + "/report/summary", 3)
        if not isinstance(data, dict):
            raise ApiError("zlá odpoveď RugCheck")
        return data

    def eurusd(self):
        try:
            result = self._get(FX, 1.1)["result"]
            rate = float(next(iter(result.values()))["c"][0])
        except (KeyError, TypeError, ValueError, StopIteration, IndexError) as e:
            raise ApiError("kurz EUR/USD: %s" % e)
        if not 0.5 < rate < 2:
            raise ApiError("nezmyselný kurz EUR/USD")
        return rate
