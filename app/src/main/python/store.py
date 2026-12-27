"""Bezpečné ukladanie stavu: atomický zápis + záloha."""
import csv
import json
import os


class StateError(Exception):
    pass


def new_state(capital):
    return {"version": 2, "initial_capital": capital, "cash": capital, "positions": {},
            "trades": [], "day": {"date": None, "start_equity": capital, "halted": False},
            "last_entry_candle": {}, "last_exit_ts": {}, "prices": {}, "scanned_candle": 0,
            "next_id": 1}


def _write_atomic(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    try:
        fd = os.open(os.path.dirname(os.path.abspath(path)), os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass


def _read(path):
    with open(path, encoding="utf-8") as f:
        state = json.load(f)
    required = new_state(0)
    if not isinstance(state, dict) or any(k not in state for k in required):
        raise ValueError("neúplný stav")
    return state


class Store:
    def __init__(self, directory, capital):
        os.makedirs(directory, exist_ok=True)
        self.path = os.path.join(directory, "state.json")
        self.backup = self.path + ".bak"
        self.csv_path = os.path.join(directory, "trades.csv")
        self.capital = capital

    def load(self):
        found = False
        for path in (self.path, self.backup):
            if os.path.exists(path):
                found = True
                try:
                    return _read(path)
                except (OSError, ValueError):
                    continue
        if found:      # nikdy potichu neresetovať účet na 500 €
            raise StateError("Stav účtu je poškodený: %s. Nič som neprepísal." % self.path)
        return new_state(self.capital)

    def save(self, state):
        text = json.dumps(state, ensure_ascii=False, indent=1, allow_nan=False)
        if os.path.exists(self.path):
            try:
                _read(self.path)
                with open(self.path, encoding="utf-8") as f:
                    _write_atomic(self.backup, f.read())
            except (OSError, ValueError):
                pass      # poškodený súbor nesmie prepísať dobrú zálohu
        _write_atomic(self.path, text)

    def export_csv(self, trades):
        import io
        buf = io.StringIO()
        fields = ["id", "pair", "opened", "closed", "qty", "entry", "exit", "fees", "pnl", "reason"]
        writer = csv.DictWriter(buf, fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(trades)
        _write_atomic(self.csv_path, buf.getvalue())
