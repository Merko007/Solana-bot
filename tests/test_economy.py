import json
import os
import tempfile
import unittest

from test_bot import Fake, ROOT          # noqa: F401

import economy                            # noqa: E402
import manual                             # noqa: E402


class EconomyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bot = Fake().bot(self.tmp.name)

    def answer(self, question, ok=True):
        return manual.handle(self.bot, {"type": "answer", "id": question, "ok": ok})

    def test_starts_at_zero_and_pays_once(self):
        self.bot.scan()                                     # starý účet už niečo má
        economy.ensure(self.bot, self.tmp.name)
        self.assertEqual((self.bot.state["cash"], self.bot.state["positions"]), (0, {}))
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "state-pred-testami.json")))
        self.assertEqual(self.answer("u1:a")["paid"], 5)
        self.assertEqual(self.answer("u1:a")["paid"], 0)
        self.assertEqual(self.answer("u1:b", False)["paid"], 0)
        self.assertEqual(self.answer("<zle>")["type"], "error")
        self.assertEqual((self.bot.state["cash"], self.bot.equity()), (5, 5))
        self.assertFalse(self.bot.state["day"]["halted"])
        economy.ensure(self.bot, self.tmp.name)             # druhýkrát sa nič nenuluje
        self.assertEqual(self.bot.state["cash"], 5)

    def test_bot_does_not_spend_earned_money_by_itself(self):
        economy.ensure(self.bot, self.tmp.name)
        for i in range(100):
            self.answer("u1:%d" % i)
        self.bot.scan()
        self.assertEqual(self.bot.state["positions"], {})
        self.assertEqual(self.bot.state["cash"], 500)


if __name__ == "__main__":
    unittest.main()
