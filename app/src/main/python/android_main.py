"""Vstupný bod pre Android: panel beží stále, bot beží pre prihlásené, inak naposledy použité konto."""
import logging
import os
import threading

PORT = 8767                   # nie 8766: tam môže bežať starý bot z Termuxu
_quit = threading.Event()      # koniec celej služby
_switch = threading.Event()    # prihlásenie, odhlásenie alebo koniec
_accounts = None
_running = None                # konto, pre ktoré práve beží bot


def _changed():
    if _accounts.active() != _running:     # odhlásenie bota nezastaví
        _switch.set()


def google_login(email, name):
    if _accounts is None:
        raise RuntimeError("Bot sa ešte spúšťa.")
    _accounts.google(email, name)
    _changed()


def run(data_dir):
    import main
    from accounts import Accounts
    from web import Web
    _quit.clear()
    _switch.clear()
    global _accounts, _running
    accounts = _accounts = Accounts(data_dir)
    web = Web(os.path.join(main.ROOT, "panel.html"), data_dir, port=PORT)
    web.accounts = accounts
    web.changed = _changed
    web.start()
    try:
        while not _quit.is_set():
            _switch.clear()
            uid = _running = accounts.active()
            if not uid:
                _switch.wait(1)
                continue
            code = main.main([], stop=_switch, web=web, data_dir=accounts.folder(uid), owner=uid)
            for handler in logging.root.handlers[:]:      # ďalšie konto píše do vlastného záznamu
                logging.root.removeHandler(handler)
                handler.close()
            if code:                                      # poškodený stav: neobchodovať, dať sa odhlásiť
                accounts.forget()
    finally:
        web.server.shutdown()
        web.server.server_close()


def stop():
    _quit.set()
    _switch.set()
