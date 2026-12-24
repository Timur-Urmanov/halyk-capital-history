"""Отчёт об избирательном применении закона: выступление 11 июля 2001 года, участники встречи, случаи, модели «за» и «против»."""
import json, pathlib

HERE = pathlib.Path(__file__).parent
VERDICTS = ("показано", "показаны разные исходы, неравное применение не доказано", "не доказано")


def load():
    return json.loads((HERE / "state/enforcement.json").read_text(encoding="utf-8"))


def data(claims, register):
    """Проверяет ссылки и целостность; отдаёт данные отчёта."""
    d, ids = load(), {c["id"] for c in claims}
    refs = lambda o: ([z for k, v in o.items() for z in (v if k in ("claims", "facts") and isinstance(v, list) else refs(v))] if isinstance(o, dict) else [z for v in o for z in refs(v)] if isinstance(o, list) else [])
    bad = sorted({z for z in refs(d) if z not in ids and not (z.startswith("S:") and z[2:] in d["sources"])}); assert not bad, ("нет записей", bad)
    assert d["hypothesis"] in {h["id"] for h in register}
    assert all(x["verdict"] in VERDICTS for x in d["ladder"]) and len(d["participants"]) == 25
    assert all(c["outcome"] and c["facts"] for c in d["cases"])   # итог дела обязателен: оправдание или помилование нельзя потерять
    assert all(m["for"] and m["against"] for m in d["models"])   # у каждой модели есть обе стороны
    assert "нейтральн" in " ".join(d["method"])
    return d


SRC = {}
MONTHS = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()
day = lambda s: f"{int(s[8:])} {MONTHS[int(s[5:7]) - 1]} {s[:4]} года" if len(s) == 10 else s
one = lambda z: f"[источник]({SRC[z[2:]][1]})" if z.startswith("S:") else z
cell = lambda v: str(v if v not in (None, "", []) else "—").replace("|", "/").replace("\n", " ")
refs_ = lambda v: ", ".join(map(one, v))
ref = lambda v: f" ({refs_(v)})" if v else ""


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(cell(x) for x in r) + " |" for r in rows)])


def report(d):
    SRC.update(d["sources"])
    o = ["# Применялся ли закон избирательно, чтобы удерживать лояльность крупного бизнеса", "", d["question"], "", "## Короткий ответ", "", *[x + "\n" for x in d["answer"]]]
    o += [table(("Что проверялось", "Итог", "Почему", "Записи"), [(x["claim"], x["verdict"], x["why"], refs_(x["facts"])) for x in d["ladder"]]), ""]
    s = d["speech"]; o += ["## Что было сказано", "", f"Встреча прошла {day(s['date'])} в столице, {s['place']}. Отчёты о ней:", "", *[f"- {q['source']}, {day(q['date'])}. {q['what']}" for q in s["reports"]], "", s["order"], ""]
    for q in s["quotes"]:
        o += [f"> {q['quote']}", "", *([f"Во второй газете: «{q['other_paper']}»", ""] if q.get("other_paper") else []), f"**К чему относилось.** {q['context']} **Есть в обеих газетах:** {'да' if q['in_both'] else 'нет'}.", "", f"**Что следует.** {q['reads']}", "", f"**Чего не следует.** {q['does_not']}{ref(q['facts'])}", ""]
    o += ["## Легализация капиталов", "", *[f"- {x['point']}{ref(x['facts'])}" for x in d["amnesty"]], ""]
    o += ["## Участники встречи и их собственность", "", *[x + "\n" for x in ([d["participants_note"]] if isinstance(d["participants_note"], str) else d["participants_note"])],
          table(("№", "Имя", "Должность в 2001 году", "Доля или владение по документам", "Приватизация", "Финансовая ревизия", "Что было позже", "Записи"), [(p["n"], p["name"], p["post"], p["ownership"], p["privatisation"], p["review"], p["later"], refs_(p["claims"])) for p in d["participants"]]), ""]
    o += ["## Известные дела", "", "Дело — это не вывод о вине. У каждого случая указан последний известный исход.", "", table(("Кто", "Был на встрече", "Операция", "Политика", "Преследование", "Исход", "Актив", "Независимый источник", "Порядок событий", "За", "Против", "Записи"),
          [(c["who"], "да" if c["group"].startswith("участник") else "нет", c["operation"], c["politics"], c["enforcement"], c["outcome"], c["asset"], c["independent"], c["order"], ", ".join(c["for"]), " ".join(c["against"]), refs_(c["facts"])) for c in d["cases"]]), ""]
    if d.get("pairs"): o += ["## Сравнения", "", *[f"- **{p['compare']}.** Общее: {p['same']} Различие: {p['different']} {p['reads']}{ref(p['facts'])}" for p in d["pairs"]], ""]
    if d.get("control"):
        k = d["control"]; o += ["## Проверка на налогах и зарплатах", "", *[x + "\n" for x in k["answer"]], table(("Кого проверили", "Когда", "Что вменили", "Чем кончилось", "Политика", "Записи"), [(r["who"], r["when"], r["claim"], r["outcome"], r["politics"], refs_(r["facts"])) for r in k["rows"]]), "", "Чего не хватает для ответа:", "", *[f"- {x}" for x in k["missing"]], ""]
    o += ["## Объяснения: доводы за и против", ""]
    for m in d["models"]:
        o += [f"### {m['id']}. {m['name']}", "", m["now"], "", "За:", "", *[f"- {a['text']}{ref(a['facts'])}" for a in m["for"]], "", "Против:", "", *[f"- {a['text']}{ref(a['facts'])}" for a in m["against"]], "", "Не хватает:", "", *[f"- {a}" for a in m["missing"]], ""]
    o += ["## Правила, по которым сделан вывод", "", *[f"- {x}" for x in d["method"]], "", "Условия проверки и объяснения записаны до поиска: `code/history/state/enforcement_prereg.json`.", "",
          "## Какие документы решат вопрос", "", table(("Документ", "Где искать", "Что покажет"), [(x["document"], x["where"], x["would_show"]) for x in d["decide"]]), ""]
    return "\n".join(o)
