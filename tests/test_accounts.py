import json
import os
import re
import sys
import tempfile
import threading
import time
import unittest
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "src", "main", "python")
sys.path.insert(0, ROOT)

import android_main                                       # noqa: E402
import api                                                # noqa: E402
from accounts import Accounts                             # noqa: E402

OPEN = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
URL = "http://127.0.0.1:%d" % android_main.PORT


def offline(*args, **kwargs):
    raise OSError("offline")


def wait(condition):
    for _ in range(100):
        try:
            value = condition()
        except OSError:
            value = None
        if value:
            return value
        time.sleep(0.1)
    raise AssertionError("nedočkal som sa")


def get(path):
    return OPEN(URL + path, timeout=5).read().decode()


def post(job):
    token = re.search(r'(?:X-Token":|TOKEN=)"([0-9a-f]{32})"', get("/")).group(1)
    request = urllib.request.Request(URL + "/akcia", json.dumps(job).encode(), {"X-Token": token})
    return json.load(OPEN(request, timeout=10))


class AccountsTest(unittest.TestCase):
    def test_each_account_has_its_own_money(self):
        defaults = api.Client.__init__.__defaults__
        api.Client.__init__.__defaults__ = (offline, time.sleep, time.monotonic)
        self.addCleanup(setattr, api.Client.__init__, "__defaults__", defaults)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        thread = threading.Thread(target=android_main.run, args=(tmp.name,), daemon=True)
        thread.start()
        self.addCleanup(thread.join, 10)
        self.addCleanup(android_main.stop)
        state = lambda: json.loads(get("/stav"))

        self.assertIn("Vytvoriť nové konto", wait(lambda: get("/")))
        self.assertEqual(state(), {})
        self.assertEqual(post({"type": "register", "name": "Peter", "password": "tajne1"})["type"], "ok")
        self.assertEqual(wait(lambda: state().get("user")), "Peter")
        self.assertEqual(post({"type": "deposit", "amount": 100})["type"], "money")
        post({"type": "logout"})
        self.assertEqual(state(), {})                            # údaje sú skryté
        time.sleep(0.5)
        self.assertFalse(android_main._switch.is_set())          # ale bot beží ďalej
        self.assertEqual(android_main._running, "u1")
        self.assertIn("Vytvoriť nové konto", get("/"))
        self.assertEqual(post({"type": "deposit", "amount": 100})["type"], "error")

        self.assertEqual(post({"type": "register", "name": "peter", "password": "ine123"})["type"], "error")
        post({"type": "register", "name": "Eva", "password": "heslo2"})
        self.assertEqual(wait(lambda: state().get("user")), "Eva")
        self.assertEqual(state()["cash"], 500)                   # nové konto začína od začiatku
        post({"type": "logout"})
        self.assertEqual(post({"type": "login", "name": "Eva", "password": "zle"})["type"], "error")
        self.assertEqual(post({"type": "login", "name": "PETER", "password": "tajne1"})["type"], "ok")
        wait(lambda: state().get("user") == "Peter")
        self.assertEqual(state()["cash"], 600)                   # Petrov účet ostal jeho
        with open(os.path.join(tmp.name, "users.json"), encoding="utf-8") as f:
            self.assertNotIn("heslo2", f.read())

    def test_google_account(self):
        with tempfile.TemporaryDirectory() as root:
            accounts = Accounts(root)
            accounts.register("Peter", "tajne1")
            accounts.google("Peter@example.com", "Peter")      # rovnaké meno, iné konto
            first = accounts.current()
            self.assertEqual(accounts.name(), "Peter 2")
            accounts.logout()
            accounts.google("peter@example.com", "Peter Iný")  # ten istý Google účet
            self.assertEqual(accounts.current(), first)
            with self.assertRaises(ValueError):
                accounts.login("Peter 2", "")                  # bez hesla sa doň nedá dostať
            self.assertEqual(accounts.job({"type": "google", "name": "x", "password": "y"})["type"], "error")

    def test_first_account_keeps_old_data(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, "state.json"), "w") as f:
                f.write("stare")
            accounts = Accounts(root)
            accounts.register("Peter", "tajne1")
            first = accounts.current()
            with open(os.path.join(accounts.folder(first), "state.json")) as f:
                self.assertEqual(f.read(), "stare")
            accounts.register("Eva", "heslo2")
            self.assertEqual(os.listdir(accounts.folder(accounts.current())), [])
            self.assertEqual(Accounts(root).name(), "Eva")     # prihlásenie prežije reštart
            accounts.logout()
            again = Accounts(root)
            self.assertIsNone(again.current())
            self.assertEqual(again.name(again.active()), "Eva")   # bot po reštarte beží ďalej


if __name__ == "__main__":
    unittest.main()
