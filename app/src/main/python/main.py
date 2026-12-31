#!/usr/bin/env python3
"""Spustenie: python main.py [--check | --status]"""
import argparse
import fcntl
import json
import logging
import logging.handlers
import os
import secrets
import settings
import socket
import sys
import time

import economy
import manual
import pro
from api import ApiError, Client
from engine import Bot
from store import StateError, Store
from web import Web

ROOT = os.path.dirname(os.path.abspath(__file__))


def load_config():
    with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as f:
        return json.load(f)


def render(bot, note=""):
    with bot.lock:
        return _render(bot, note)


def _render(bot, note):
    st = bot.state
    equity = bot.equity()
    out = ["SOLANA MEMECOIN BOT  (iba SIMULÁCIA)", time.strftime("%d.%m.%Y %H:%M:%S"), "-" * 40,
           "Spojenie : " + bot.connection,
           "Hotovosť : %.2f €" % st["cash"],
           "Portfólio: %.2f €" % equity,
           "Zisk/str.: %+.2f €" % (equity + st.get("withdrawn", 0) - st["initial_capital"]),
           "Dnešná strata: %.2f € | zostáva %.2f €" % (bot.daily_loss(), bot.daily_remaining()),
           "-" * 40, "POZÍCIE (%d/%d)" % (len(st["positions"]), bot.cfg["max_positions"])]
    for k, p in st["positions"].items():
        out.append("%s %+.1f %%" % (p["name"], (bot.price(k) / p["entry"] - 1) * 100))
    out += ["-" * 40, "OBCHODY (%d)" % len(st["trades"])]
    out += ["%s %+.2f € %s" % (t["pair"], t["pnl"], t["reason"]) for t in st["trades"][-5:]]
    out += ["-" * 40, "Sken: " + (bot.scan_info or "prebieha...")]
    out += ["Odmietnutý %s: %s" % (bot.pairs[k]["name"], s["why"])
            for k, s in bot.signals.items() if s.get("why")][:5]
    if note:
        out.append(note)
    return "\n".join(out)


def wifi_pin(data):
    path = os.path.join(data, "pin.txt")
    try:
        with open(path, encoding="utf-8") as f:
            pin = f.read().strip()
        if len(pin) >= 8:
            return pin
    except OSError:
        pass
    pin = "%08d" % secrets.randbelow(10 ** 8)
    with open(path, "w", encoding="utf-8") as f:
        f.write(pin)
    return pin


def wifi_address():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))      # nič sa neposiela, iba zistí vlastnú adresu
            return s.getsockname()[0]
    except OSError:
        return "IP-telefónu"


shared_limit = None


class Cancelled(BaseException):
    """Odhlásenie počas skenu: okamžite opustí aj dlhé čakanie na údaje."""


def cancellable_client(stop):
    client = Client()
    if shared_limit:
        client._times, client._lock = shared_limit._times, shared_limit._lock
    get, pause = client.transport, client.sleep

    def transport(url, timeout):
        if stop.is_set():
            raise Cancelled
        return get(url, timeout)

    def sleep(seconds):
        if stop.wait(seconds) if pause is time.sleep else pause(seconds):
            raise Cancelled

    client.transport, client.sleep = transport, sleep
    return client


