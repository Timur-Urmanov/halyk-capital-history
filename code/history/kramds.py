"""КРАМДС (шаг 97): происхождение, движение и перераспределение капитала. Данные — state/kramds.json, условия опровержения — state/kramds_prereg.json (записаны до получения результатов поиска, не меняются).

Убыток банка, выгода заёмщика и рост цены актива — разные величины: они стоят в разных таблицах и не складываются.
"""
import json

import research_state as RSN

MODELS = ("M1", "M2", "M3", "M4", "M5")
MARKS = ("документ", "слова источника", "не показано", "неизвестно")
REGISTERS = ("assets", "loans", "portfolio", "rates", "collateral", "buildings", "claims_transfers", "recoveries", "creditors", "contracts", "debts", "support", "bank_comparison", "norms",
             "careers", "overlaps", "liquidation", "requests", "bibliography", "source_families", "orientation", "investments", "surviving", "debtors")
COST = ("потеря", "выгода", "стоимость актива", "нельзя посчитать")


def real_burden(inflation_pct):
    """Какая доля покупательной способности долга теряется за срок без процентов (расчёт)."""
    return 1 - 1 / (1 + inflation_pct / 100)


def saved_interest(principal, market_pct, paid_pct, years):
    """Выгода от ставки ниже рыночной: простые проценты, без дисконтирования."""
    return principal * (market_pct - paid_pct) / 100 * years


def data(claims, register):
    d = RSN.load("kramds"); d["prereg"] = RSN.load("kramds_prereg"); C = {c["id"]: c for c in claims}; H = {h["id"]: h for h in register}
    assert [m["id"] for m in d["prereg"]["models"]] == list(MODELS) == [m["id"] for m in d["models"]]
    assert set(d["prereg"]["hypotheses"]) == set(d["hypotheses"]) <= set(H)
    S = d["sources"]
    for r in REGISTERS:
        for x in d["registers"][r]:
            for k in str(x.get("source_key") or "").replace(",", " ").split(): assert k in S, (r, k)
    for ch in d["chains"]:
        for l in ch["links"]: assert l["mark"] in MARKS and (l["mark"] in ("не показано", "неизвестно") or l["source_key"] in S), (ch["id"], l)
    for x in d["chronology"]: assert x[2] in S, x
    for m in d["models"]: assert m["for"] and m["against"] and m["gaps"] and m["refutation"], m["id"]
    for x in d["money"]: assert x["kind"] in COST and all(k in S for k in str(x["source_key"] or "").split()), x
    d["statuses"] = {i: H[i]["status"] for i in d["hypotheses"]}
    return d


q = lambda s: str(s if s not in (None, "") else "—").replace("\n", " ").replace("|", "/")
tb = lambda head, rows: ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(q(c) for c in r) + " |" for r in rows]


def lk(d, k):
    out = []
    for x in str(k or "").replace(",", " ").split():
        s = d["sources"][x]; t = f"{s['title'][:90].rstrip()}{'…' if len(s['title']) > 90 else ''}, {s['published']}"
        out.append(f"[{q(t)}]({s['url'].replace(' ', '%20')})" + (" (только выдержка поиска)" if s["read"] == "SNIP" else ""))
    return "; ".join(out) or "—"


def head(d, title): return [f"# {title}", "", f"Шаг {d['step']}, {d['date']}. Сгенерировано из `code/history/state/kramds.json`.", ""]


