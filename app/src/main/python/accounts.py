"""Kontá uložené iba v tomto telefóne. Každé konto má vlastný priečinok a vlastný simulovaný účet."""
import hashlib
import json
import os
import secrets
import time

from store import _write_atomic

LEGACY = ("state.json", "state.json.bak", "trades.csv", "settings.json", "history.csv")


class Accounts:
    def __init__(self, root):
        os.makedirs(root, exist_ok=True)
        self.root = root
        self.path = os.path.join(root, "users.json")
        self.session = os.path.join(root, "session.txt")
        try:
            with open(self.path, encoding="utf-8") as f:
                self.users = json.load(f)
        except FileNotFoundError:
            self.users = []
        try:
            with open(self.session, encoding="utf-8") as f:
                uid = f.read().strip()
        except OSError:
            uid = ""
        self._current = uid if any(u["id"] == uid for u in self.users) else None

    @staticmethod
    def _hash(password, salt):
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 100_000).hex()

    def current(self):
        return self._current

    def name(self):
        return next((u["name"] for u in self.users if u["id"] == self._current), "")

    def folder(self, uid):
        path = os.path.join(self.root, "users", uid)
        os.makedirs(path, exist_ok=True)
        return path

    def _find(self, name):
        return next((u for u in self.users if u["name"].casefold() == name.casefold()), None)

    def _enter(self, uid):
        _write_atomic(self.session, uid or "")
        self._current = uid

    def register(self, name, password):
        name = name.strip()
        if not 2 <= len(name) <= 20 or not name.isprintable():
            raise ValueError("Meno musí mať 2 až 20 znakov.")
        if not 4 <= len(password) <= 100:
            raise ValueError("Heslo musí mať aspoň 4 znaky.")
        if self._find(name):
            raise ValueError("Toto meno už v telefóne existuje.")
        uid = "u%d" % (len(self.users) + 1)
        folder = self.folder(uid)
        if not self.users:      # účet spred zavedenia kont pripadne prvému kontu
            for item in LEGACY:
                old = os.path.join(self.root, item)
                if os.path.exists(old):
                    os.replace(old, os.path.join(folder, item))
        salt = secrets.token_hex(16)
        self.users.append({"id": uid, "name": name, "salt": salt, "hash": self._hash(password, salt)})
        _write_atomic(self.path, json.dumps(self.users, ensure_ascii=False))
        self._enter(uid)

    def login(self, name, password):
        user = self._find(name.strip())
        if not user or not secrets.compare_digest(self._hash(password, user["salt"]), user["hash"]):
            time.sleep(1)       # spomalí hádanie hesla
            raise ValueError("Nesprávne meno alebo heslo.")
        self._enter(user["id"])

    def logout(self):
        self._enter(None)

    def job(self, job):
        """Požiadavka z panela: register, login alebo logout."""
        try:
            if job["type"] == "logout":
                self.logout()
            else:
                name, password = job.get("name"), job.get("password")
                if not isinstance(name, str) or not isinstance(password, str):
                    raise ValueError("Vyplň meno aj heslo.")
                getattr(self, job["type"])(name, password)
        except (ValueError, OSError) as e:
            return {"type": "error", "message": str(e)[:150]}
        return {"type": "ok"}