def main(argv=None, stop=None, web=None, data_dir=None, owner=None, view=False):
    ap = argparse.ArgumentParser()
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true")
    group.add_argument("--status", action="store_true")
    ap.add_argument("--wifi", action="store_true", help="panel aj pre PC v tej istej Wi-Fi")
    args = ap.parse_args(argv)
    cfg, client = load_config(), cancellable_client(stop) if stop else Client()

    if args.check:
        ok = True
        try:
            pools = client.trending(1)
            print("GeckoTerminal trendy:", len(pools))
            p = max(pools, key=lambda x: x["liquidity"])
            print("Sviečky:", len(client.candles(p["pool"], 15, time.time())))
            info = client.token_info(p["mint"])
            print("Info: mint=%s freeze=%s holders=%s" % (
                info.get("mint_authority"), info.get("freeze_authority"), bool(info.get("holders"))))
            report = client.rugcheck(p["mint"])
            print("RugCheck skóre:", report.get("score_normalised"))
            print("Kurz EUR/USD:", client.eurusd())
            ok = bool(pools)
        except (ApiError, ValueError) as e:
            print("CHYBA:", e)
            ok = False
        print("PRIPOJENIE OK" if ok else "Pripojenie zlyhalo")
        return 0 if ok else 1

    data = data_dir or os.environ.get("BOT_DATA") or os.path.join(ROOT, "data")
    try:
        store = Store(data, cfg["initial_capital"])
        if args.status:
            bot = Bot(cfg, client, store)
            bot.connection = "offline náhľad"
            print(render(bot))
            return 0
        lock = open(os.path.join(data, "bot.lock"), "w")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("Bot už beží v inom okne.")
            return 3
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                            handlers=[logging.handlers.RotatingFileHandler(
                                os.path.join(data, "bot.log"), maxBytes=500_000, backupCount=3,
                                encoding="utf-8")])
        settings.load(cfg, data)
        bot = Bot(cfg, client, store)
        economy.ensure(bot, data)
    except StateError as e:
        print(e)
        return 2

    shared = web is not None            # server patrí aplikácii, nie tomuto sedeniu
    if shared:
        web.use(data, owner)
        pin, address = None, "http://127.0.0.1:%d" % web.port
    else:
        web = Web(os.path.join(ROOT, "panel.html"), data, port=8766)
        try:
            pin = wifi_pin(data) if args.wifi else None
            address = web.start(pin)
        except OSError:
            address = "nebeží (obsadený port)"

    def show(note=""):
        web.update(bot, note)
        print("\033[2J\033[H" + render(bot, note + "\nGrafy: " + address), flush=True)

    if args.wifi and address.startswith("http"):
        web.wifi = {"url": "http://%s:8766" % wifi_address(), "pin": pin}
        address += "\nPC/notebook: %s\nMeno: bot\nPIN: %s" % (web.wifi["url"], pin)
    elif address.startswith("http"):
        address += "\nPre PC/notebook spusti: bash run.sh --wifi"

    def handle(job):
        client.urgent()
        try:
            return act(job)
        except Cancelled:
            return {"type": "error", "message": "Konto sa práve odhlásilo."}

    def act(job):
        if view and job.get("type") in ("buy", "sell", "answer", "settings", "learn", "basis"):
            return {"type": "error", "message": "Obchoduje iné zariadenie. Ťukni na „Obchodovať tu“."}
        if job.get("type") in ("deposit", "withdraw"):
            return {"type": "error", "message": "Peniaze sa dajú získať iba testami."}
        if job.get("type") == "settings":
            try:
                out = settings.save(bot, data, job)
            except (ApiError, OSError) as e:
                return {"type": "error", "message": str(e)[:150]}
        else:
            out = manual.handle(bot, job)
        if out["type"] in ("buy", "sell", "answer", "settings", "learn", "basis"):
            web.update(bot)
        return out

    web.handler = handle
    bot.on_update = lambda: web.update(bot)
    next_scan = next_pro = failures = 0
    try:
        if view:                        # iba zobrazenie: žiadne skeny, nákupy ani predaje
            bot.connection = "OK (online)"
            web.view = True
            while not stop.is_set():
                web.update(bot)
                stop.wait(10)
            return 0
        web.view = False
        show("Skenujem, prvýkrát to trvá pár minút...")
        while not (stop and stop.is_set()):
            note, pause = "", cfg["exit_check_seconds"]
            scanning = time.time() >= next_scan
            try:
                if scanning:
                    started = time.time()
                    client.hurry(not next_scan)
                    bot.scan()
                    client.hurry(False)
                    next_scan = started + cfg["scan_interval_seconds"]
                    failures = 0
                else:
                    bot.check_exits()
                    bot.check_new()
                    if bot.state["positions"]:      # ceny sa naozaj načítali
                        failures = 0
                if time.time() >= next_pro:          # raz za 15 minút
                    next_pro = time.time() + 900
                    pro.refresh(bot)
                pro.accrue(bot)
            except (ApiError, OSError) as e:
                failures += 1
                note = "Skúšam znova..."
                logging.getLogger("bot").warning(str(e)[:120])
                if failures >= 3:                   # jeden výpadok ešte nie je chyba spojenia
                    bot.connection = "CHYBA"
                    note = str(e)[:120]
                if scanning:
                    client.hurry(False)
                    if failures >= 2:               # medzi pokusmi o sken sa strážia pozície
                        next_scan = time.time() + 60
            show(note)
            if stop:
                stop.wait(pause)
            else:
                time.sleep(pause)
    except Cancelled:
        return 0
    except KeyboardInterrupt:
        print("\nBot zastavený, stav je uložený.")
        return 0
    finally:
        if stop:
            web.handler = lambda job: {"type": "error", "message": "Bot sa ešte spúšťa."}
            if not shared and getattr(web, "server", None):
                web.server.shutdown()
                web.server.server_close()
            lock.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