def report(d):
    r = head(d, "КРАМДС: куда делась стоимость") + d["answer"] + ["", "![Движение активов и долгов КРАМДС](../../docs/history/kramds.svg)", "", "## Что показано, а что нет", ""]
    r += tb(["Вопрос", "Ответ", "Насколько надёжно"], [[x["q"], x["a"], x["sure"]] for x in d["summary"]])
    r += ["", "## Хронология", ""] + tb(["Дата", "Событие", "Источник"], [[a, b, lk(d, k)] for a, b, k in d["chronology"]])
    r += ["", "## Цепочки движения денег и активов", "", "Звено со словом «неизвестно» не заполняем догадкой.", ""]
    for ch in d["chains"]:
        r += [f"### {ch['name']}", ""] + tb(["Звено", "Что известно", "Чем показано", "Источник"], [[l["step"], l["value"], l["mark"], lk(d, l["source_key"])] for l in ch["links"]]) + ["", ch["verdict"], ""]
    r += ["## Потери и выгоды", "", "Это разные величины. Их нельзя складывать: одна и та же сумма может стоять в нескольких строках.", ""] + tb(["Что", "Чьё", "Сумма", "Вид", "Оговорка", "Источник"], [[x["what"], x["who"], x["amount"], x["kind"], x["note"], lk(d, x["source_key"])] for x in d["money"]])
    r += ["", "## Пять моделей", "", "Условия опровержения записаны до получения результатов поиска."]
    P = {m["id"]: m for m in d["prereg"]["models"]}
    for m in d["models"]:
        r += ["", f"### {m['id']}. {P[m['id']]['name']}: {m['verdict']}", "", "**За:**", ""] + [f"- {x}" for x in m["for"]] + ["", "**Против:**", ""] + [f"- {x}" for x in m["against"]]
        r += ["", f"**Пробелы:** {m['gaps']}", "", f"**Опровергнет:** {P[m['id']]['refuted_by']}. {m['refutation']}"]
    r += ["", "## Гипотезы", ""] + tb(["Гипотеза", "Статус"], [[i, d["statuses"][i]] for i in d["hypotheses"]])
    r += ["", "## Проверка исходных ориентиров", ""] + tb(["Утверждение", "Вердикт", "Пояснение", "Источник"], [[x["claim"], x["verdict"], x["detail"], lk(d, x.get("source_key"))] for x in d["registers"]["orientation"]])
    r += ["", "## Другие таблицы", "", "- [Заводы, договоры и долги](KRAMDS_ASSETS.md)", "- [Кредиты, залоги, взыскание, методика](KRAMDS_CREDITS.md)", "- [Люди](KRAMDS_PEOPLE.md)", "- [Нормы и сравнение банков](KRAMDS_REGULATION.md)", "- [Запросы, архивы, чего не нашли](KRAMDS_REQUESTS.md)", "- [Граф с выбором даты](../../docs/history/kramds.html)"]
    return "\n".join(r) + "\n"


def table(d, name, cols, src=True):
    return tb([c[1] for c in cols] + (["Источник"] if src else []), [[x.get(c[0]) for c in cols] + ([lk(d, x.get("source_key"))] if src else []) for x in d["registers"][name]])


def report_assets(d):
    r = head(d, "КРАМДС: заводы, договоры и долги") + d["notes"]["assets"] + ["", "## Предприятия", ""]
    r += table(d, "assets", [("enterprise", "Предприятие"), ("holding", "Холдинг КРАМДС"), ("manager", "Следующий управляющий"), ("terms", "Условия"), ("old_debts", "Старые долги"), ("next_owner", "Следующий собственник")])
    r += ["", "## Договоры управления", ""] + table(d, "contracts", [("contract", "Договор"), ("date", "Дата"), ("parties", "Стороны"), ("fee", "Плата"), ("investments", "Вложения"), ("old_debts", "Старые долги"), ("performance", "Исполнение")])
    r += ["", "## Долги предприятий", ""] + table(d, "debts", [("debtor", "Должник"), ("amount", "Сумма"), ("as_of", "На дату"), ("creditor", "Кредитор"), ("who_undertook", "Кто взялся платить"), ("outcome", "Чем кончилось"), ("limits", "Оговорка")])
    r += ["", "## Что стало с долгами 37 предприятий", ""] + table(d, "plants", [("enterprise", "Предприятие"), ("mark", "Долги"), ("detail", "Что известно")])
    r += ["", "## Сравнение с заводами вне КРАМДС", ""] + d["notes"]["control"] + [""] + tb(["Что случилось", "Заводы КРАМДС", "Другие заводы", "p, критерий Фишера"], [[x[k] for k in ("what", "kramds", "control", "p")] for x in d["registers"]["control_count"]])
    r += [""] + table(d, "control_group", [("enterprise", "Завод не из КРАМДС"), ("mark", "Долги"), ("detail", "Что известно")])
    r += ["", "## Что получила группа Trans World и партнёров", ""] + d["notes"]["group"] + [""] + table(d, "group_plants", [("enterprise", "Предприятие"), ("date", "Дата"), ("buyer", "Кто получил"), ("kramds", "Было в КРАМДС"), ("how", "Как"), ("output", "Что даёт")])
    return "\n".join(r) + "\n"


