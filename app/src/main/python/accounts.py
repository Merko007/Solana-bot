"""Kontá uložené iba v tomto telefóne. Každé konto má vlastný priečinok a vlastný simulovaný účet."""
import json
import os
import shutil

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
        self.last_path = os.path.join(root, "bot.txt")      # pre ktoré konto bot obchoduje
        try:
            with open(self.last_path, encoding="utf-8") as f:
                last = f.read().strip()
        except OSError:
            last = ""
        self._last = last if any(u["id"] == last for u in self.users) else self._current

    def current(self):
        return self._current

    def active(self):
        """Konto, pre ktoré beží bot: prihlásené, po odhlásení naposledy prihlásené."""
        return self._current or self._last

    def forget(self):
        self._enter(None)
        self._last = None
        _write_atomic(self.last_path, "")

    def name(self, uid=None):
        uid = uid or self._current
        return next((u["name"] for u in self.users if u["id"] == uid), "")

    def folder(self, uid):
        path = os.path.join(self.root, "users", uid)
        os.makedirs(path, exist_ok=True)
        return path

    def record(self, uid):
        return next((u for u in self.users if u["id"] == uid), None)

    def _save(self):
        _write_atomic(self.path, json.dumps(self.users, ensure_ascii=False))

    def _enter(self, uid):
        _write_atomic(self.session, uid or "")
        if uid:
            _write_atomic(self.last_path, uid)
            self._last = uid
        self._current = uid

    def _create(self, user):
        uid = "u%d" % (len(self.users) + 1)
        folder = self.folder(uid)
        if not self.users:      # účet spred zavedenia kont pripadne prvému kontu
            for item in LEGACY:
                old = os.path.join(self.root, item)
                if os.path.exists(old):
                    os.replace(old, os.path.join(folder, item))
        self.users.append(dict(user, id=uid))
        self._save()
        return uid

    def cloud_login(self, cloud, email, name, has_remote):
        """Totožnosť overil Firebase v Android časti. Panel túto funkciu volať nevie."""
        if not cloud:
            raise ValueError("Chýba identifikátor konta.")
        user = next((u for u in self.users if u.get("cloud") == cloud), None)
        if not user:
            last = self.record(self._last)
            if last and "cloud" not in last and not has_remote:
                user = last                      # doterajší účet v telefóne prejde do online konta
            else:
                name = (name or email.split("@")[0] or "Konto").strip()[:20]
                user = self.record(self._create({"name": name}))
            for key in ("hash", "salt", "google"):
                user.pop(key, None)
            user["cloud"] = cloud
            self._save()
        self._enter(user["id"])
        return user["id"]

    def set_view(self, uid, view):
        """view=True: toto zariadenie účet iba zobrazuje, obchoduje iné."""
        self.record(uid)["view"] = bool(view)
        self._save()

    def logout(self):
        self._enter(None)

    def remove(self, cloud):
        user = next((u for u in self.users if u.get("cloud") == cloud), None)
        if not user:
            return
        self.forget()
        shutil.rmtree(self.folder(user["id"]), ignore_errors=True)
        user.clear()
        user.update(id="x%d" % len(self.users), name="")     # číslovanie priečinkov ostane
        self._save()

    def job(self, job):
        """Požiadavka z panela: iba odhlásenie. Prihlásenie robí Android časť."""
        if job.get("type") != "logout":
            return {"type": "error", "message": "Neznáma požiadavka."}
        try:
            self.logout()
        except OSError as e:
            return {"type": "error", "message": str(e)[:150]}
        return {"type": "ok"}
