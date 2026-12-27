"""Vstupný bod pre Android: nastaví priečinok s údajmi a beží bota vo vlákne služby."""
import os
import threading

_stop = threading.Event()


def run(data_dir):
    os.makedirs(data_dir, exist_ok=True)
    os.environ["BOT_DATA"] = data_dir
    import main
    _stop.clear()
    return main.main([], stop=_stop)


def stop():
    _stop.set()
