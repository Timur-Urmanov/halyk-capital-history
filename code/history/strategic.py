"""Был ли Народный банк заранее выбранной целью (шаг 93, проход 23): модели, граф сделок, цены, проверка условий.

Данные ведутся в state/strategic.json. Условия опровержения записаны до поиска в state/strategic_prereg.json и не меняются.
"""
import research_state as RSN

M = ("M1", "M2", "M3", "M4", "M5")
STRENGTH = ("документ", "слова участника", "расчёт", "косвенное", "предположение")


def data(claims, register, sources):
    d = RSN.load("strategic"); C = {c["id"]: c for c in claims}; S = {s["id"]: s for s in sources}; ids = {h["id"] for h in register}
    assert set(d["hypotheses"]) <= ids
    N = [n["id"] for n in d["nodes"]]; assert len(N) == len(set(N))
    for n in d["nodes"]: assert n["refs"] and all(r in C for r in n["refs"]), n
    for e in d["edges"]: assert e["from"] in N and e["to"] in N and e["strength"] in STRENGTH, e
    for x in d["matrix"]: assert (x["ref"] in C or x["ref"] in S) and all(x[m] in "+0-" for m in M), x
    for x in d["early_trace"] + d["genealogy"]: k = x.get("source", x.get("source_key")); assert not k or k in S, k
    d["score"] = {m: {k: sum(x[m] == k for x in d["matrix"]) for k in "+-"} for m in M}
    d["score_without_links"] = {m: {k: sum(x[m] == k for x in d["matrix"] if not x["needs_link"] and x["cls"] not in ("D4", "D5")) for k in "+-"} for m in M}
    for x in d["deals"]:
        assert all(r in C for r in x["refs"]), x
        for k in ("nsbu", "ifrs"):
            b = x["book_" + k][0] / x["book_" + k][1]; x["book_" + k + "_per_share"] = round(b, 2); x["pb_" + k] = round(x["price"] / b, 2) if x["price"] else None
        x["amount_mln_kzt"] = round(x["shares_mln"] * x["price"], 1) if x["price"] else None
    for x in d["dilution"]:
        for k in ("before", "after"): x[k + "_pct"] = round(100 * x[k][0] / x[k][1], 2)
        x["rights_cost_mln_kzt"] = round(x["rights_mln"] * x["price"], 1)
    ref = {x["ref"] for x in d["matrix"]} | {x.get("source") or x.get("source_key") for x in d["early_trace"] + d["genealogy"]}
    d["sources"] = {k: dict(title=S[k]["title"], url=S[k]["url"], published=S[k]["published"]) for k in sorted(k for k in ref if k in S)}
    return d


def mermaid(d):
    sh = {"государство": ("[[", "]]"), "сделка": ("[", "]"), "деньги": ("([", "])")}; ar = {"документ": "-->", "слова участника": "-->", "расчёт": "-.->", "косвенное": "-.->", "предположение": "-.->"}
    r = ["```mermaid", "flowchart TD"]
    for n in d["nodes"]: a, b = sh[n["kind"]]; r.append(f'  {n["id"]}{a}"{n["date"]}: {n["label"]}"{b}' + {"необходимо": ":::need", "важно": ":::key", "": ""}[n["critical"]])
    r += [f'  {e["from"]} {ar[e["strength"]]}|"{e["type"]}, {e["strength"]}"| {e["to"]}' for e in d["edges"]]
    return r + ["  classDef need stroke:#c0392b,stroke-width:3px", "  classDef key stroke:#d68910,stroke-width:3px", "```"]


