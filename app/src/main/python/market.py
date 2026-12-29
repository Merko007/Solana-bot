"""Údaje pre vlastný graf. Nezávisia od konta ani od bota a nič neobchodujú."""
import threading
import time

from api import GECKO, ApiError, Client, check

FRAMES = {"1m": ("minute", 1), "5m": ("minute", 5), "15m": ("minute", 15),
          "1h": ("hour", 1), "4h": ("hour", 4), "1d": ("day", 1)}


class Market:
    def __init__(self, client=None):
        self.client = client or Client()
        self.cache = {}
        self.lock = threading.Lock()

    def busy(self):
        """Či je limit zdroja skoro minutý: vtedy sa vopred nič nesťahuje."""
        now = self.client.clock()
        return sum(t > now - 60 for t in self.client._times.get("api.geckoterminal.com", [])) >= 5

    def candles(self, pool, frame, before=0):
        kind, step = FRAMES[frame]
        key = (check(pool), frame, before)
        with self.lock:
            hit = self.cache.get(key)
        if hit and time.time() - hit[0] < 30:
            return hit[1]
        url = GECKO + "pools/%s/ohlcv/%s?aggregate=%d&limit=%d&currency=usd" % (pool, kind, step, 1000 if before else 500)
        if before:
            url += "&before_timestamp=%d" % before
        data = self.client._get(url, 0.5)
        try:
            rows = {int(r[0]): [int(r[0])] + [float(x) for x in r[1:6]]
                    for r in data["data"]["attributes"]["ohlcv_list"]}
        except (KeyError, TypeError, ValueError, IndexError):
            raise ApiError("zlé sviečky")
        out = [rows[t] for t in sorted(rows)]
        with self.lock:
            if len(self.cache) > 60:
                self.cache.clear()
            self.cache[key] = (time.time(), out)
        return out

    def job(self, job):
        try:
            self.client.urgent()
            pool = check(job.get("pool"))
            if job.get("type") == "price":
                found = self.client.pools([pool]).get(pool)
                if not found:
                    raise ApiError("cena nie je dostupná")
                return {"type": "price", "price": found["price"], "time": int(time.time())}
            if job.get("frame") not in FRAMES:
                raise ApiError("neznámy interval")
            if job.get("prefetch") and self.busy():
                return {"type": "error", "message": "neskôr"}
            return {"type": "candles", "rows": self.candles(pool, job["frame"], int(job.get("before") or 0))}
        except (ApiError, OSError, ValueError, TypeError) as e:
            return {"type": "error", "message": str(e)[:150]}
