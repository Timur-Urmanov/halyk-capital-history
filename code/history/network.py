"""Сеть людей и фирм вокруг Народного банка, 1991–2006 (шаг 95): связи с периодом действия, карьеры, движение пакетов, нормы, сравнение моделей.

Данные — state/network.json; условия опровержения моделей записаны до поиска в state/network_prereg.json и не меняются.
Связь и её раскрытие — две разные даты. Состояние графа на любую дату даёт state_at().
"""
import json
import research_state as RSN
from joint_share import shown

TYPES = ("владение", "конечное владение", "управление", "представительство", "официальная аффилированность", "финансирование", "общий адрес", "профессиональная связь", "предполагаемая координация")
STRENGTH = ("документ", "слова участника", "утверждение стороны", "расчёт", "спорно", "косвенное", "предположение")
SOLID = ("документ", "слова участника")
MODELS = ("M1", "M2", "M3", "M4", "M5")
STATUS = ("выполнено подтверждено", "выполнено частично", "подтверждения не найдено", "не требовалось", "норма не прочитана", "не применимо")
KIND = ("человек", "фирма", "банк", "государство", "держатели", "акт")


def lo(d): return (d + "-01-01")[:10] if len(d) == 4 else (d + "-01")[:10]
def hi(d): return (d + "-12-31")[:10] if len(d) == 4 else (d + "-31")[:10]


def state_at(d, date, solid_only=False):
    """Связи, действовавшие на дату. known=False: связь тогда уже была, но раскрыта позже. exact=False: начало или конец не известны."""
    out = []
    for e in d["edges"]:
        a, b = e["valid_from"], e["valid_to"]
        if not a and not b: continue
        if a and lo(a) > hi(date): continue
        if b and hi(b) < lo(date): continue
        if not a and lo(b) > hi(date): continue
        # конец не назван: связь показана только на последнюю дату свидетельства
        if not b and hi(e["last_seen"]) < lo(date): continue
        if solid_only and e["strength"] not in SOLID: continue
        out.append(dict(e, known=hi(e["disclosed"]) <= hi(date), exact=bool(a and b)))
    return out


def data(claims, register, sources):
    d = RSN.load("network"); d["prereg"] = RSN.load("network_prereg"); C = {c["id"] for c in claims}; S = {s["id"]: s for s in sources}; ids = {h["id"] for h in register}
    assert set(d["hypotheses"]) <= ids, set(d["hypotheses"]) - ids
    N = {n["id"]: n for n in d["nodes"]}; assert len(N) == len(d["nodes"]) and all(n["kind"] in KIND for n in N.values())
    for i, e in enumerate(d["edges"], 1):
        e["id"] = f"E{i:03d}"; e.setdefault("last_seen", e["valid_to"] or e["valid_from"])
        assert e["from"] in N and e["to"] in N and e["type"] in TYPES and e["strength"] in STRENGTH and e["source"] in S and e["quote"] and e["disclosed"], e
        assert not (e["valid_from"] and e["valid_to"]) or lo(e["valid_from"]) <= hi(e["valid_to"]), e
        assert not e["type"] in ("владение", "конечное владение") or e["strength"] not in ("косвенное", "предположение") , e
    for p in d["positions"]: assert p["source"] in S and p["role"] and (not p["start"] or not p["end"] or lo(p["start"]) <= hi(p["end"])), p
    for m in d["moves"]:
        m["pct"] = shown(100 * m["shares"] / m["total"]) if m.get("shares") is not None and m.get("total") else m.get("pct"); assert m["source"] in S and m["base"], m
    for x in d["matrix"]: assert x["status"] in STATUS, x
    for x in d["models"]: assert x["model"] in MODELS and set(x["refs"]) <= C, (x["model"], set(x["refs"]) - C)
    assert [m["id"] for m in d["prereg"]["models"]] == list(MODELS) == [m["model"] for m in d["models"]]
    d["snapshots"] = {t: [dict(id=e["id"], known=e["known"], exact=e["exact"]) for e in state_at(d, t)] for t in d["dates"]}
    d["sources"] = {k: dict(title=S[k]["title"], url=S[k]["url"], published=S[k]["published"]) for k in sorted({x["source"] for g in ("edges", "positions", "moves") for x in d[g]})}
    return d


