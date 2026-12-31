"""Grafický panel v telefóne, s PIN-om aj pre počítač v domácej sieti. Požiadavky menia iba simulovaný účet."""
import base64
import csv
import ipaddress
import json
import learn
import logging
import os
import pro
import secrets
import settings
import threading
import time
import urllib.parse
from engine import levels, sell_line
from store import _write_atomic
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socketserver import TCPServer

PORT = 8766
APP_FILES = {"/manifest.json": "application/manifest+json", "/sw.js": "text/javascript",
             "/icon-192.png": "image/png", "/icon-512.png": "image/png"}


class Server(ThreadingHTTPServer):
    def server_bind(self):
        # bez hľadania sieťového mena telefónu, ktoré vie zdržať štart o niekoľko sekúnd
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def stats(trades):
    out = {}
    for t in trades:
        s = out.setdefault(t.get("kind", "staršie"), {"n": 0, "wins": 0, "pnl": 0.0})
        s["n"] += 1
        s["wins"] += t["pnl"] > 0
        s["pnl"] += t["pnl"]
    return out


class Web:
    def __init__(self, page_path, data_dir, port=PORT):
        with open(page_path, "rb") as f:
            page = f.read().decode("utf-8")
        with open(os.path.join(os.path.dirname(page_path), "intro.js"), encoding="utf-8") as f:
            intro = f.read()
        page = page.replace("/*UVOD*/", intro)
        with open(os.path.join(os.path.dirname(page_path), "ui.js"), encoding="utf-8") as f:
            script = f.read()
        self.token = secrets.token_hex(16)
        with open(os.path.join(os.path.dirname(page_path), "lessons.js"), encoding="utf-8") as f:
            lessons = f.read()
        with open(os.path.join(os.path.dirname(page_path), "coach.js"), encoding="utf-8") as f:
            page = page.replace("/*LEKCIE*/", lessons + f.read())
        with open(os.path.join(os.path.dirname(page_path), "quiz.js"), encoding="utf-8") as f:
            page = page.replace("/*TESTY*/", f.read())
        self.page = page.replace("/*UI*/", script.replace("__TOKEN__", self.token)).encode("utf-8")
        self.wifi = None
        self.handler = lambda job: {"type": "error", "message": "Bot sa ešte spúšťa."}
        self.port = port
        self.files = {}                    # iba tieto štyri súbory, nič iné z disku
        for path in APP_FILES:
            with open(os.path.join(os.path.dirname(page_path), "app", path[1:]), "rb") as f:
                self.files[path] = f.read()
        self.pages = {}                    # graf a právne informácie sú dostupné aj bez prihlásenia
        for path, name in (("/graf", "chart.html"), ("/pravne", "legal.html")):
            with open(os.path.join(os.path.dirname(page_path), name), encoding="utf-8") as f:
                self.pages[path] = f.read().replace("__TOKEN__", self.token).encode("utf-8")
        library = os.path.join(os.path.dirname(page_path), "app", "lc.js")    # sťahuje sa pri zostavení
        try:
            with open(library, "rb") as f:
                self.library = f.read()
        except OSError:
            self.library = b""
        self.market = None
        self.accounts = None               # bez kont (testy) sa panel otvorí priamo
        self.view = False
        self.changed = lambda: None        # volá sa po prihlásení a odhlásení
        with open(os.path.join(os.path.dirname(page_path), "login.html"), encoding="utf-8") as f:
            self.login_page = f.read().replace("/*UVOD*/", intro).replace("__TOKEN__", self.token).encode("utf-8")
        self.use(data_dir)

    def use(self, data_dir, owner=None):
        """Prepne na údaje konkrétneho konta."""
        self.owner = owner
        self.history_path = os.path.join(data_dir, "history.csv")
        self.history = []
        try:
            with open(self.history_path, encoding="utf-8") as f:
                for row in csv.reader(f):
                    try:
                        self.history.append([float(row[0]), float(row[1])])
                    except (ValueError, IndexError):
                        continue
        except OSError:
            pass
        # posledný známy stav sa ukáže hneď po otvorení, kým bot nenadviaže spojenie
        self.saved = os.path.join(data_dir, "panel.json")
        try:
            with open(self.saved, "rb") as f:
                self.payload = f.read()
            cached = json.loads(self.payload)
            self.cached_view = cached.get("view")
            self.last_scan = (cached.get("watch", []), cached.get("scan", ""))
        except (OSError, ValueError, AttributeError):
            self.payload, self.cached_view, self.last_scan = b"{}", None, ([], "")

    def record(self, ts, equity):
        if self.history and ts - self.history[-1][0] < 900:
            return
        self.history.append([round(ts), round(equity, 2)])
        self.history = self.history[-3000:]        # asi mesiac po 15 minútach
        try:
            with open(self.history_path, "a", encoding="utf-8") as f:
                f.write("%d,%.2f\n" % (ts, equity))
        except OSError as e:
            logging.getLogger("bot").warning("História grafu: %s", e)

    def update(self, bot, note=""):
        with bot.lock:
            self._update(bot, note)

    def _update(self, bot, note):
        st, cfg, now = bot.state, bot.cfg, bot.clock()
        # pri štarte neprepísať uložený stav cenami, ktoré ešte nie sú načítané
        if note and bot.connection == "ešte nepripojené" and self.cached_view == self.view:
            return
        equity, fee = bot.equity(), cfg["fee_rate"]
        if bot.connection.startswith("OK") and (not st["positions"] or bot.tickers):
            self.record(now, equity)
        positions = []
        for key, p in st["positions"].items():
            price = bot.price(key)
            value = p["qty"] * price * (1 - fee)
            positions.append({
                "pool": key, "fx": p["fx"], "name": p["name"], "kind": p.get("kind", ""), "qty": p["qty"], "entry": p["entry"],
                "free": bool(p.get("free")),
                "stop": 0 if p.get("free") else max(p["stop"], sell_line(p, p.get("peak", p["entry"]), cfg)[0]),
                "level1": levels(p)[0], "level2": levels(p)[1],
                "take": p["take"], "price": price, "value": value,
                "pnl": value - p["qty"] * p["entry"] - p["entry_fee"],
                "opened": p["opened_ts"],
                "candles": [[c["time"], c["close"]] for c in bot.charts.get(key, [])]})
        signals = sorted(({"name": bot.pairs.get(k, {}).get("name", k), "action": s["action"],
                           "rsi": s["rsi"], "score": s["score"],
                           "past": s.get("past"), "why": s.get("why")} for k, s in bot.signals.items()),
                         key=lambda s: -s["score"])
        self.payload = json.dumps({
            "user": self.accounts.name(self.owner) if self.accounts else "",
            "view": self.view, "updated": now, "connection": bot.connection, "note": note,
            "cash": st["cash"], "equity": equity, "initial": st["initial_capital"],
            "withdrawn": st.get("withdrawn", 0),
            "profit": equity + st.get("withdrawn", 0) - st["initial_capital"],
            "dayLoss": bot.daily_loss(), "dayLeft": bot.daily_remaining(),
            "halted": st["day"]["halted"], "maxPositions": cfg["max_positions"],
            "wifi": self.wifi() if callable(self.wifi) else self.wifi, "watched": len(bot.pairs), "watch": bot.watch or self.last_scan[0],
            "scan": bot.scan_info or self.last_scan[1],
            "positions": positions, "signals": signals, "learning": learn.status(st), "pro": pro.status(bot),
            "settings": settings.current(cfg),
            "progress": st.get("progress"),
            "costs": {"fee": cfg["fee_rate"], "slip": cfg["slippage"], "net": cfg["network_fee_eur"],
                      "stop": cfg["stop_min"], "reward": cfg["reward_risk"]},
            "stats": stats(st["trades"]), "trades": st["trades"][-20:][::-1], "tradeCount": len(st["trades"]),
            "history": self.history + [[now, equity]]}).encode("utf-8")
        if bot.connection.startswith("OK"):
            try:
                _write_atomic(self.saved, self.payload.decode("utf-8"))
            except OSError as e:
                logging.getLogger("bot").warning("Uloženie panela: %s", e)

    def authorized(self, address, header):
        """Počítač v tej istej Wi-Fi musí poznať PIN; po 10 omyloch 10 minút pauza."""
        count, until = self.failures.get(address, (0, 0))
        if time.time() < until:
            return False
        try:
            kind, value = header.split(" ", 1)
            given = base64.b64decode(value).decode("utf-8").split(":", 1)[1]
            ok = kind == "Basic" and secrets.compare_digest(given.encode(), self.pin.encode())
        except (ValueError, IndexError):
            ok = False
        if ok:
            self.failures.pop(address, None)
        elif header:
            count += 1
            self.failures[address] = (0, time.time() + 600) if count >= 10 else (count, 0)
        return ok

    def start(self, pin=None):
        """Bez PIN-u počúva iba v telefóne, s PIN-om aj v domácej sieti."""
        web = self
        self.pin, self.failures = pin, {}

        class Handler(BaseHTTPRequestHandler):
            def guard(self):
                host = (self.headers.get("Host") or "").split(":")[0]
                if host not in ("127.0.0.1", "localhost"):
                    try:
                        if not web.pin:
                            raise ValueError
                        ipaddress.IPv4Address(host)      # cudzie doménové mená odmietnuť
                    except ValueError:
                        self.send_error(403)
                        return False
                if self.client_address[0] == "127.0.0.1" or web.authorized(
                        self.client_address[0], self.headers.get("Authorization") or ""):
                    return True
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="bot PIN", charset="UTF-8"')
                self.send_header("Content-Length", "0")
                self.end_headers()
                return False

            def do_GET(self):
                if not self.guard():
                    return
                logged = not web.accounts or web.accounts.current()
                path = urllib.parse.urlsplit(self.path).path
                if path in web.pages:
                    body, kind = web.pages[path], "text/html; charset=utf-8"
                elif path == "/lc.js":
                    body, kind = web.library, "text/javascript"
                elif self.path == "/":
                    body, kind = web.page if logged else web.login_page, "text/html; charset=utf-8"
                elif self.path in APP_FILES:
                    body, kind = web.files[self.path], APP_FILES[self.path]
                elif self.path == "/stav":
                    ready = not web.accounts or (logged and web.owner == logged)
                    body, kind = web.payload if ready else b"{}", "application/json"
                else:
                    return self.send_error(404)
                self.send_response(200)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                if not self.guard():
                    return
                if (self.path != "/akcia"
                        or not secrets.compare_digest(self.headers.get("X-Token") or "", web.token)):
                    return self.send_error(403)
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                    if not 0 < length <= 1000:
                        raise ValueError
                    job = json.loads(self.rfile.read(length))
                    if not isinstance(job, dict):
                        raise ValueError
                except ValueError:
                    return self.send_error(400)
                if web.market and job.get("type") in ("candles", "price"):
                    out = web.market.job(job)
                elif web.accounts and job.get("type") == "logout":
                    out = web.accounts.job(job)
                    if out["type"] == "ok":
                        web.changed()
                elif web.accounts and (not web.accounts.current() or web.owner != web.accounts.current()):
                    out = {"type": "error", "message": "Bot sa ešte spúšťa."}
                else:
                    out = web.handler(job)
                body = json.dumps(out).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.server = Server(("0.0.0.0" if pin else "127.0.0.1", self.port), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return "http://127.0.0.1:%d" % self.server.server_address[1]