def report_credits(d):
    r = head(d, "КРАМДС-банк: кредиты, залоги, взыскание") + d["notes"]["credits"] + ["", "## Известные кредиты", ""]
    r += table(d, "loans", [("group", "Что это"), ("date", "Дата"), ("lender", "Кредитор"), ("borrower", "Заёмщик"), ("amount", "Сумма"), ("currency", "Валюта"), ("rate", "Ставка"), ("collateral", "Залог"), ("guarantor", "Гарант"), ("actual_use", "На что пошло"), ("claim_fate", "Судьба долга"), ("reliability", "Надёжность")])
    if d["registers"]["debtors"]: r += ["", "## Названные должники", ""] + table(d, "debtors", [("debtor", "Должник"), ("amount", "Сумма"), ("date", "Дата"), ("what", "Что известно"), ("limits", "Оговорка")])
    r += ["", "## Должники других банков, названные по имени", "", "Для сравнения: бывших заводов КРАМДС среди названных плохих должников не нашли.", ""] + table(d, "named_debtors", [("debtor", "Должник"), ("creditor", "Банк"), ("amount", "Сумма"), ("as_of", "Дата"), ("former_kramds", "Был в КРАМДС"), ("limits", "Оговорка")])
    r += ["", "## Качество портфеля", ""] + table(d, "portfolio", [("indicator", "Показатель"), ("value", "Значение"), ("denominator", "От чего считали"), ("valuation_date", "Дата оценки"), ("method", "Методика"), ("note", "Оговорка")])
    r += ["", "## Залоги и имущество", ""] + table(d, "collateral", [("asset", "Имущество"), ("value", "Стоимость"), ("fate", "Судьба")])
    r += ["", "## Здания банка", ""] + table(d, "buildings", [("building", "Здание"), ("city", "Город"), ("value", "Стоимость"), ("next_owner", "Следующий владелец"), ("date", "Дата"), ("basis", "Основание"), ("reliability", "Надёжность")])
    r += ["", "## Уступки и списания", ""] + table(d, "claims_transfers", [("transfer", "Что передано"), ("terms", "Условия"), ("status", "Статус")])
    r += ["", "## Взыскание", ""] + table(d, "recoveries", [("who", "Кто"), ("amount", "Сколько")])
    r += ["", "## Кредиторы банка", ""] + table(d, "creditors", [("creditor", "Кредитор"), ("claim", "Требование"), ("outcome", "Чем кончилось")])
    r += ["", "## Как считать выгоду заёмщика", ""] + tb(["Составляющая", "Как считать", "Каких данных не хватает"], [[x["part"], x["formula"], x["missing"]] for x in d["method"]["parts"]]) + [""] + d["method"]["notes"]
    r += ["", "### Пример расчёта", ""] + tb(["Условие", "Результат", "Оговорка"], [[x["case"], x["result"], x["note"]] for x in d["method"]["examples"]])
    r += ["", "## Ставки, цены и курс", ""] + table(d, "rates", [("date", "Дата"), ("indicator", "Показатель"), ("currency", "Валюта"), ("value", "Значение"), ("note", "Срок и ряд")])
    return "\n".join(r) + "\n"


def report_people(d):
    r = head(d, "КРАМДС: люди") + d["notes"]["people"] + ["", "## Карьеры", ""] + table(d, "careers", [("person", "Кто"), ("post", "Должность"), ("organisation", "Где"), ("from", "С"), ("to", "По"), ("note", "Примечание")])
    r += ["", "## Пересечения с другими структурами", ""] + table(d, "overlaps", [("person", "Кто"), ("org_a", "КРАМДС"), ("org_b", "Другая структура"), ("kind", "Вид связи"), ("second_sign", "Чем подтверждено, что это одно лицо"), ("evaluation", "Оценка")])
    return "\n".join(r) + "\n"


def report_regulation(d):
    r = head(d, "КРАМДС-банк и надзор") + d["notes"]["regulation"] + ["", "## Сравнение банков", ""]
    r += table(d, "bank_comparison", [("bank", "Банк"), ("origin", "Происхождение"), ("owner_1996", "Владелец в 1996 году"), ("assets_mln_tenge_1996_01_01", "Активы на 01.01.1996, млн ₸ (без поправок)"), ("bad_loans", "Плохие кредиты"), ("measure", "Мера"), ("help", "Помощь"), ("outcome", "Исход")])
    r += ["", "## Помощь государства", ""] + table(d, "support", [("date", "Дата"), ("giver", "Кто дал"), ("receiver", "Кому"), ("amount", "Сумма"), ("collateral", "Залог"), ("use", "На что пошло"), ("returned", "Вернули ли"), ("evidence", "Чем показано")])
    r += ["", "## Нормы, действовавшие на дату", ""] + table(d, "norms", [("topic", "Тема"), ("document", "Акт"), ("item", "Пункт"), ("valid_from", "С"), ("valid_to", "По"), ("text", "Содержание"), ("relevance", "Что значит для КРАМДС"), ("edition_note", "Редакция")])
    return "\n".join(r) + "\n"