q = lambda s: str(s if s not in (None, "") else "—").replace("\n", " ").replace("|", "/")
tb = lambda head, rows: ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(q(c) for c in r) + " |" for r in rows]


def _head(d, title): return [f"# {title}", "", f"Шаг {d['step']}, {d['date']}. Сгенерировано из `code/history/state/network.json`.", ""]
def _span(a, b): return f"{a or '?'} — {b or '?'}" if a != b else a
def _link(d, k): return f"[{q(d['sources'][k]['title'])}]({d['sources'][k]['url']})"


def report(d):
    N = {n["id"]: n["name"] for n in d["nodes"]}; P = {m["id"]: m for m in d["prereg"]["models"]}
    r = _head(d, "Сеть людей и фирм вокруг Народного банка, 1991–2006")
    r += [f"**Вопрос.** {d['prereg']['question']}", "", f"**Ответ.** {d['answer']}", "", "Подробные таблицы: [карьеры](CAREERS_NETWORK.md), [движение пакетов](SHARE_MOVES.md), [нормы и сделки](REGULATORY_MATRIX.md). Граф с выбором даты: `docs/history/network.html`.", "", "## Главное", ""] + [f"{i}. {x}" for i, x in enumerate(d["findings"], 1)]
    r += ["", "## Пять моделей", "", "Условия опровержения записаны до поиска (`state/network_prereg.json`). Свидетельство, одинаково ожидаемое при двух моделях, не засчитано ни одной.", ""]
    r += tb(["Модель", "Оценка", "Сработало ли опровержение", "Изменилось за шаг"], [[f"{m['model']}. {P[m['model']]['name']}", m["verdict"], m["refutation"], m["change"]] for m in d["models"]])
    for m in d["models"]:
        r += ["", f"### {m['model']}. {P[m['model']]['name']}", "", P[m["model"]]["claim"], ""]
        for k, t in (("yes", "За"), ("no", "Против"), ("unexplained", "Не объясняет"), ("need", "Какой документ нужен")): r += [f"**{t}:**", ""] + [f"- {x}" for x in m[k]] + [""]
        r += [f"**Опровергнет:** {P[m['model']]['refuted_if']}.", "", "Записи: " + (", ".join(m["refs"]) or "—")]
    r += ["", "## Четыре разных вопроса о контроле", ""] + tb(["Дата", "Большинство голосов", "Экономический интерес", "Управление банком", "Юридическое владение"], [[x["date"], x["votes"], x["interest"], x["management"], x["legal"]] for x in d["control"]])
    r += ["", "## Чем круг отличается от случайного фона", ""] + tb(["Проверка", "Круг", "Контроль", "Вывод"], [[x["what"], x["circle"], x["control"], x["result"]] for x in d["baseline"]])
    r += ["", "## Связи", "", "Дата связи и дата её раскрытия — разные вещи. Общий адрес, переход человека и знакомство не означают контроль.", ""]
    r += tb(["№", "Кто", "С кем", "Тип", "Действовала", "Показана до", "Раскрыта", "Сила", "Цитата", "Ограничение", "Источник"], [[e["id"], N[e["from"]], N[e["to"]], e["type"], _span(e["valid_from"], e["valid_to"]), e["last_seen"], e["disclosed"], e["strength"], "«" + q(e["quote"]).strip("«»") + "»", e["limits"], _link(d, e["source"])] for e in d["edges"]])
    r += ["", "## Сколько связей видно на дату", ""] + tb(["Дата", "Всего", "Из них документ или слова участника", "Тогда уже были раскрыты"], [[t, len(v), sum(next(e for e in d["edges"] if e["id"] == x["id"])["strength"] in SOLID for x in v), sum(x["known"] for x in v)] for t, v in d["snapshots"].items()])
    r += ["", "## Противоречия", ""] + tb(["Вопрос", "Версии", "Состояние"], [[x["what"], " / ".join(x["versions"]), x["state"]] for x in d["contradictions"]])
    r += ["", "## Чего не нашли", ""] + tb(["Что искали", "Где", "Итог"], [[x["what"], x["where"], x["result"]] for x in d["negative"]])
    r += ["", "## Что запросить официально", ""] + tb(["Документ", "Где", "Какой вопрос решит"], [[x["document"], x["where"], x["resolves"]] for x in d["requests"]])
    r += ["", "## Файлы для ручной проверки", "", "Эти адреса автоматически не открылись или закрыты для программ. Их можно проверить вручную, в том числе через https://web.archive.org и https://web-arhive.ru. Если архив показывает страницу, это ещё не значит, что сам файл сохранился: его надо открыть.", ""] + [f"- {x}" for x in d["manual_archive"]]
    r += ["", "## Исправления прежних шагов", ""] + [f"- {x}" for x in d["corrections"]] + ["", "## Независимый аудит", ""] + [f"- {x}" for x in d["audit"]] + ["", "## Ограничения", ""] + [f"- {x}" for x in d["limits"]]
    return "\n".join(r) + "\n"


