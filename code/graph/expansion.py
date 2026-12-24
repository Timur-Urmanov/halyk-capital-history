"""Отчёты о расширении графа: очередь направлений, перекосы исследования, сдвиг показателей, независимые истории групп.

Данные: data/graph/frontier.json и shift.json (расчёт), input/expansion.json (хронологии и сделки с двух сторон, собранные и проверенные на шаге расширения)."""
import json, pathlib
import report as RP
H = pathlib.Path(__file__).resolve().parent / "input"
LINK = "../../data/history/historical_claims.json"
yn = lambda x: "да" if x else "—"
share = lambda x: "—" if x is None else f"{100*x:.0f}%"
rank = lambda v: "вне списка" if not v or v[0] is None else f"{v[0]}-е"
cond = {"all": "все отношения", "economic": "собственность и деньги", "money": "деньги", "ownership": "собственность", "people_org": "люди и должности"}

def refs(x): return ", ".join(x) if x else "—"
def frontier(f, k=60):
    d = [x for x in f["directions"] if x.get("rank")]; d = sorted(d, key=lambda x: x["rank"])[:k]; c = f["comparison"]
    rows = [(x["rank"], x["label"], (x.get("contour_name") or "отдельно от крупных групп").split(" · ")[0], share(x["study"]), x["importance_why"], "; ".join(x["unknown"][:3]), "; ".join(x["docs"][:2]), x["status"]) for x in d]
    top = {}
    for x in d: top[x["contour"]] = top.get(x["contour"], 0) + 1
    RP.put("12_FRONTIER.md", "Куда копать дальше: направления по всему графу",
        "Очередь строится не по числу связей. Чем больше уже известно о субъекте, тем ниже его место; чем крупнее его активы и чем больше у него неизвестных сторон, тем выше. Поэтому Народный банк не притягивает поиски к себе только из-за своей заметности.",
        f"В первых {len(d)} местах — {len(top)} разных групп графа. Всего рассмотрено направлений: {len(f['directions'])}.",
        RP.tab(["Место", "Субъект", "Группа графа", "Изучен", "Почему важен", "Что неизвестно", "Какие документы искать", "Состояние"], rows),
        "«Изучен» — доля пройденного: разные источники, первичные документы, жизнь до первой покупки, видимость денег и вторых сторон сделок. Это порядок работы, а не вывод о людях. Направления из ручного разбора помечены в состоянии.")
def bias(f):
    b = sorted((x for x in f["bias"] if x["documents"] >= 5), key=lambda x: -x["documents"])
    RP.put("13_BIAS.md", "Где исследование перекошено",
        "Каждая строка — группа графа. Таблица показывает, что мы знаем лучше, а что хуже. Малое число документов говорит о нашей работе, а не о самой группе.",
        RP.tab(["Группа", "Субъектов", "Документов", "Первичных", "Вторичных", "Годы", "Подтверждённых связей", "Неподтверждённых", "Открытых гипотез", "Сделок", "С ценой", "С деньгами рядом", "Полнота истории владения", "Фирм без владельца"],
            [(x["name"], x["subjects"], x["documents"], x["primary"], x["secondary"], f"{x['years'][0]}–{x['years'][1]}" if x["years"] and x["years"][0] else "—", x["confirmed_relations"], x["unconfirmed_relations"], x["open_hypotheses"], x["deals"], share(x["deals_with_price"]), share(x["deals_with_money_nearby"]), share(x["ownership_history"]), f"{x['firms_without_owner']} из {x['firms']}") for x in b]),
        f"Показаны группы с пятью и более документами: {len(b)} из {len(f['bias'])}. «С деньгами рядом» — доля сделок, около которых по времени виден хоть какой-то приход денег покупателю; это не доказанный источник оплаты.")
