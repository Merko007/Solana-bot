"""Vstupný bod pre Android: panel beží stále, bot beží pre prihlásené, inak naposledy použité konto."""
import base64
import gzip
import json
import logging
import os
import secrets
import threading

from store import _write_atomic

PORT = 8767                   # nie 8766: tam môže bežať starý bot z Termuxu
SYNCED = ("state.json", "settings.json", "history.csv")
_quit = threading.Event()      # koniec celej služby
_switch = threading.Event()    # prepnutie konta, nové údaje alebo koniec
_accounts = None
_running = None                # konto, pre ktoré práve beží bot
_jobs = []                     # zmeny, ktoré sa smú zapísať iba keď bot stojí


def _changed():
    if _accounts.active() != _running:     # odhlásenie bota nezastaví
        _switch.set()


def device_id():
    path = os.path.join(_accounts.root, "device.txt")
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        value = secrets.token_hex(8)
        _write_atomic(path, value)
        return value


def _active():
    return _accounts.record(_accounts.active()) if _accounts else None


def cloud_uid():
    return (_active() or {}).get("cloud", "")


def is_view():
    return bool((_active() or {}).get("view"))


def busy():
    return bool(_jobs)


def export():
    """Účet ako jeden zbalený text pre databázu. Zariadenie, ktoré iba zobrazuje, nič neposiela."""
    user = _active()
    if not user or user.get("view") or _jobs:
        return ""
    files = {}
    for name in SYNCED:
        try:
            with open(os.path.join(_accounts.folder(user["id"]), name), encoding="utf-8") as f:
                files[name] = f.read()
        except OSError:
            continue
    if not files:
        return ""
    return base64.b64encode(gzip.compress(json.dumps(files).encode("utf-8"), mtime=0)).decode("ascii")


def _write(uid, bundle):
    files = json.loads(gzip.decompress(base64.b64decode(bundle)))
    folder = _accounts.folder(uid)
    for name in SYNCED:                        # iba známe mená, nič iné z databázy
        if name in files:
            _write_atomic(os.path.join(folder, name), files[name])
            if name == "state.json":
                _write_atomic(os.path.join(folder, "state.json.bak"), files[name])


def cloud_login(cloud, email, name, bundle, mine):
    """mine: obchodujúcim zariadením je toto (alebo účet v databáze ešte nie je)."""
    if _accounts is None:
        raise RuntimeError("Bot sa ešte spúšťa.")
    known = any(u.get("cloud") == cloud for u in _accounts.users)

    def job():
        uid = _accounts.cloud_login(cloud, email, name, bool(bundle))
        _accounts.set_view(uid, not mine)
        if bundle and not (mine and known):    # vlastné údaje obchodujúceho zariadenia sú novšie
            _write(uid, bundle)
    _jobs.append(job)
    _switch.set()


def apply(cloud, bundle, view):
    """Údaje z databázy: od obchodujúceho zariadenia, alebo pri prevzatí obchodovania."""
    def job():
        user = _active()
        if not user or user.get("cloud") != cloud:
            return
        _accounts.set_view(user["id"], view)
        if bundle:
            _write(user["id"], bundle)
    _jobs.append(job)
    _switch.set()


def run(data_dir):
    import main
    from accounts import Accounts
    from market import Market
    from web import Web
    global _accounts, _running
    _quit.clear()
    _switch.clear()
    del _jobs[:]
    accounts = _accounts = Accounts(data_dir)
    web = Web(os.path.join(main.ROOT, "panel.html"), data_dir, port=PORT)
    web.accounts = accounts
    web.changed = _changed
    web.market = market = Market()
    main.shared_limit = market.client        # spoločný limit požiadaviek pre bota aj graf
    os.makedirs(data_dir, exist_ok=True)
    pin = main.wifi_pin(data_dir)            # počítač v domácej Wi-Fi sa prihlási PIN-om
    web.wifi = lambda: {"url": "http://%s:%d" % (main.wifi_address(), PORT), "pin": pin}
    web.start(pin)
    try:
        while not _quit.is_set():
            _switch.clear()
            while _jobs:
                try:
                    _jobs[0]()
                except (ValueError, OSError, KeyError) as e:
                    logging.getLogger("bot").warning("Synchronizácia: %s", e)
                _jobs.pop(0)
            uid = _running = accounts.active()
            if not uid:
                _switch.wait(1)
                continue
            code = main.main([], stop=_switch, web=web, data_dir=accounts.folder(uid), owner=uid,
                             view=is_view())
            for handler in logging.root.handlers[:]:      # ďalšie konto píše do vlastného záznamu
                logging.root.removeHandler(handler)
                handler.close()
            if code:                                      # poškodený stav: neobchodovať, dať sa odhlásiť
                accounts.forget()
    finally:
        web.server.shutdown()
        web.server.server_close()


def delete_account(cloud):
    """Vymaže údaje účtu z telefónu (z databázy ich maže Android časť)."""
    def job():
        _accounts.remove(cloud)
    _jobs.append(job)
    _switch.set()


def stop():
    _quit.set()
    _switch.set()