def report_careers(d):
    r = _head(d, "Карьеры вокруг Народного банка, 1991–2006") + ["Только служебные роли. «Показано на» — дата, на которую это утверждает документ.", ""]
    for p in sorted({x["person"] for x in d["positions"]}):
        X = sorted((x for x in d["positions"] if x["person"] == p), key=lambda x: (x["start"] or x["end"] or x["as_of"] or "9999"))
        r += [f"## {p}", ""] + tb(["Начало", "Конец", "Организация", "Должность", "Точность", "Показано на", "Противоречие", "Источник"], [[x["start"], x["end"], x["org"], x["role"], x["precision"], x["as_of"], x["contradicts"], _link(d, x["source"])] for x in X]) + [""]
    return "\n".join(r) + "\n"


def report_moves(d):
    num = lambda v: f"{v:,}".replace(",", " ") if v is not None else "—"
    r = _head(d, "Движение пакетов акций Народного банка, 1998–2004") + ["Доля считается от числа, указанного в столбце «Знаменатель». Доля голосов и доля всего капитала — разные величины.", ""]
    r += tb(["Дата", "Держатель", "Акций", "Знаменатель", "База", "Доля", "Примечание", "Источник"], [[m["date"], m["holder"], num(m.get("shares")), num(m.get("total")), m["base"], (f"{m['pct']:.2f}%".replace(".", ",") if m["pct"] is not None else "—"), m["note"], _link(d, m["source"])] for m in d["moves"]])
    r += ["", "## Откуда могли взяться 12 457 117 акций «Алмэкса» (31.01–26.06.2002)", ""] + tb(["Вариант", "Проходит арифметически", "Почему"], [[x["option"], x["fits"], x["why"]] for x in d["origin_1246"]])
    return "\n".join(r) + "\n"


def report_matrix(d):
    r = _head(d, "Нормы и сделки с акциями Народного банка, 1997–2004") + ["Нормы не применяются назад. Если подтверждение не найдено, это не доказывает нарушения: документ мог просто не публиковаться.", ""]
    r += tb(["Дата", "Сделка", "Держатель", "Доля", "Норма", "Что требовалось", "Что найдено", "Статус", "Примечание"], [[x["date"], x["deal"], x["holder"], x["stake_basis"], x["norm"], x["required"], x["found_evidence"], x["status"], x["note"]] for x in d["matrix"]])
    return "\n".join(r) + "\n"


def page(d):
    """Самодостаточная страница: граф на выбранную дату, сплошные линии — документ, пунктир — косвенное."""
    slim = dict(step=d["step"], date=d["date"], dates=d["dates"], nodes=d["nodes"], snapshots=d["snapshots"], sources=d["sources"], date_notes=d["date_notes"],
                edges=[{k: e[k] for k in ("id", "from", "to", "type", "valid_from", "valid_to", "last_seen", "disclosed", "strength", "quote", "limits", "source")} for e in d["edges"]])
    return (RSN.ST / "network_page.html").read_text(encoding="utf-8").replace("/*DATA*/null", json.dumps(slim, ensure_ascii=False).replace("</", "<\\/"))