def report(d):
    q = lambda s: str(s if s not in (None, "") else "—").replace("\n", " ").replace("|", "/"); S = d["sources"]
    link = lambda k: f"[{q(S[k]['title'])}]({S[k]['url']})" if k in S else q(k)
    num = lambda x, n=2: "неизвестна" if x is None else f"{x:.{n}f}".replace(".", ",")
    tb = lambda head, rows: ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(q(c) for c in r) + " |" for r in rows]
    r = ["# Был ли Народный банк заранее выбранной целью", "", f"Шаг {d['step']}, {d['date']}. Гипотезы: {', '.join('`' + h + '`' for h in d['hypotheses'])}. Сгенерировано из `code/history/state/strategic.json`. Условия опровержения записаны до поиска: `{d['prereg']}`.", "",
         "## Вопрос", "", d["question"], "", "## Ответ", "", d["answer"], "", "## Главное", ""] + [f"{i}. {x}" for i, x in enumerate(d["findings"], 1)]
    r += ["", "## Что значит «заранее»: четыре проверки", ""] + tb(["Когда могла появиться цель", "Вывод", "Почему"], [[x["when"], x["verdict"], x["why"]] for x in d["versions"]])
    r += ["", f"Контроль — {d['definitions']['control']}. Группа — {d['definitions']['group']}.", "", "## Самые ранние следы", ""] + tb(["Вид", "Дата", "Что", "Источник"], [[x["kind"], x["date"], x["what"], link(x["source"])] for x in d["early_trace"]])
    r += ["", "## Модели", ""] + tb(["Модель", "Вывод", "Почему"], [[f"{x['id']}. {x['name']}", x["verdict"], x["why"]] for x in d["models"]])
    r += ["", "### Что изменено в условиях после первых находок", ""] + [f"- {x}" for x in d["amendments"]]
    r += ["", "### Проверка записанных условий опровержения", ""] + tb(["Модель", "Условие", "Итог", "Почему"], [[x["model"], x["condition"], x["status"], x["why"]] for x in d["falsifiers"]])
    r += ["", "## Граф зависимостей", "", "Двойная рамка — решение государства. Сплошная стрелка — документ или слова участника, пунктир — расчёт, косвенное свидетельство или предположение. Красная рамка — решение, без которого один частный владелец не мог получить или законно держать больше половины голосов. Оранжевая — событие, без которого это было бы труднее или пошло бы иначе.", ""] + mermaid(d)
    r += [""] + tb(["От", "К", "Связь", "Сила", "Основание"], [[e["from"], e["to"], e["type"], e["strength"], e["basis"]] for e in d["edges"]])
    r += ["", "### Обозначения узлов", ""] + tb(["Узел", "Дата", "Событие", "Записи", "Необходимость"], [[n["id"], n["date"], n["label"], ", ".join(n["refs"]), n["necessary"]] for n in d["nodes"]])
    r += ["", "### Без чего контроль был бы невозможен или труднее", ""] + tb(["Условие", "Что было бы без него", "Уровень", "Влияние покупателя"], [[x["condition"], x["without_it"], x["level"], x["known_influence_of_buyer"]] for x in d["conditions"]])
    r += ["", "## От результата к началу: каждая сделка", ""] + tb(["Сделка", "Покупатель", "Имела смысл сама по себе?", "Что дала", "Приблизила к контролю?", "Была ли замена", "Понятна только как часть плана?", "Что зависело от неё"], [[x[k] for k in ("deal", "buyer", "own_sense", "created", "closer", "alternative", "only_in_strategy", "later")] for x in d["operations"]])
    r += ["", "## Цена сделок к балансовой стоимости акции", "", "Баланс — последний отчёт, опубликованный до сделки. Исключение — июль 1998 года: взят капитал на 01.07.1998, опубликованный 17.09.1999; покупатель этой цифры тогда не знал. Делитель — все оплаченные акции, с 2002 года вместе с привилегированными. Расчёт воспроизводится модулем `strategic.py`.", ""] + tb(["Дата", "Покупатель", "Акций, млн", "Цена, ₸", "Сумма, млн ₸", "Цена к балансу, казахстанский учёт", "Цена к балансу, МСФО", "Связь покупателя с Т. Кулибаевым", "Записи"], [[x["date"], x["buyer"], num(x["shares_mln"]), num(x["price"]), num(x["amount_mln_kzt"], 1), num(x["pb_nsbu"]), num(x["pb_ifrs"]), x["kulibayev_link"], ", ".join(x["refs"])] for x in d["deals"]])
    r += ["", "### Что меняло участие в эмиссии", ""] + tb(["Эмиссия", "Держатель", "Доля до", "Доля после", "Право на новые акции, млн", "Стоимость права, млн ₸"], [[x["issue"], x["holder"], num(x["before_pct"]) + "%", num(x["after_pct"]) + "%", num(x["rights_mln"]), num(x["rights_cost_mln_kzt"], 1)] for x in d["dilution"]])
    r += ["", "Доля после пятой эмиссии взята на 01.01.2002, ближайший полный реестр.", "", "### Проверка гипотезы о непропорциональных издержках", ""] + tb(["Проверка", "Итог"], [[x["test"], x["result"]] for x in d["priority"]])
    r += ["", "## Чем был ценен банк: что можно было знать тогда", ""] + tb(["Дата", "Показатель", "Значения", "Знали тогда?", "Когда опубликовано", "Источник"], [[x["date"], x["indicator"], "; ".join(f"{k}: {v}" for k, v in x["values"].items()), x["known_then"], x["available"], x["source"]] for x in d["valuation"]])
    r += ["", "## Решения государства, 1993–2004", ""] + tb(["Дата", "Решение", "Что изменилось", "Причина", "Источник"], [[x["date"], x["decision"], x["changed"], x["reason_in_document"], x["source"]] for x in d["decisions"]])
    r += ["", "## Другие банки", ""] + tb(["Банк", "Когда", "Пакет", "Цена", "Покупатель", "Круг Т. Кулибаева", "Мог ли заменить", "Записи"], [[b["bank"], b["when"], b["stake"], b["price"], b["buyer"], b["tk_group"], b["substitute"], ", ".join(b["claims"])] for b in d["banks"]])
    r += ["", "## Что было бы иначе", ""]
    for x in d["counterfactual"]: r += [f"**{x['q']}** {x['a']}", ""]
    r += ["## Откуда взялось утверждение «контроль с 1999 года»", ""] + tb(["Дата", "Что сказано", "Источник"], [[x["date"], x["says"], link(x["source_key"])] for x in d["genealogy"]])
    r += ["", "## Свидетельства и модели", "", "Плюс — свидетельство вероятнее при этой модели, минус — менее вероятно, ноль — не различает. Счёт знаков не является вероятностью: строки неравны по весу и частично зависимы.", ""]
    r += tb(["Запись", "Дата", "Свидетельство", *M, "Почему"], [[x["ref"] + (" (условно)" if x["needs_link"] else ""), x["date"], x["statement"], *[x[m] for m in M], x["why"]] for x in d["matrix"]])
    r += ["", "«Условно» — строка работает, только если ранние покупатели, их преемники, АТФБанк или «АЛМЕКС» связаны с Т. Кулибаевым на дату события.", ""] + tb(["Счёт", *M], [["все строки", *[f"+{d['score'][m]['+']} / −{d['score'][m]['-']}" for m in M]], ["без условных строк, прессы и слухов (D4–D5)", *[f"+{d['score_without_links'][m]['+']} / −{d['score_without_links'][m]['-']}" for m in M]]])
    r += ["", "### По периодам", ""] + tb(["Период", "Что лучше объясняет", "Почему"], [[x["period"], x["best"], x["why"]] for x in d["periods"]])
    r += ["", "### Доводы, которые модели не различают", ""] + [f"- {x}" for x in d["nondiscriminating"]] + ["", "## Слабые места разбора", ""] + [f"- {x}" for x in d["biases"]] + ["", "## Какие документы решат вопрос", ""] + tb(["Документ", "Где", "Что решит"], [[x["document"], x["where"], x["resolves"]] for x in d["decisive"]])
    r += ["", "## Что не проверено", ""] + [f"- {x}" for x in d["not_checked"]]
    return "\n".join(r) + "\n"
