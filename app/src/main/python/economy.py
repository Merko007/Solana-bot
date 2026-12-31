"""Virtuálne peniaze sa zarábajú učením: štart 0 €, 5 € za prvú správnu odpoveď na otázku."""
import json
import os
import re
import time

from api import ApiError
from store import _write_atomic, new_state

PAY = 5.0
QUESTION = re.compile(r"^[a-z0-9]{1,4}:[a-z0-9]{1,12}$")


def ensure(bot, data_dir):
    """Raz prevedie účet na nové pravidlá. Pôvodný stav ostane odložený v súbore."""
    if bot.state.get("economy") == "quiz":
        return
    old = bot.state
    if old["trades"] or old["positions"]:
        _write_atomic(os.path.join(data_dir, "state-pred-testami.json"),
                      json.dumps(old, ensure_ascii=False))
    for name in ("history.csv", "panel.json"):          # staré grafy a čísla by začínali od 500 €
        try:
            os.replace(os.path.join(data_dir, name), os.path.join(data_dir, "stare-" + name))
        except OSError:
            pass
    fresh = new_state(0)
    fresh.update(economy="quiz", progress={"paid": [], "days": {}},
                 learn=dict(old.get("learn", {}), auto=False, since=0))
    bot.state = fresh
    bot.commit(lambda: None)


def answer(bot, question, ok):
    if not isinstance(question, str) or not QUESTION.match(question):
        raise ApiError("Neznáma otázka.")
    with bot.lock:
        old = bot.state.get("progress") or {"paid": [], "days": {}}
        paid, days = list(old["paid"]), dict(old["days"])
        reward = PAY if ok and question not in paid and len(paid) < 5000 else 0.0
        if ok:
            today = time.strftime("%Y-%m-%d", time.localtime(bot.clock()))
            days[today] = days.get(today, 0) + 1
            days = dict(sorted(days.items())[-400:])
        if reward:
            paid.append(question)
        bot.update_day()

        def mutate():
            s = bot.state
            s["progress"] = {"paid": paid, "days": days}
            s["cash"] += reward
            s["initial_capital"] += reward              # odmena nie je zisk z obchodovania
            s["day"]["start_equity"] += reward
        bot.commit(mutate)
        return {"type": "answer", "paid": reward, "progress": bot.state["progress"]}