# --- инфографика: шесть дат рядом, доказанное и предположения разными линиями
IN = {"kul": (165, 42, "Т. Кулибаев"), "almex": (85, 112, "«Алмэкс»"), "delta": (264, 206, "«Дельта»"), "asia": (385, 112, "«Азия-Инвест»"), "atf": (508, 112, "АТФБанк"), "abu": (75, 256, "М. Абуов"), "sat": (500, 236, "К. Сатылганов"), "halyk": (290, 306, "Народный банк"), "gov": (100, 374, "Государство"), "dep": (470, 374, "Счёт депозитария")}
IH = {"almex": "«Алмэкс»", "delta": "«Дельта»", "asia": "«Азия-Инвест»", "gov": "Государство"}
IP = [("2000-02-11", "2000-01-25", "Большинство у государства"), ("2000-12-31", "2000-12-31", "24% у пяти неназванных компаний"), ("2002-01-01", "2002-01-01", "Появляется «Алмэкс»: у трёх фирм 39,18%"), ("2002-06-26", "", "Три фирмы вместе — около 62,2% голосов"), ("2003-04-01", "2003-04-01", "У трёх фирм один адрес"), ("2004-09-27", "2004-09-27", "Банк признал связь двух фирм")]
IC = {"владение": "#0f6b5c", "конечное владение": "#0f6b5c", "управление": "#2f6fd6", "представительство": "#7c57e0", "официальная аффилированность": "#b93a2b", "общий адрес": "#6b7780", "предполагаемая координация": "#6b7780"}


