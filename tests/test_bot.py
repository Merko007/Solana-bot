import base64
import glob
import http.client
import json
import os
import pathlib
import re
import sys
import tempfile
import time
import unittest
import urllib.error

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "src", "main", "python")
sys.path.insert(0, ROOT)

import manual                                             # noqa: E402
import settings                                           # noqa: E402
from api import ApiError, Client, NetworkError           # noqa: E402
from engine import Bot, pool_filter, safety_problem      # noqa: E402
from main import load_config, render                     # noqa: E402
from store import Store                                  # noqa: E402
from web import Web                                      # noqa: E402

T0 = 1_800_000_000 // 900 * 900 + 30
POOL, MINT = "P" * 44, "M" * 44


class Fake:
    def __init__(self):
        self.now, self.price, self.liq, self.down, self.gone = T0, None, 400000, False, False
        self.age, self.h24 = 4 * 86400, 40
        self.info = {"mint_authority": "no", "freeze_authority": "no", "is_honeypot": "unknown",
                     "holders": {"distribution_percentage": {"top_10": "22.5"}}}
        self.rug = {"risks": [], "score_normalised": 5}
        price, rows = 1.0, []
        for i in range(60):
            o, price = price, price * (1.012 if i % 3 else 0.985)
            rows.append([T0 - 30 - (60 - i) * 300, o, max(o, price) * 1.01,
                         min(o, price) * 0.99, price, 9000 if i == 59 else 1000])
        self.rows, self.price, self.five = rows, price, []

    def pool(self):
        return {"attributes": {
            "address": POOL, "name": "DOGGO / SOL", "base_token_price_usd": str(self.price),
            "reserve_in_usd": str(self.liq), "volume_usd": {"h24": "900000"},
            "price_change_percentage": {"h1": "4", "h24": str(self.h24)},
            "transactions": {"h1": {"buys": 200, "sells": 100}},
            "pool_created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(T0 - self.age))},
            "relationships": {"base_token": {"data": {"id": "solana_" + MINT}}}}

    def transport(self, url, timeout):
        if self.down:
            raise urllib.error.URLError("sieť nedostupná")
        if "dexscreener" in url:
            p = self.pool()["attributes"]
            out = {"pairs": [] if self.gone else [{
                "chainId": "solana", "pairAddress": POOL, "priceUsd": p["base_token_price_usd"],
                "baseToken": {"symbol": "DOGGO", "address": MINT}, "quoteToken": {"symbol": "SOL"},
                "liquidity": {"usd": self.liq}, "volume": {"h24": 900000},
                "priceChange": {"h1": 4, "h24": self.h24}, "txns": {"h1": {"buys": 200, "sells": 100}},
                "pairCreatedAt": (T0 - self.age) * 1000}]}
        elif "kraken" in url:
            out = {"result": {"ZEURZUSD": {"c": ["1.10"]}}}
        elif "rugcheck" in url:
            out = self.rug
        elif "trending" in url or "pools/multi" in url or "new_pools" in url or "search/pools" in url:
            out = {"data": [] if self.gone else [self.pool()]}
        elif "ohlcv" in url and not self.five:
            out = {"data": {"attributes": {"ohlcv_list": self.rows[::-1]}}}
        elif "ohlcv" in url:
            out = {"data": {"attributes": {"ohlcv_list": self.five}}}
        else:
            out = {"data": {"attributes": self.info}}
        return json.dumps(out).encode()

    def bot(self, d):
        client = Client(self.transport, sleep=lambda s: None, clock=lambda: self.now)
        return Bot(load_config(), client, Store(d, 500), clock=lambda: self.now)


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fake = Fake()
        self.bot = self.fake.bot(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def bought(self):
        self.bot.scan()
        self.assertEqual(len(self.bot.state["positions"]), 1, self.bot.signals)
        return self.bot.state["positions"][POOL]

    def move(self, factor):
        self.fake.now += 60
        self.fake.price *= factor
        self.bot.check_exits()

    def test_buy_size_and_risk(self):
        p = self.bought()
        cost = p["qty"] * p["entry"]
        self.assertLessEqual(cost, 50.01)
        self.assertLessEqual(cost * (1.003 - (p["stop"] / p["entry"]) * 0.985 * 0.997) + 0.1, 15.01)
        self.assertAlmostEqual(self.bot.state["cash"], 500 - cost - p["entry_fee"])
        self.bot.scan()
        self.assertEqual(self.bot.state["next_id"], 2)

    def test_target_runs_stop_and_time_limit(self):
        for factor, reason in ((2.0, None), (0.5, "stop-loss"), (1.0, "časový limit")):
            self.tearDown()
            self.setUp()
            self.bought()
            if factor == 1.0:
                self.fake.now += 3700
                self.bot.state["positions"][POOL]["scanned_until"] = self.fake.now
            self.move(factor)
            if reason:
                self.assertEqual(self.bot.state["trades"][-1]["reason"], reason)
                continue
            # nad cieľom drží, kým rastie (aj po hodine), predá až pri poklese
            self.assertEqual(self.bot.state["trades"], [])
            self.fake.now += 3700
            self.bot.state["positions"][POOL]["scanned_until"] = self.fake.now
            self.move(1.2)
            self.assertEqual(self.bot.state["trades"], [])
            self.move(0.9)
            self.assertEqual(self.bot.state["trades"][-1]["reason"], "klesá po cieli")
            self.assertGreater(self.bot.state["trades"][-1]["pnl"], 0)

    def test_manual_evaluate_buy_and_auto_sell(self):
        found = manual.handle(self.bot, {"id": "1", "type": "search", "text": "doggo"})
        self.assertEqual(found["matches"][0]["pool"], POOL)
        verdict = manual.handle(self.bot, {"id": "2", "type": "eval", "pool": POOL})
        self.assertTrue(verdict["yes"], verdict)
        for bad in ("abc", "-5", "nan", "100000", 0):
            out = manual.handle(self.bot, {"type": "buy", "pool": POOL, "amount": bad})
            self.assertEqual(out["type"], "error", bad)
        self.assertEqual(self.bot.state["cash"], 500)
        manual.handle(self.bot, {"type": "buy", "pool": POOL, "amount": "120,5"})
        p = self.bot.state["positions"][POOL]
        self.assertAlmostEqual(p["qty"] * p["entry"], 120.5)
        self.assertEqual(self.bot.auto_count(), 0)
        self.assertEqual(manual.handle(self.bot, {"type": "buy", "pool": POOL, "amount": 5})["type"], "error")
        self.move(1.10)
        self.move(0.90)
        self.assertEqual(self.bot.state["trades"][-1]["reason"], "začal klesať")

    def test_search_shows_percent_and_leaves_reserve_for_user(self):
        m = manual.search(self.bot, "doggo")["matches"][0]
        self.assertEqual((m["change_h24"], m["own"]), (40.0, None))
        self.bought()
        self.move(1.03)
        self.assertGreater(manual.search(self.bot, "doggo")["matches"][0]["own"], 0)
        waits = []
        client = Client(self.fake.transport, sleep=waits.append, clock=lambda: 1000.0)
        for _ in range(6):
            client._wait("api.geckoterminal.com", 0)
        waits.clear()
        client.urgent()
        for _ in range(4):
            client._wait("api.geckoterminal.com", 0)
        self.assertTrue(all(w <= 0.5 for w in waits), waits)

    def test_quick_verdict_avoids_slow_source(self):
        calls = []
        real = self.bot.client.transport
        self.bot.client.transport = lambda u, s: calls.append(u) or real(u, s)
        out = manual.handle(self.bot, {"type": "eval", "pool": POOL, "quick": True})
        self.assertTrue(out["quick"] and out["yes"], out)
        self.assertFalse([u for u in calls if "geckoterminal" in u], calls)

    def test_always_one_without_signal_but_never_unsafe(self):
        for row in self.fake.rows:
            row[5] = 1000
        self.fake.rows[-1][5] = 1          # slabý objem = žiadny signál
        self.bot.cfg["always_one"] = True
        self.bot.scan()
        self.assertEqual(len(self.bot.state["positions"]), 1)
        self.assertEqual(self.bot.watch[0]["status"], "KÚPENÉ bez signálu")
        self.tearDown()
        self.setUp()
        self.bot.cfg["always_one"] = True
        self.fake.info["mint_authority"] = "yes"
        self.bot.scan()
        self.assertEqual(self.bot.state["positions"], {})

    def test_no_buy_after_pump_and_dump(self):
        self.fake.rows[30][2] = self.fake.price * 1.5       # vysoký vrchol pred 2,5 h
        self.bot.scan()
        self.assertEqual(self.bot.state["positions"], {})
        self.assertIn("z vrcholu", self.bot.watch[0]["status"])
        self.assertFalse(manual.evaluate(self.bot, POOL)["yes"])
        self.tearDown()
        self.setUp()
        self.fake.rows[30][3] = self.fake.price * 0.3       # predtým 3x nižšie
        self.bot.scan()
        self.assertEqual(self.bot.state["positions"], {})

    def test_chart_available_right_after_buy(self):
        self.bought()
        self.assertTrue(self.bot.charts[POOL])

    def test_chart_loaded_for_manual_buy_and_after_restart(self):
        manual.buy(self.bot, POOL, 10)
        self.assertTrue(self.bot.charts[POOL])
        again = self.fake.bot(self.tmp.name)
        seen = []
        again.on_update = lambda: seen.append(bool(again.charts.get(POOL)))
        again.load_chart(POOL)
        self.assertEqual(seen, [True])

    def test_buys_new_and_rockets_but_never_dangerous(self):
        self.bot.check_new()                          # predvolene sa nové ani rakety nekupujú
        self.assertEqual(self.bot.state["positions"], {})
        self.bot.cfg["auto_kinds"] = ["nová", "raketa"]
        self.bot.last_new = 0
        for age, h24, kind in ((600, 40, "nová"), (4 * 86400, 350, "raketa")):
            self.tearDown()
            self.setUp()
            self.bot.cfg["auto_kinds"] = ["nová", "raketa"]
            self.fake.age, self.fake.h24 = age, h24
            self.fake.info = {"mint_authority": None, "freeze_authority": None} if 0 else self.fake.info
            self.bot.scan()
            self.assertEqual(self.bot.state["positions"][POOL]["kind"], kind)
            self.assertEqual(self.bot.watch[0]["status"], "KÚPENÉ (%s)" % kind)
            self.move(0.5)
            web = Web(os.path.join(ROOT, "panel.html"), self.tmp.name)
            web.update(self.bot)
            self.assertEqual(json.loads(web.payload)["stats"][kind]["n"], 1)
        for change in ({"rug": {"risks": [{"level": "danger", "name": "x"}], "score_normalised": 1}},
                       {"info": {"mint_authority": "yes", "freeze_authority": "no"}}):
            self.tearDown()
            self.setUp()
            self.bot.cfg["auto_kinds"] = ["nová", "raketa"]
            self.fake.age = 600
            for k, v in change.items():
                setattr(self.fake, k, v)
            self.bot.check_new()
            self.assertEqual(self.bot.state["positions"], {}, change)

    def test_new_pool_bought_within_a_minute(self):
        self.fake.age = 300
        self.bot.cfg["auto_kinds"] = ["nová", "raketa"]
        self.bot.check_new()
        self.assertEqual(self.bot.state["positions"][POOL]["kind"], "nová")

    def test_manual_sell(self):
        self.bought()
        self.fake.price *= 1.05
        out = manual.handle(self.bot, {"type": "sell", "pool": POOL})
        self.assertEqual(out["type"], "sell", out)
        self.assertEqual(self.bot.state["positions"], {})
        self.assertEqual(self.bot.state["trades"][-1]["reason"], "predal si ručne")
        self.assertGreater(self.bot.state["trades"][-1]["pnl"], 0)
        cash = self.bot.state["cash"]
        self.assertEqual(manual.handle(self.bot, {"type": "sell", "pool": POOL})["type"], "error")
        self.bot.check_exits()
        self.assertEqual(self.bot.state["cash"], cash)

    def test_virtual_deposit_withdraw_is_not_profit(self):
        self.bot.check_exits()
        for kind, amount in (("deposit", "100"), ("withdraw", "250")):
            self.assertEqual(manual.handle(self.bot, {"type": kind, "amount": amount})["type"], "money")
        s = self.bot.state
        self.assertEqual((s["cash"], s["initial_capital"], s["withdrawn"]), (350, 600, 250))
        self.assertAlmostEqual(self.bot.equity() + s["withdrawn"] - s["initial_capital"], 0)
        self.assertEqual(self.bot.daily_loss(), 0)
        for bad in ("-5", "abc", "nan", "9999999"):
            self.assertEqual(manual.handle(self.bot, {"type": "deposit", "amount": bad})["type"], "error")
        self.assertEqual(manual.handle(self.bot, {"type": "withdraw", "amount": 351})["type"], "error")
        self.assertEqual(self.fake.bot(self.tmp.name).state["cash"], 350)

    def test_manual_verdict_no_for_unsafe(self):
        self.fake.info["mint_authority"] = "yes"
        out = manual.evaluate(self.bot, POOL)
        self.assertFalse(out["yes"])
        self.assertIn("mint", " ".join(out["con"]))

    def test_settings_saved_validated_and_reloaded(self):
        good = {"size": "20", "risk": "3", "daily": "15", "target": "40", "trail": "8", "lock": "3", "max": "4"}
        settings.save(self.bot, self.tmp.name, good)
        self.assertAlmostEqual(self.bot.cfg["reward_risk"] * self.bot.cfg["stop_min"], 0.40)
        cfg = load_config()
        settings.load(cfg, self.tmp.name)
        self.assertEqual(settings.current(cfg), settings.current(self.bot.cfg))
        self.assertEqual(cfg["max_positions"], 4)
        for bad in ({"size": "0"}, {"risk": "nan"}, {"max": "99"}, {"trail": "abc"}):
            with self.assertRaises(ApiError):
                settings.save(self.bot, self.tmp.name, dict(good, **bad))
        self.assertEqual(self.bot.cfg["max_positions"], 4)

    def test_wifi_needs_pin(self):
        web = Web(os.path.join(ROOT, "panel.html"), self.tmp.name, port=0)
        web.start("12345678")
        try:
            auth = lambda pin: "Basic " + base64.b64encode(("bot:" + pin).encode()).decode()
            self.assertTrue(web.authorized("192.168.1.5", auth("12345678")))
            self.assertFalse(web.authorized("192.168.1.5", ""))
            for _ in range(10):
                self.assertFalse(web.authorized("192.168.1.6", auth("00000000")))
            self.assertFalse(web.authorized("192.168.1.6", auth("12345678")))   # zablokované
        finally:
            web.server.shutdown()
            web.server.server_close()

    def test_app_files_served(self):
        web = Web(os.path.join(ROOT, "panel.html"), self.tmp.name, port=0)
        web.start()
        try:
            port = web.server.server_address[1]
            for path, want in (("/manifest.json", 200), ("/sw.js", 200), ("/icon-512.png", 200),
                               ("/app/sw.js", 404), ("/config.json", 404), ("/../api.py", 404)):
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                c.request("GET", path)
                self.assertEqual(c.getresponse().status, want, path)
                c.close()
        finally:
            web.server.shutdown()
            web.server.server_close()

    def test_panel_post_needs_token(self):
        web = Web(os.path.join(ROOT, "panel.html"), self.tmp.name, port=0)
        web.start()
        try:
            port = web.server.server_address[1]

            def post(token, host="127.0.0.1", body=b'{"type":"search"}'):
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                c.request("POST", "/akcia", body, {"Host": host, "X-Token": token})
                status = c.getresponse().status
                c.close()
                return status
            self.assertEqual(post("zly"), 403)
            self.assertEqual(post(web.token, host="zly.example"), 403)
            self.assertEqual(post(web.token, body=b"nie json"), 400)
            seen = []
            web.handler = lambda job: seen.append(job) or {"type": "search"}
            self.assertEqual(post("zly"), 403)
            self.assertEqual(seen, [])
            self.assertEqual(post(web.token), 200)
            self.assertEqual(len(seen), 1)
        finally:
            web.server.shutdown()
            web.server.server_close()

    def test_sells_when_falling_from_peak(self):
        self.bought()
        self.move(1.10)
        self.move(0.97)                 # -3 % od vrcholu: ešte drží
        self.assertIn(POOL, self.bot.state["positions"])
        self.move(0.97)                 # -6 % od vrcholu
        self.assertEqual(self.bot.state["trades"][-1]["reason"], "začal klesať")

    def test_locks_profit_at_step_one_and_two(self):
        for rise, reason in ((1.13, "poistený zisk 1"), (1.23, "poistený zisk 2")):
            self.tearDown()
            self.setUp()
            p = self.bought()
            self.move(rise)
            self.move(1.02)                 # stále rastie: drží
            self.move(0.99)                 # malý pokles 1 %: drží
            self.assertIn(POOL, self.bot.state["positions"])
            self.move(0.98)                 # spolu asi 3 % od vrcholu: predá
            trade = self.bot.state["trades"][-1]
            self.assertEqual(trade["reason"], reason)
            self.assertGreater(trade["pnl"], 0)

    def test_liquidity_drop_and_vanished_token(self):
        self.bought()
        self.fake.liq = 1000
        self.move(1.0)
        self.assertEqual(self.bot.state["trades"][-1]["reason"], "pokles likvidity")
        self.tearDown()
        self.setUp()
        self.bought()
        self.fake.gone = True
        self.move(1.0)
        self.assertEqual(len(self.bot.state["trades"]), 0)
        self.fake.now += 3600
        self.bot.state["positions"][POOL]["scanned_until"] = self.fake.now
        self.bot.check_exits()
        self.assertEqual(self.bot.state["trades"][-1]["exit"], 0)

    def test_missed_stop_after_sleep(self):
        p = self.bought()
        self.fake.now += 3600
        low = p["stop"] * p["fx"] * 0.9
        self.fake.five = [[self.fake.now - 1800, self.fake.price, self.fake.price, low, self.fake.price, 1]]
        self.bot.check_exits()
        self.assertEqual(self.bot.state["trades"][-1]["reason"], "stop-loss (spätne)")

    def test_unsafe_tokens_rejected(self):
        for change in ({"mint_authority": "yes"}, {"freeze_authority": None},
                       {"holders": {"distribution_percentage": {"top_10": "80"}}}):
            self.tearDown()
            self.setUp()
            self.fake.info.update(change)
            self.bot.scan()
            self.assertEqual(self.bot.state["positions"], {}, change)
        cfg = self.bot.cfg
        good = Fake().info
        self.assertIsNone(safety_problem(good, {"risks": [], "score_normalised": 1}, cfg))
        for report in ({}, {"risks": [{"level": "danger", "name": "x"}], "score_normalised": 1},
                       {"risks": [], "score_normalised": 90}):
            self.assertTrue(safety_problem(good, report, cfg), report)

    def test_pool_filters(self):
        p = Client._pool(self.fake.pool())
        self.assertIsNone(pool_filter(p, self.bot.cfg, T0))
        for change in ({"liquidity": 10}, {"volume": 10}, {"change_h24": 2000}, {"sells": 999},
                       {"name": "USDC"}):
            self.assertTrue(pool_filter(dict(p, **change), self.bot.cfg, T0), change)

    def test_restart_outage_panel(self):
        self.bought()
        path = pathlib.Path(self.tmp.name, "state.json")
        before = path.read_text(encoding="utf-8")
        self.fake.down = True
        with self.assertRaises(NetworkError):
            self.fake.bot(self.tmp.name).check_exits()
        self.assertEqual(path.read_text(encoding="utf-8"), before)
        web = Web(os.path.join(ROOT, "panel.html"), self.tmp.name)
        web.update(self.bot)
        data = json.loads(web.payload)
        self.assertEqual(len(data["positions"]), 1)
        self.assertTrue(data["positions"][0]["candles"])
        self.assertIn("DOGGO", render(self.bot))
        self.assertEqual([(w["name"], w["status"], w["passed"]) for w in data["watch"]],
                         [("DOGGO", "KÚPENÉ", True)])

    def test_one_failing_list_does_not_stop_scan(self):
        normal = self.bot.client.transport

        def transport(url, timeout):
            if "new_pools" in url:
                raise urllib.error.URLError("výpadok")
            return normal(url, timeout)

        self.bot.client.transport = transport
        self.bot.scan()
        self.assertEqual(self.bot.connection, "OK (online)")
        self.assertTrue(self.bot.watch)

    def test_no_wallet_or_transaction_code(self):
        for f in glob.glob(os.path.join(ROOT, "*.py")):
            text = pathlib.Path(f).read_text(encoding="utf-8")
            for bad in (r"private_?key", r"secret_?key", r"sendTransaction", r"\bsign\(",
                        r"method=.POST", r"data=", r"mnemonic", r"AddOrder"):
                self.assertIsNone(re.search(bad, text, re.I if bad != r"data=" else 0), (f, bad))
        with self.assertRaises(ApiError):
            self.bot.client.token_info("../../evil")


if __name__ == "__main__":
    unittest.main()