def report_requests(d):
    r = head(d, "КРАМДС: запросы и пробелы") + ["## Куда писать", ""] + tb(["Адресат", "Что просить", "Реквизиты", "Зачем"], [[x.get(k) for k in ("addressee", "what", "details", "why")] for x in d["registers"]["requests"]])
    r += ["", "## Открыть вручную", ""] + tb(["Ссылка", "Что искать"], [[x["url"], x["what_to_look_for"]] for x in d["manual"]])
    r += ["", "## Чего не нашли", ""] + tb(["Что искали", "Где", "Итог"], [[x["query"], x["where"], x["reason"]] for x in d["not_found"]])
    r += ["", "## Кто у кого взял числа", ""] + tb(["Числа", "Первый источник", "Пересказы", "Независимых источников", "Примечание"], [[x.get(k) if not isinstance(x.get(k), list) else ", ".join(map(str, x[k])) for k in ("numbers", "origin", "copies", "independent_sources", "note")] for x in d["registers"]["source_families"]])
    r += ["", "## Литература", ""] + table(d, "bibliography", [("document", "Документ"), ("where", "Где"), ("access", "Доступ"), ("gives", "Что даёт")])
    return "\n".join(r) + "\n"


# --- граф с выбором года
def page(d):
    slim = dict(step=d["step"], date=d["date"], years=d["graph"]["years"], views=d["graph"]["views"], sources={k: dict(title=v["title"], url=v["url"], published=v["published"]) for k, v in d["sources"].items() if any(e["source"] == k for w in d["graph"]["views"] for e in w["edges"])})
    return (RSN.ST / "kramds_page.html").read_text(encoding="utf-8").replace("/*DATA*/null", json.dumps(slim, ensure_ascii=False).replace("</", "<\\/"))


def visible(e, year):
    """Связь видна в году: известен срок — весь срок; известен один край — только этот год; open — событие, последствие которого сохраняется."""
    a, b = (int(x[:4]) if x else None for x in (e["from_date"], e["to_date"]))
    if e.get("open"): return a <= year and (b is None or year <= b)
    if a and b: return a <= year <= b
    return year == (a or b)


# --- инфографика: деньги банка и заводы — две отдельные истории, связь между ними не показана
def wrap(s, n):
    out = [""]
    for w in s.split():
        if len(out[-1]) + len(w) + 1 > n and out[-1]: out.append(w)
        else: out[-1] = (out[-1] + " " + w).strip()
    return out


