"""Nastavenia z panela. Ukladajú sa do data/settings.json, takže prežijú aktualizáciu."""
import json
import math
import os

from api import ApiError
from store import _write_atomic

# pole na paneli: (najmenej, najviac, názov)
FIELDS = {"size": (1, 100, "Suma na mincu"), "risk": (0.1, 20, "Riziko na obchod"),
          "daily": (1, 100, "Denný limit straty"), "target": (5, 500, "Cieľ"),
          "trail": (1, 50, "Predaj pri poklese"), "lock": (0.5, 50, "Po zisku 1 pri poklese"),
          "max": (1, 20, "Najviac pozícií")}


def clean(values):
    out = {}
    for key, (low, high, label) in FIELDS.items():
        try:
            value = float(str(values[key]).replace(",", ".").replace("%", "").strip())
        except (KeyError, ValueError):
            raise ApiError("%s: zadaj číslo." % label)
        if not math.isfinite(value) or not low <= value <= high:
            raise ApiError("%s: povolené je %g až %g." % (label, low, high))
        out[key] = value
    out["max"] = int(out["max"])
    return out


def apply(cfg, v):
    trail = v["trail"] / 100
    cfg.update(max_position_fraction=v["size"] / 100, risk_per_trade=v["risk"] / 100,
               daily_loss_limit=v["daily"] / 100, trailing_stop=trail, stop_min=trail,
               stop_max=trail, reward_risk=v["target"] / 100 / trail,
               lock_trail=v["lock"] / 100, max_positions=v["max"])


def current(cfg):
    return {"size": round(cfg["max_position_fraction"] * 100, 2),
            "risk": round(cfg["risk_per_trade"] * 100, 2),
            "daily": round(cfg["daily_loss_limit"] * 100, 2),
            "target": round(cfg["reward_risk"] * cfg["stop_min"] * 100, 2),
            "trail": round(cfg["trailing_stop"] * 100, 2),
            "lock": round(cfg["lock_trail"] * 100, 2), "max": cfg["max_positions"]}


def load(cfg, data_dir):
    try:
        with open(os.path.join(data_dir, "settings.json"), encoding="utf-8") as f:
            apply(cfg, clean(json.load(f)))
    except FileNotFoundError:
        pass
    except (OSError, ValueError, TypeError, ApiError) as e:
        print("Uložené nastavenia sa nepodarilo načítať, platí config.json:", e)


def save(bot, data_dir, values):
    v = clean(values)
    with bot.lock:
        _write_atomic(os.path.join(data_dir, "settings.json"), json.dumps(v))
        apply(bot.cfg, v)
        # vyšší limit zruší dnešné zastavenie, ak strata ešte nedosahuje nový limit
        bot.commit(lambda: bot.state["day"].update(halted=False))
        bot.commit(bot.update_day)
    return {"type": "settings", "message": "Uložené. Nový cieľ a stop platia pre ďalšie nákupy."}
