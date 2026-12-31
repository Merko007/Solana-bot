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


TOKEN = {}


def post(job):
    found = re.search(r'TOKEN="([0-9a-f]{32})"', get("/"))     # token má iba panel po prihlásení
    token = TOKEN["last"] = found.group(1) if found else TOKEN.get("last", "")
    request = urllib.request.Request(URL + "/akcia", json.dumps(job).encode(), {"X-Token": token})
    return json.load(OPEN(request, timeout=10))


class AccountsTest(unittest.TestCase):
    def start(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        thread = threading.Thread(target=android_main.run, args=(tmp.name,), daemon=True)
        thread.start()
        self.addCleanup(thread.join, 10)
        self.addCleanup(android_main.stop)
        wait(lambda: get("/"))
        return tmp.name

    def test_two_devices_one_account(self):
        defaults = api.Client.__init__.__defaults__
        api.Client.__init__.__defaults__ = (offline, time.sleep, time.monotonic)
        self.addCleanup(setattr, api.Client.__init__, "__defaults__", defaults)
        self.start()
        state = lambda: json.loads(get("/stav"))
        self.assertIn("Zabudnuté heslo", get("/"))
        self.assertEqual(state(), {})

        android_main.cloud_login("abc", "peter@example.com", "Peter", "", True)   # prvé zariadenie
        self.assertEqual(wait(lambda: state().get("user")), "Peter")
        self.assertEqual(post({"type": "login", "name": "x", "password": "y"})["type"], "error")
        self.assertEqual(post({"type": "deposit", "amount": 100})["type"], "error")     # peniaze iba z testov
        self.assertEqual(post({"type": "answer", "id": "u1:abc", "ok": True})["paid"], 5)
        bundle = android_main.export()
        self.assertTrue(bundle)

        post({"type": "logout"})
        self.assertEqual(state(), {})                            # údaje sú skryté
        time.sleep(0.3)
        self.assertFalse(android_main._switch.is_set())          # bot beží ďalej

        android_main.cloud_login("def", "eva@example.com", None, "", True)
        wait(lambda: state().get("user") == "eva")
        self.assertEqual(state()["cash"], 0)                     # nové konto začína od nuly

        # to isté konto ako na "druhom zariadení": iba zobrazuje
        android_main.cloud_login("ghi", "iny@example.com", "Iny", bundle, False)
        wait(lambda: state().get("user") == "Iny" and state().get("view"))
        self.assertEqual(state()["cash"], 5)
        self.assertEqual(post({"type": "answer", "id": "u1:xyz", "ok": True})["type"], "error")
        self.assertEqual(android_main.export(), "")              # neprepíše databázu

        android_main.apply("ghi", bundle, False)                 # "Obchodovať tu"
        wait(lambda: state().get("view") is False)
        self.assertEqual(post({"type": "answer", "id": "u1:xyz", "ok": True})["paid"], 5)

    def test_local_account_moves_online(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, "state.json"), "w") as f:
                f.write("stare")
            old = Accounts(root)
            uid = old._create({"name": "Merko07", "hash": "x", "salt": "y"})
            old._enter(uid)
            self.assertEqual(old.cloud_login("abc", "m@example.com", None, False), uid)
            self.assertEqual(old.name(), "Merko07")
            self.assertNotIn("hash", old.record(uid))
            with open(os.path.join(old.folder(uid), "state.json")) as f:
                self.assertEqual(f.read(), "stare")
            self.assertNotEqual(old.cloud_login("def", "e@example.com", None, False), uid)
            old.logout()
            again = Accounts(root)
            self.assertIsNone(again.current())
            self.assertEqual(again.name(again.active()), "e")    # bot po reštarte beží ďalej


if __name__ == "__main__":
    unittest.main()
