"""Депеши США и письма Stratfor, опубликованные WikiLeaks (шаг 86, проход 17).

Данные ведутся в state/wikileaks.json: документы, свидетельства, денежная хронология, участники, рёбра связей, желаемые документы, покрытие.
Утверждения лежат в общем реестре (state/round86.json); здесь — классы свидетельств D1–D5 и сведения о чтении архива.
Гриф депеши достоверность не повышает; несколько депеш со слов одного собеседника — один источник.
"""
import re
import research_state as RSN

CLASSES = {"D1": "слова участника события", "D2": "названный осведомлённый источник", "D3": "оценка автора депеши", "D4": "пересказ открытых источников", "D5": "слух или источник не установлен", "DOC": "документ, а не депеша"}
RELATIONS = ("подтверждает", "ослабляет", "противоречит", "новое", "указатель")


def before(c):
    """Текст записи до правок, сохранённых в её истории."""
    t = c["note"] or ""
    for x in reversed(c.get("corrections", [])):
        if x["field"] == "note" and x["old"] and x["new"]: t = t.replace(x["new"], x["old"], 1)
    return t


def data(claims, register):
    d = RSN.load("wikileaks"); docs = {x["key"]: x for x in d["documents"]}; ids = {h["id"] for h in register}
    assert len(docs) == len(d["documents"]), "дубли документов"
    for x in docs.values():
        assert x["url"].startswith("https://") and x["read"] in ("полностью", "частично") and x["date"], x["key"]
    for e in d["evidence"]:
        assert e["class"] in CLASSES and e["relation"] in RELATIONS and e["source"] in docs and e["statement"], e
        assert set(e["hypotheses"]) <= ids, e
        assert not e["event_date"] or e["event_date"][:4] <= docs[e["source"]]["date"][:4], e
    note = {}
    for c in claims: note.setdefault(c["source"], []).append(c)
    known = {c["id"]: c["source"] for c in claims}
    for e in d["evidence"]:  # каждое свидетельство есть в общем реестре утверждений
        if e.get("claim"): assert known[e["claim"]] == e["source"], e; continue
        hit = [c["id"] for c in note.get(e["source"], []) if e["statement"] in (c["note"] or "")]
        if not hit:   # запись позже исправлена: ищем по прежнему тексту, показываем нынешний
            hit = [c["id"] for c in note.get(e["source"], []) if e["statement"] in before(c)]
            if hit: e["statement"] = re.sub(r"^\[\w+\] ", "", next(c["note"] for c in claims if c["id"] == hit[0])).split(" Ограничение:")[0].strip()
        assert hit, (e["source"], e["statement"][:80]); e["claim"] = hit[0]
    for e in d["edges"] + d["actors"]: assert e["source"] in docs, e
    d["class_labels"] = CLASSES; d["counts"] = {k: sum(e["class"] == k for e in d["evidence"]) for k in CLASSES}
    return d


def report(d):
    q = lambda s: str(s or "—").replace("\n", " ").replace("|", "/"); D = {x["key"]: x for x in d["documents"]}
    r = ["# WikiLeaks: депеши США и письма Stratfor", "", f"Шаг {d['step']}, {d['date']}. Сгенерировано из `code/history/state/wikileaks.json`; сами утверждения — в общем реестре.", "", "## Главное", ""]
    r += [f"{i}. {x}" for i, x in enumerate(d["findings"], 1)]
    r += ["", "## Как читать", "", "Депеша — это запись разговора или оценка дипломата, а не финансовый документ. Гриф достоверность не повышает.", "", "| Класс | Что это | Свидетельств |", "|---|---|---|"]
    r += [f"| {k} | {v} | {d['counts'][k]} |" for k, v in d["class_labels"].items()]
    r += ["", "## Что архив говорит о девяти покупках акций банка", "", "| Покупка | Что есть в архиве | Записи |", "|---|---|---|"] + [f"| {q(x['deal'])} | {q(x['says'])} | {', '.join(x['claims']) or '—'} |" for x in d["nine_deals"]]
    r += ["", "## Денежная хронология", "", "Дата события и дата документа приведены отдельно.", "", "| Событие | Документ | Что | Сумма | Класс | Источник |", "|---|---|---|---|---|---|"]
    r += [f"| {q(e['event_date'])} | {D[e['source']]['date']} | {q(e['statement'])} | {q(e['amount'])} | {e['class']} | [{D[e['source']]['id']}]({D[e['source']]['url']}), {q(e['paragraph'])} |" for e in sorted((e for e in d["evidence"] if e["amount"]), key=lambda e: (e["event_date"] or "9", e["source"]))]
    r += ["", "## Все свидетельства", "", "| Запись | Событие | Утверждение | Цитата | Чьи слова | Класс | Что меняет | Гипотезы | Источник |", "|---|---|---|---|---|---|---|---|---|"]
    r += [f"| {e['claim']} | {q(e['event_date'])} | {q(e['statement'])} | {q(e['quote'])} | {q(e['speaker'])} | {e['class']} | {e['relation']} | {', '.join(e['hypotheses']) or '—'} | [{D[e['source']]['id']}]({D[e['source']]['url']}), {q(e['paragraph'])} |" for e in d["evidence"]]
    r += ["", "## Участники, которых не было в реестре", "", "Упоминание в депеше не означает участия в покупке банка.", "", "| Кто | Роль | Почему важно | Источник |", "|---|---|---|---|"] + [f"| {q(a['name'])} | {q(a['role'])} | {q(a['why'])} | {D[a['source']]['id']} |" for a in d["actors"]]
    r += ["", "## Рёбра связей", "", "| Откуда | Куда | Связь | Дата | Класс | Источник |", "|---|---|---|---|---|---|"] + [f"| {q(a['from'])} | {q(a['to'])} | {q(a['type'])} | {q(a['date'])} | {a['class']} | {D[a['source']]['id']} |" for a in d["edges"]]
    r += ["", "## Какие документы запросить", "", "| Документ | Где | Зачем |", "|---|---|---|"] + [f"| {q(a['document'])} | {q(a['where'])} | {q(a['why'])} |" for a in d["wanted"]]
    c = d["coverage"]
    r += ["", "## Покрытие архива", ""] + [f"- {x}" for x in c["summary"]] + ["", "| Запрос | Где | Найдено | Прочитано |", "|---|---|---|---|"] + [f"| {q(x['query'])} | {q(x['where'])} | {q(x['hits'])} | {q(x['read'])} |" for x in c["queries"]]
    r += ["", "## Документы", "", "| Документ | Дата | Откуда | Гриф | Чтение | Абзацы | Ссылается на | Адреса |", "|---|---|---|---|---|---|---|---|"]
    r += [f"| {x['id']}: {q(x['title'])} | {x['date']} | {q(x['origin'])} | {q(x['classification'])} | {x['read']} | {q(x['locator'])} | {q(x['refs'])} | [основной]({x['url']}){', [зеркало](' + x['alt_url'] + ')' if x.get('alt_url') else ''} |" for x in d["documents"]]
    return "\n".join(r) + "\n"
