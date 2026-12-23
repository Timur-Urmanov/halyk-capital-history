"""Совместная доля «Дельты», «Азия-Инвест» и «Алмэкса» в Народном банке, 1998–2004 (шаг 94).

Доли считаются из числа акций. Общий владелец трёх фирм — допущение, а не факт: рядом с расчётом приведено, что документы говорят о каждой фирме.
Данные ведутся в state/joint_share.json.
"""
from itertools import combinations
import research_state as RSN

FIRMS = ("delta", "asia", "almex")
NAMES = {"delta": "«Дельта»", "asia": "«Азия-Инвест»", "almex": "«Алмэкс»"}


def shown(v):
    """Два знака; пакет чуть меньше четверти или половины не должен после округления выглядеть как порог."""
    r = round(v, 2)
    return round(r - 0.01, 2) if any(v < b <= r for b in (25, 50)) else r


def data(claims, register):
    d = RSN.load("joint_share"); C = {c["id"] for c in claims}
    assert d["hypothesis"] in {h["id"] for h in register}
    for x in d["register"] + d["links"]: assert x["refs"] and set(x["refs"]) <= C, x
    for x in d["register"]:
        if x.get("percent"): p = x["percent"]
        else: p = {f: 100 * x["shares"][f] / x["total"] for f in FIRMS}
        x["pct"] = {f: shown(p[f]) for f in FIRMS}
        x["combos"] = {"+".join(c): shown(sum(p[f] for f in c)) for n in (2, 3) for c in combinations(FIRMS, n)}
        x["all"] = x["combos"]["delta+asia+almex"]; x["majority"] = [k for k, v in {**x["pct"], **x["combos"]}.items() if v > 50]
    return d


def report(d):
    q = lambda s: str(s if s not in (None, "") else "—").replace("\n", " ").replace("|", "/"); num = lambda x: f"{x:.2f}".replace(".", ",") + "%"
    tb = lambda head, rows: ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(q(c) for c in r) + " |" for r in rows]
    R = d["register"]
    r = ["# Совместная доля «Дельты», «Азия-Инвест» и «Алмэкса»", "", f"Шаг {d['step']}, {d['date']}. Гипотеза `{d['hypothesis']}`. Сгенерировано из `code/history/state/joint_share.json`.", "", "## Коротко", ""] + [f"{i}. {x}" for i, x in enumerate(d["findings"], 1)]
    r += ["", "## Доли по датам", "", "Доля простых (голосующих) акций. Сумма — арифметика; общим пакетом она становится, только если владелец один.", ""]
    r += tb(["Дата", "«Дельта»", "«Азия-Инвест»", "«Алмэкс»", "Все три", "Записи", "Примечание"], [[x["date"], *[num(x["pct"][f]) for f in FIRMS], num(x["all"]), ", ".join(x["refs"]), x["note"]] for x in R])
    r += ["", "## Кому нужно было принадлежать, чтобы набралось больше половины голосов", ""]
    r += tb(["Дата", "Только «Алмэкс»", "«Алмэкс» и «Дельта»", "«Алмэкс» и «Азия-Инвест»", "Все три"], [[x["date"], *[("**" + num(v) + "**" if v > 50 else num(v)) for v in (x["pct"]["almex"], x["combos"]["delta+almex"], x["combos"]["asia+almex"], x["all"])]] for x in R])
    r += ["", "Жирным выделено больше 50%.", "", "## Что известно о владельце каждой фирмы", ""] + tb(["Фирма", "Дата", "Что есть", "Сила", "Записи"], [[NAMES[x["firm"]], x["date"], x["what"], x["strength"], ", ".join(x["refs"])] for x in d["links"]])
    r += ["", "## Что изменится, если владелец был один", ""] + tb(["Вопрос", "Сейчас в исследовании", "При общем владельце"], [[x["q"], x["now"], x["then"]] for x in d["effects"]])
    r += ["", "## Что говорит против или ослабляет", ""] + [f"- {x}" for x in d["against"]] + ["", "## Что решит вопрос", ""] + [f"- {x}" for x in d["decisive"]] + ["", "## Ограничения", ""] + [f"- {x}" for x in d["limits"]]
    return "\n".join(r) + "\n"