def infographic(d):
    E = {e["id"]: e for e in d["edges"]}; W, H, G, T = 580, 470, 24, 190; out = []
    for i, (t, md, cap) in enumerate(IP):
        x0, y0 = 40 + i % 3 * (W + G), T + i // 3 * (H + G); p = [f'<g transform="translate({x0},{y0})"><rect width="{W}" height="{H}" rx="14" fill="#fff" stroke="#d9dedb"/><text x="20" y="34" class="h">{".".join(reversed(t.split("-")))}</text><text x="142" y="34" class="c">{cap}</text><g transform="translate(0,52)">']
        ed = [(E[s["id"]]) for s in state_at(d, t)]; ed = [e for e in ed if e["from"] in IN and e["to"] in IN]; on = {"halyk"} | {k for e in ed for k in (e["from"], e["to"])}; pair = {}
        lines = {}
        for e in ed:
            k = (e["from"], e["to"], e["type"]); lines[k] = lines.get(k, False) or e["strength"] in SOLID
        for (a, b, ty), solid in lines.items():
            k = tuple(sorted((a, b))); n = pair[k] = pair.get(k, -1) + 1; (ax, ay), (bx, by) = IN[a][:2], IN[b][:2]; dx, dy = bx - ax, by - ay; L = (dx * dx + dy * dy) ** .5; o = (n + 1) // 2 * (1 if n % 2 else -1) * 9
            ox, oy = -dy / L * o, dx / L * o
            p.append(f'<line x1="{ax + ox:.0f}" y1="{ay + oy:.0f}" x2="{bx + ox:.0f}" y2="{by + oy:.0f}" stroke="{IC[ty]}" stroke-width="2.6"' + ('' if solid else ' stroke-dasharray="7 6"') + '/>')
        for k, (x, y, name) in IN.items():
            if k not in on: continue
            m = next((m for m in d["moves"] if md and m["date"] == md and m["holder"].startswith(IH.get(k, "Центральный депозитарий"))), None) if k in IH or k == "dep" else None
            sub = f"{m['pct']:g}".replace(".", ",") + "%" if m else ("клиенты не названы" if k == "dep" else ""); person = k in ("kul", "abu", "sat"); w = max(len(name), len(sub)) * 8.3 + 24; h = 44 if sub else 32
            if k == "dep" and m: name, sub = ("Пять компаний" if "пять" in m["holder"] else name), sub + ", имён нет"; w = 150
            fill = "#0f6b5c" if k == "halyk" else "#fff" if person else "#eef3f1"; ink = "#fff" if k == "halyk" else "#152b2f"
            p.append(f'<rect x="{x - w / 2:.0f}" y="{y - h / 2:.0f}" width="{w:.0f}" height="{h}" rx="{16 if person else 7}" fill="{fill}" stroke="#152b2f"/><text x="{x}" y="{y + (-3 if sub else 5)}" text-anchor="middle" class="n" fill="{ink}">{name}</text>' + (f'<text x="{x}" y="{y + 14}" text-anchor="middle" class="s">{sub}</text>' if sub else ""))
        out.append("".join(p) + "</g></g>")
    leg, x = [], 40
    for name, c, dash in (("акции или доли", "#0f6b5c", 0), ("должность", "#2f6fd6", 0), ("номинальный держатель, представитель", "#7c57e0", 0), ("связь признал банк", "#b93a2b", 0), ("общий адрес (контроля не доказывает)", "#6b7780", 1), ("версии источников расходятся", "#2f6fd6", 1)):
        leg.append(f'<line x1="{x}" y1="158" x2="{x + 34}" y2="158" stroke="{c}" stroke-width="3"' + (' stroke-dasharray="7 6"' if dash else "") + f'/><text x="{x + 42}" y="163" class="l">{name}</text>'); x += 42 + len(name) * 8.1 + 30
    w, h = 40 * 2 + 3 * W + 2 * G, T + 2 * H + G + 92
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Связи акционеров и руководителей Народного банка на шесть дат"><style>text{{font-family:Inter,"Segoe UI",Arial,sans-serif;fill:#152b2f}}.t{{font-size:36px;font-weight:700}}.u{{font-size:19px;fill:#44565a}}.h{{font-size:20px;font-weight:700}}.c{{font-size:17px}}.n{{font-size:14px;font-weight:600}}.s{{font-size:13px;fill:#44565a}}.l{{font-size:15px}}.n[fill="#fff"]{{fill:#fff}}</style><rect width="{w}" height="{h}" fill="#f6f7f5"/><text x="40" y="62" class="t">Народный банк: кто был связан с кем на шесть дат</text><text x="40" y="100" class="u">Сплошная линия — документ или слова участника. Пунктир — косвенный признак или спорная запись.</text><text x="40" y="127" class="u">До 2002 года общий хозяин «Дельты», «Азия-Инвест» и «Алмэкса» документами не показан. Владелец «Азия-Инвест» не известен ни на одну дату.</text>{"".join(leg)}{"".join(out)}<text x="40" y="{h - 52}" class="l">Проценты — от размещённых простых акций; на 27.09.2004 — без выкупленных банком. На 26.06.2002 — расчёт голосов: «Алмэкс» 32,93%, две другие 29,25%. Показаны не все держатели акций.</text><text x="40" y="{h - 26}" class="l">Источники: реестры, проспекты и отчёты банка, сообщения биржи KASE. Полный граф с цитатами — страница «Кто с кем был связан вокруг Народного банка».</text></svg>\n'''


def report_audit(d):
    a = RSN.load("audit95"); c = a["counts"]; f = lambda s: str(s).replace("|", "/").replace("\n", " ")
    r = ["# Независимый аудит шага 95", "", f"Проверена версия {a['commit']}, {a['date']}. Замечаний: ошибок {c['ERR']}, неточностей {c['WARN']}, пропусков {c['ADD']}. Ниже — что было, что стало и почему. Номера в квадратных скобках относятся к проверенной версии.", "", "## Попытка опровергнуть модель единого центра", ""] + [f"- {x}" for x in a["refutation"]]
    for part in dict.fromkeys(x["part"] for x in a["items"]):
        for lv, name in (("ERR", "ошибки"), ("WARN", "неточности"), ("ADD", "пропуски")):
            it = [x for x in a["items"] if x["part"] == part and x["level"] == lv]
            if it: r += ["", f"## {part}: {name} ({len(it)})", ""] + [f"- **{f(x['where'])}.** " + (f"Было: {f(x['old'])} " if x["old"] else "") + f"Стало: {f(x['new'])} Почему: {f(x['why'])} Решение: {x['decision']}." for x in it]
    return "\n".join(r + ["", "## Что проверено и что осталось", ""] + [f"- {x}" for x in a["notes"]]) + "\n"
