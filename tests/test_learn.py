import os
import unittest

from test_bot import Fake, MINT, POOL, ROOT          # noqa: F401

import learn                                          # noqa: E402
import manual                                         # noqa: E402
import tempfile                                       # noqa: E402


class LearnTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fake = Fake()
        self.bot = self.fake.bot(self.tmp.name)

    def trade(self, factor):
        """Ručný nákup, pohyb ceny a ručný predaj."""
        self.fake.now += 4000
        price = self.fake.price
        manual.buy(self.bot, POOL, 20)
        self.fake.price *= factor
        self.fake.now += 120
        manual.sell(self.bot, POOL)
        self.fake.price = price

    def test_needs_examples_then_buys_like_you(self):
        for _ in range(9):
            self.trade(1.2)
        self.assertFalse(learn.ready(self.bot.state["trades"]))
        self.bot.scan()
        self.assertEqual(self.bot.state["positions"], {})
        self.trade(1.2)
        self.fake.now += 4000
        self.bot.scan()
        p = self.bot.state["positions"][POOL]
        self.assertEqual(p["kind"], learn.KIND)
        self.assertAlmostEqual(p["take"] / p["entry"] - 1, learn.exits(self.bot.state["trades"])["gain"])

    def test_losing_examples_are_not_copied(self):
        for i in range(12):
            self.trade(1.2 if i % 2 else 0.96)
        self.assertFalse(learn.matches(self.bot.state["trades"], self.bot.state["trades"][-1]["f"]))

    def test_stops_when_it_loses(self):
        lost = {"kind": learn.KIND, "pnl": -1.0}
        self.bot.state["trades"] = [dict(lost) for _ in range(learn.GUARD)]
        self.assertTrue(learn.paused(self.bot.state))
        manual.set_learning(self.bot, "buy", True)
        self.assertFalse(learn.paused(self.bot.state))

    def test_kelly_stops_a_losing_strategy(self):
        row = lambda pnl: {"kind": "signál", "qty": 1.0, "entry": 10.0, "pnl": pnl}
        self.assertIsNone(learn.kelly([row(-1)] * 29, "signál"))
        self.assertLess(learn.kelly([row(1)] + [row(-1)] * 29, "signál"), 0)
        self.assertAlmostEqual(learn.kelly([row(2), row(-1)] * 20, "signál"), 0.25)
        self.bot.state["trades"] = [row(-1)] * 30
        self.bot.scan()
        self.assertEqual(self.bot.state["positions"], {})
        manual.set_learning(self.bot, "kelly", False)
        self.bot.scan()
        self.assertIn(POOL, self.bot.state["positions"])

    def test_my_coins_are_never_sold_by_bot(self):
        manual.buy(self.bot, POOL, 20)
        manual.set_learning(self.bot, "myexit", True)      # platí aj pre už kúpené
        for factor, liquidity in ((1.5, 400000), (0.2, 400000), (1.0, 1000)):
            self.fake.now += 4000                          # aj po výpadku a po časovom limite
            self.fake.price *= factor
            self.fake.liq = liquidity
            self.bot.check_exits()
        self.fake.gone = True
        for _ in range(2):
            self.fake.now += 4000
            self.bot.check_exits()
        self.assertIn(POOL, self.bot.state["positions"])
        self.assertEqual(self.bot.state["trades"], [])
        self.fake.gone = False
        manual.sell(self.bot, POOL)
        self.assertEqual(self.bot.state["trades"][-1]["reason"], "predal si ručne")


if __name__ == "__main__":
    unittest.main()
