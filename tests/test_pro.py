import json
import tempfile
import unittest

from test_bot import Fake, ROOT          # noqa: F401

import manual                             # noqa: E402
import pro                                # noqa: E402


class ProTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fake = Fake()
        self.bot = self.fake.bot(self.tmp.name)

    def test_math(self):
        a = [(-1) ** i * 0.01 for i in range(40)]
        self.assertAlmostEqual(pro.correlation(a, a), 1)
        self.assertAlmostEqual(pro.correlation(a, [-x for x in a]), -1)
        self.assertIsNone(pro.var99([1, 2], 24))

    def test_funding_is_relative_to_price(self):
        answer = {"tickers": [{"symbol": "PF_SOLUSD", "fundingRate": 0.001, "markPrice": 100}]}
        self.bot.client.transport = lambda url, timeout: json.dumps(answer).encode()
        self.assertAlmostEqual(pro.funding(self.bot.client), 0.00001)

    def test_spread_ignores_fake_sol(self):
        def pair(mint, price, volume):
            return {"chainId": "solana", "pairAddress": "Q" * 44, "priceUsd": str(price),
                    "baseToken": {"symbol": "SOL", "address": mint}, "quoteToken": {"symbol": "USDC"},
                    "liquidity": {"usd": 1e6}, "volume": {"h24": volume}, "pairCreatedAt": 0}
        answer = {"pairs": [pair("F" * 43, 171, 9e9), pair(pro.SOL_MINT, 100.1, 5e6)]}
        self.bot.client.transport = lambda url, timeout: json.dumps(answer).encode()
        self.assertAlmostEqual(pro.spread(self.bot.client, 100.0), 0.001)

    def test_basis_pays_funding_and_fees(self):
        self.assertEqual(manual.handle(self.bot, {"type": "basis", "action": "open", "amount": 100})["type"], "error")
        self.bot.pro = {"funding": 0.0001}
        manual.handle(self.bot, {"type": "basis", "action": "open", "amount": 100})
        self.assertAlmostEqual(self.bot.state["cash"], 399.74)
        self.assertAlmostEqual(self.bot.equity(), 499.74)
        self.fake.now += 3600
        pro.accrue(self.bot)
        self.fake.now += 86400                  # výpadok sa ráta najviac ako hodina
        manual.handle(self.bot, {"type": "basis", "action": "close"})
        trade = self.bot.state["trades"][-1]
        self.assertAlmostEqual(trade["pnl"], 0.01 - 0.52)
        self.assertAlmostEqual(self.bot.state["cash"], 500 + trade["pnl"])
        self.assertNotIn("basis", self.bot.state)


if __name__ == "__main__":
    unittest.main()