def shift(s, nm):
    foc = [(nm(i), cond.get(p, p), rank(v["before"]), rank(v["after"])) for p in ("all", "economic", "money", "ownership") if p in s["focus"] for i, v in s["focus"][p].items()]
    mv = s["moved"]["economic"]; L = lambda a: "; ".join(f"{x.get('label') or nm(x['id'])} ({x['before'] or '—'} → {x['after'] or '—'})" for x in [y for y in a if y['before'] != y['after']][:12]) or "нет"
    tr = json.loads((pathlib.Path(__file__).parent / "input/trail.json").read_text(encoding="utf-8"))["steps"]; tr = [x for x in tr if x["step"] < RP.L("summary.json")["step"]] + [dict(step=RP.L("summary.json")["step"], nodes=s["nodes"][1], edges=s["edges"][1], focus={k: {i: v["after"] for i, v in f.items()} for k, f in s["focus"].items()})]
    cb, ca = s["components"]["economic"]["before"], s["components"]["economic"]["after"]
    RP.put("14_SHIFT.md", "Что изменилось после расширения",
        f"Сравнение со снимком шага {s['baseline_step']}. Субъектов было {s['nodes'][0]}, стало {s['nodes'][1]}; связей было {s['edges'][0]}, стало {s['edges'][1]}. Новое место в списке не ошибка и не вывод: оно показывает, как прежний выбор материала влиял на картину.",
        "## Место посредника у главных субъектов", RP.tab(["Субъект", "Какие связи", "Было", "Стало"], foc),
        "## По шагам", "Собственность и деньги вместе. Столбец последнего шага — нынешний граф.", RP.tab(["", *(f"Шаг {x['step']}" for x in tr)], [("Субъектов", *(x["nodes"] for x in tr)), ("Связей", *(x["edges"] for x in tr))] + [(nm(i), *(rank(x["focus"]["economic"].get(i)) for x in tr)) for i in s["focus"]["economic"]]),
        "## Кто сдвинулся (собственность и деньги)", f"Поднялись: {L(mv['up'])}.", f"Опустились: {L(mv['down'])}.", f"Новые в первых тридцати: {', '.join(x if isinstance(x, str) and ' ' in x else (nm(x) if isinstance(x, str) else x.get('label') or nm(x['id'])) for x in mv['new_in_top30']) or 'нет'}.",
        "## Отдельные части сети", RP.tab(["", "Было", "Стало"], [("Субъектов в сети собственности и денег", cb["nodes"], ca["nodes"]), ("Не связанных между собой частей", cb["weak_components"], ca["weak_components"]), ("Доля самой большой части", share(cb["largest_share"]), share(ca["largest_share"]))]),
        "Части, не связанные с остальными, оставлены отдельными: искусственных мостов между группами мы не строим.",
        "## Группы графа", RP.tab(["Группа", "Субъектов было", "Совпадает с новой группой"], [(x["name"], x["size"], share(x["overlap"])) for x in s["clusters"]]))
def histories(x):
    p = ["Каждая история начинается с самого раннего найденного документа, а не с Народного банка. Список субъектов не означает, что они составляли одну группу. Родство, должность и знакомство сами по себе не показывают общего бизнеса.", x.get("intro", "")]
    for t in x["timelines"]:
        p += [f"## {t['subject']}", RP.tab(["Когда", "Событие", "Чем подтверждено", "Цена известна", "Источник денег известен"], [(r["date"], r["event"], r["basis"], yn(r.get("price_known")), yn(r.get("funding_known"))) for r in t["rows"]])]
        if t.get("gaps"): p.append("Чего не хватает: " + "; ".join(t["gaps"]) + ".")
    RP.put("15_HISTORIES.md", "Независимые истории групп", *p)
    RP.put("16_DEALS_BOTH_SIDES.md", "Крупные сделки с обеих сторон", "По каждой сделке сначала показана одна сторона, потом другая, затем судьба актива и то, что осталось неизвестным.",
        *(q for d in x["two_sided"] for q in (f"## {d['deal']}", f"**Одна сторона.** {d['side_a']}", f"**Другая сторона.** {d['side_b']}", f"**Что было дальше.** {d['after']}", "**Неизвестно:** " + "; ".join(d["unknown"]) + ".")))
    RP.put("17_CROSSINGS.md", "Где пути групп пересекались", "Пересечение — это общий актив, банк, партнёр или человек в определённые годы. Оно не доказывает общего капитала, и более поздние союзы и споры на ранние годы не переносятся.",
        RP.tab(["Чья история", "С кем", "Когда", "Что общего", "Чем подтверждено", "Чего это не доказывает"], [(c.get("subject", ""), c["with"], c["period"], c["kind"], c["basis"], c["caution"]) for c in x["crossings"]]))
def main():
    RP.names(); f, s = RP.L("frontier.json"), RP.L("shift.json"); frontier(f); bias(f); shift(s, RP.nm)
    p = H / "expansion.json"
    if p.exists(): histories(json.loads(p.read_text(encoding="utf-8")))
if __name__ == "__main__": main()
