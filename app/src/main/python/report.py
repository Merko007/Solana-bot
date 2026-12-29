"""Výpis uzavretých obchodov ako podklad k dani. Obchody v aplikácii sú simulované."""


def number(value, places=2):
    return ("%.*f" % (places, value)).replace(".", ",")


def build(trades, year):
    rows = [t for t in trades if str(t.get("closed", "")).startswith("%d-" % year)]
    out = ["DEMO – SIMULOVANÉ OBCHODY. Nejde o skutočné príjmy ani výdavky a nepatria do daňového priznania.",
           "Rok;%d" % year, "",
           "Kúpené;Predané;Minca;Množstvo;Nákupná cena €;Predajná cena €;Príjem €;Výdavok vrátane poplatkov €;"
           "Z toho poplatky €;Zisk alebo strata €"]
    income = cost = fees = 0.0
    for t in rows:
        got, paid = t["qty"] * t["exit"], t["qty"] * t["entry"] + t["fees"]
        income, cost, fees = income + got, cost + paid, fees + t["fees"]
        name = str(t["pair"]).replace(";", " ").lstrip("=+-@\t\r ")      # žiadne vzorce v tabuľke
        out.append(";".join([t["opened"], t["closed"], name, number(t["qty"], 6), number(t["entry"], 10),
                             number(t["exit"], 10), number(got), number(paid), number(t["fees"]),
                             number(got - paid)]))
    out += ["", "Počet obchodov;%d" % len(rows), "Príjmy spolu €;%s" % number(income),
            "Výdavky spolu €;%s" % number(cost), "Z toho poplatky €;%s" % number(fees),
            "Rozdiel €;%s" % number(income - cost)]
    return "\ufeff" + "\r\n".join(out) + "\r\n"
