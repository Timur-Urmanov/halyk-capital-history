"""Р. Алиев и Т. Кулибаев до разрыва (шаг 87, проход 18): пять независимых частей одной гипотезы.

Данные ведутся в state/alliance.json; сами утверждения — в общем реестре (state/round87.json).
Подтверждение одной части не переносится на остальные: у каждой свой вывод, своя ранняя дата и свой решающий документ.
"""
import research_state as RSN

PARTS = ("K1", "K2", "K3", "K4", "K5")
CLASSES = {"DOC": "документ", "D1": "слова самого участника", "D2": "названный осведомлённый источник", "D3": "оценка дипломата", "D4": "пресса или обзор", "D5": "слух или памфлет без источника"}


def data(claims, register, sources):
    d = RSN.load("alliance"); src = {s["id"]: s for s in sources}
    assert [c["id"] for c in d["components"]] == list(PARTS) and d["hypothesis"] in {h["id"] for h in register}
    by = {}
    for c in claims: by.setdefault(c["source"], []).append(c)
    for e in d["evidence"]:
        assert e["class"] in CLASSES and e["component"] in PARTS + ("CON", "NONE"), e
        hit = [c["id"] for c in by.get(e["source"], []) if e["statement"] in (c["note"] or "")]
        assert len(hit) == 1, (e["source"], e["statement"][:80]); e["claim"] = hit[0]; e["document_date"] = src[e["source"]]["published"]
    for c in d["components"]: assert bool(c["source"]) == (c["earliest"] != "не установлено"), c["id"]
    for x in d["conflict"]: assert x["source"] in src and x["date"][:4] <= x["doc"][:4], x
    d["class_labels"] = CLASSES; d["sources"] = {k: dict(title=src[k]["title"], url=src[k]["url"], published=src[k]["published"]) for k in {e["source"] for e in d["evidence"]} | {x["source"] for x in d["conflict"]}}
    d["sources"] = dict(sorted(d["sources"].items()))
    return d


def report(d):
    q = lambda s: str(s or "—").replace("\n", " ").replace("|", "/"); S = d["sources"]; link = lambda k: f"[{q(S[k]['title'])}]({S[k]['url']})" if k else "—"
    r = ["# Р. Алиев и Т. Кулибаев до разрыва", "", f"Шаг {d['step']}, {d['date']}. Гипотеза `{d['hypothesis']}`. Сгенерировано из `code/history/state/alliance.json`.", "", "## Главное", ""] + [f"{i}. {x}" for i, x in enumerate(d["findings"], 1)]
    r += ["", "## Пять частей", "", "Каждая часть проверяется отдельно: подтверждение одной не переносится на остальные.", "", "| Часть | Вывод | Самая ранняя дата | Документ | Класс | Источник |", "|---|---|---|---|---|---|"]
    r += [f"| {c['id']}. {q(c['name'])} | {q(c['verdict'])} | {q(c['earliest'])} | {q(c['earliest_doc'])} | {q(c['cls'])} | {link(c['source'])} |" for c in d["components"]]
    for c in d["components"]: r += ["", f"### {c['id']}. {c['name']}", "", f"- **За:** {c['yes']}", f"- **Против:** {c['no']}", f"- **Что решит вопрос:** {c['need']}"]
    r += ["", "## Как развивался конфликт", "", "| Событие | Документ | Класс | Что | Источник |", "|---|---|---|---|---|"] + [f"| {x['date']} | {x['doc']} | {x['cls']} | {q(x['what'])} | {link(x['source'])} |" for x in d["conflict"]]
    r += ["", "## Фирмы Р. Алиева и покупатели акций Народного банка, 1998–2004", "", "| Покупатель | Что найдено |", "|---|---|"] + [f"| {q(x['buyer'])} | {q(x['result'])} |" for x in d["buyers"]]
    r += ["", "## Насколько независимы источники", ""] + [f"- {x}" for x in d["independence"]] + ["", "## Что не проверено", ""] + [f"- {x}" for x in d["not_checked"]]
    r += ["", "## Все свидетельства", "", "Классы: " + "; ".join(f"{k} — {v}" for k, v in d["class_labels"].items()) + ". CON — следы конфликта, NONE — фон.", "", "| Запись | Часть | Событие | Документ | Класс | Утверждение | Ограничение | Источник |", "|---|---|---|---|---|---|---|---|"]
    r += [f"| {e['claim']} | {e['component']} | {q(e['event_date'])} | {q(e['document_date'])} | {e['class']} | {q(e['statement'])} | {q(e['limits'])} | {link(e['source'])} |" for e in d["evidence"]]
    return "\n".join(r) + "\n"
