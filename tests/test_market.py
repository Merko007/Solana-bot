import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "src", "main", "python")
sys.path.insert(0, ROOT)

import report                          # noqa: E402
from accounts import Accounts          # noqa: E402
from api import Client                 # noqa: E402
from market import Market              # noqa: E402

POOL = "P" * 40


class MarketTest(unittest.TestCase):
    def test_candles_sorted_cached_and_validated(self):
        calls = []

        def transport(url, timeout):
            calls.append(url)
            rows = [[200, 2, 3, 1, 2, 10], [100, 1, 2, 1, 2, 5]]
            return json.dumps({"data": {"attributes": {"ohlcv_list": rows}}}).encode()
        market = Market(Client(transport=transport, sleep=lambda s: None))
        job = {"type": "candles", "pool": POOL, "frame": "4h"}
        self.assertEqual([r[0] for r in market.job(job)["rows"]], [100, 200])
        market.job(job)
        self.assertEqual(len(calls), 1)
        self.assertIn("ohlcv/hour?aggregate=4", calls[0])
        self.assertEqual(market.job(dict(job, pool="../x"))["type"], "error")
        self.assertEqual(market.job(dict(job, frame="2w"))["type"], "error")

    def test_report_marked_as_demo(self):
        trade = {"pair": "=X;Y", "qty": 10.0, "entry": 1.0, "exit": 1.5, "fees": 0.5,
                 "opened": "2026-01-01 10:00", "closed": "2026-01-02 10:00"}
        text = report.build([trade, dict(trade, closed="2025-05-05 10:00")], 2026)
        self.assertIn("SIMULOVANÉ", text.splitlines()[0])
        self.assertIn("Počet obchodov;1", text)
        self.assertIn("Rozdiel €;4,50", text)
        self.assertIn(";X Y;", text)

    def test_removed_account_is_gone(self):
        with tempfile.TemporaryDirectory() as root:
            accounts = Accounts(root)
            accounts.cloud_login("uid1", "a@b.sk", "", True)
            folder = accounts.folder(accounts.active())
            accounts.remove("uid1")
            self.assertFalse(os.path.exists(folder))
            self.assertIsNone(accounts.active())
            self.assertFalse(any(u.get("cloud") == "uid1" for u in Accounts(root).users))


if __name__ == "__main__":
    unittest.main()