def infographic(d):
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;")
    W, H, o = 1240, 940, []
    def text(x, y, s, size=15, weight=400, fill="#142b35", n=99, gap=1.32, anchor="start"):
        for i, l in enumerate(wrap(s, n)): o.append(f'<text x="{x}" y="{y + i * size * gap:.0f}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{esc(l)}</text>')
        return y + len(wrap(s, n)) * size * gap
    def box(x, y, w, h, fill="#fff", stroke="#c9d3cf", dash=""): o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.5"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
    def card(x, y, w, h, title, body, fill="#fff", stroke="#c9d3cf", n=34, dash=""):
        box(x, y, w, h, fill, stroke, dash); b = text(x + 16, y + 28, title, 17, 700, n=n - 3); text(x + 16, b + 2, body, 14.5, 400, "#33484f", n=n)
    def arrow(x1, y1, x2, y2, dash=False, color="#5d7077"): o.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{color}" stroke-width="2.5" fill="none" marker-end="url(#a)"' + (' stroke-dasharray="7 6"' if dash else "") + "/>")
    f = d["figure"]; K = 100  # пикселей на миллиард тенге
    text(40, 48, "КРАМДС: куда ушли деньги банка и кому достались заводы", 28, 700); text(40, 76, "Высота цветных столбцов пропорциональна сумме. Почти все суммы — слова и отчёты Нацбанка: баланса банка и отчёта о ликвидации нет.", 15, 400, "#52646b", n=160)
    text(40, 122, "1. Деньги банка, млрд тенге", 20, 700)
    text(40, 150, "Кому банк был должен, 10.1996", 15, 700, "#52646b"); text(440, 150, "Куда ушли, по словам Нацбанка", 15, 700, "#52646b"); text(840, 150, "Что стало потом", 15, 700, "#52646b")
    y = 166
    for h, c, t1, t2 in ((78, "#2f6fd6", "Граждане — 0,78", "МВФ: получили всё; Всемирный банк: были небольшие потери"), (222, "#7aa3e5", "Фирмы — около 2,22 (расчёт)", "Часть денег потеряна, сколько — не опубликовано")):
        o.append(f'<rect x="40" y="{y}" width="34" height="{h - 2}" rx="4" fill="{c}"/>'); b = text(88, y + 22, t1, 16, 700); text(88, b + 2, t2, 14.5, 400, "#33484f", n=36); y += h
    y = 166
    for h, c, t1, t2 in ((160, "#b9562f", "Убыточные кредиты — 1,6", "Заёмщики не названы. Отдельно комиссия заявляла о беспроцентных кредитах фирмам близких к руководству"), (140, "#d9a441", "Стройки — 1,4", "Здания самого банка. По словам Нацбанка, их строили акционеры банка")):
        o.append(f'<rect x="440" y="{y}" width="34" height="{h - 2}" rx="4" fill="{c}"/>'); b = text(488, y + 22, t1, 16, 700); text(488, b + 2, t2, 14.5, 400, "#33484f", n=38); y += h
    text(440, 484, "Это объяснение, а не баланс: нет остальных кредитов (≈1,07, расчёт) и денег Нацбанка.", 13, 400, "#52646b", n=120)
    arrow(376, 316, 430, 316); arrow(780, 246, 830, 246); arrow(780, 396, 830, 396)
    card(840, 170, 360, 138, "Кто не вернул, не известно", "На 01.01.2001 все заёмщики банка были должны около 4,28 млрд (расчёт), видимо, с пенями. С 1,6 млрд это не сравнить.", "#fdf3ee", "#dfb29c", 42)
    card(840, 322, 360, 146, "Здания", "Два отданы Народному банку за долг, одно продано в Акмоле — слова главы банка. Кому и за сколько ушли остальные, не известно.", "#fdf8ea", "#dcc58c", 42)
    o.append('<rect x="40" y="494" width="34" height="168" rx="4" fill="#0f6b5c"/>'); b = text(88, 516, "Нацбанк — 1,7 (на 01.01.2003)", 16, 700); text(88, b + 2, "Кредиты 1995–1996 годов. На что банк их потратил, не показано", 14.5, 400, "#33484f", n=36)
    arrow(376, 566, 830, 566); card(840, 494, 360, 150, "Нацбанк списал 1,76 млрд в 2004 году", "Крупнейшая потеря, показанная документом: около 25 млн долларов по курсу 1996 года или 13 млн по курсу 2004-го (расчёт).", "#e9f4f1", "#9cc7bc", 42)
    o.append('<path d="M40 690 H1200" stroke="#c9d3cf" stroke-width="1.5"/>')
    text(40, 726, "2. Заводы корпорации", 20, 700); text(300, 726, "КРАМДС-банк не назван кредитором ни одного завода: связь двух историй не показана", 15, 700, "#b9562f")
    card(40, 746, 330, 130, "1993–1994: государство → НАК «КРАМДС»", "Пакеты 37 предприятий — у холдингов корпорации. Распоряжалось акциями Госкомимущество (с 02.1994).", n=37); arrow(376, 811, 446, 811)
    card(454, 746, 340, 130, "1995: государство забирает их назад", "Хромовые — в управление Japan Chrome, 30 млн долларов получила корпорация. 34 общества велено продать; о долгах корпорации акт молчит.", n=39); arrow(800, 811, 832, 811)
    card(840, 746, 360, 130, "Новые владельцы", f["owners"], n=42)
    text(40, 910, f"Шаг {d['step']}, {d['date']}. Суммы разных лет не складываются: тенге 1996, 2001 и 2004 годов стоили по-разному.", 14, 400, "#52646b", n=160)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial, sans-serif" role="img" aria-label="Движение денег КРАМДС-банка и заводов корпорации"><defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#5d7077"/></marker></defs><rect width="{W}" height="{H}" fill="#f7f8f5"/>' + "".join(o) + "</svg>\n"
