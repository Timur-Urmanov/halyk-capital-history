"""Отчёт об ошибке загрузчика: python code/access/build.py

Собирает reports/methodology/ACCESS_DEFECT.md только из записанных данных state/:
history.json (версии правил), sites.json (сайты), dependence.json (что опиралось на закрытые сайты), retries.json (повторы),
effects.json (что нашли и почему раньше не видели), snapshot_116/117/118.json (показатели до и после)."""
import collections
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "reports/methodology/ACCESS_DEFECT.md"
OURS = ("our_error_training", "our_error_list")
CLASSES = [
    ("open", "Открыты", "главная страница открывается; раньше сайт отклоняли или откладывали по разным причинам"),
    ("owner_refusal", "Отказывает сам сайт", "страница отвечает отказом, показывает капчу или просит реже обращаться"),
    ("owner_robots", "Закрыты владельцем для всех программ", "robots.txt, правила для всех"),
    ("owner_assistant", "Закрыты владельцем для чтения помощником", "robots.txt отдельно запрещает читать по просьбе пользователя"),
    ("technical", "Не открываются технически", "сайт молчит или не проходит проверка сертификата"),
    ("our_error_training", "Наша ошибка: правило для обучающих роботов", "правило не относится к чтению отдельной страницы"),
    ("our_error_list", "Наша ошибка: свой список закрытых сайтов", "в списке не было причины"),
]
CAUSES = {"defect": "мешала наша ошибка", "partial": "наша ошибка могла мешать, но была не единственной причиной", "not_searched": "источник был открыт, но его не искали", "partly_read": "источник открывали, но прочли не целиком", "other": "отказал сам сайт или мешала техника", "unknown": "причина не установлена"}


def load(name):
    return json.loads((HERE / "state" / f"{name}.json").read_text(encoding="utf-8"))


def table(head, rows):
    cell = lambda v: str(v).replace("|", "/").replace("\n", " ")
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(cell(v) for v in r) + " |" for r in rows)])


def counts():
    """Все числа отчёта: их же проверяют тесты."""
    sites, dep, retries, eff = load("sites")["sites"], load("dependence"), load("retries")["rows"], load("effects")
    by = collections.Counter(s["class"] for s in sites)
    return dict(sites=len(sites), by=by, ours=sum(by[k] for k in OURS), owner=by["owner_refusal"] + by["owner_robots"] + by["owner_assistant"],
                sources=len(dep["sources"]), weak_sources=len(dep["weak_sources"]), claims=len(dep["claims"]), weak_claims=len(dep["weak_claims"]),
                hyps=len(dep["hyps_weak"]), hyps_any=len(dep["hyps_any"]), retries=collections.Counter(r["result"] for r in retries), retried=len(retries),
                causes=collections.Counter(f["cause"] for f in eff["facts"]), facts=len(eff["facts"]))


def main():
    c, h, eff, dep = counts(), load("history")["versions"], load("effects"), load("dependence")
    snap = {n: load(f"snapshot_{n}") for n in (116, 117, 118)}
    text = eff["text"]
    row = lambda name, f: [name, *(f(snap[n]) for n in (116, 117, 118))]
    rank = lambda k, n: lambda s: s["graph"]["ranks"][k][n]
    ours = sorted((s for s in load("sites")["sites"] if s["class"] in OURS), key=lambda s: s["site"])
    seen = {}
    for r in load("retries")["rows"]:
        seen.setdefault(r["site"], []).append(r["result"])
    effects = {r["site"]: r for r in load("sites_effect")["rows"]}

    def outcome(site):
        a = [k for k in seen if k == site or k.endswith("." + site) or site.endswith("." + k)]
        if a:
            return ", ".join(f"{k} — {v}" for k, v in collections.Counter(x for k in a for x in seen[k]).items())
        return effects[site]["effect"] if site in effects else "отклонённых запросов к нему в журнале нет"

    metric = [row("Записей в реестре", lambda s: s["claims"]), row("Источников", lambda s: s["sources"]), row("Источников, прочитанных в оригинале", lambda s: s["read_as"].get("текст оригинала", 0)),
              row("Источников, известных только по выдержке", lambda s: s["read_as"].get("выдержка в поиске", 0)), row("Противоречий между источниками", lambda s: s["conflicts"]),
              row("Людей и организаций в графе", lambda s: s["graph"]["nodes"]), row("Связей в графе", lambda s: s["graph"]["edges"]), row("Групп тесно связанных участников", lambda s: s["graph"]["clusters"]),
              row("Место Народного банка (собственность и деньги)", rank("economic", "halyk")), row("Место Казкоммерцбанка", rank("economic", "kkb")), row("Место Т. Кулибаева", rank("economic", "t_kulibayev")), row("Место «Алмэкса»", rank("economic", "almex")),
              row("Продаж, где видна цена", lambda s: s["graph"]["sales"]["sales_price_known"]), row("Продаж, где видна оплата", lambda s: s["graph"]["sales"]["sales_money_shown"]),
              row("Необычных финансовых последовательностей", lambda s: s["forensic"]["anomalies"]), row("Гипотез финансовой ревизии", lambda s: s["forensic"]["hypotheses"])]
    top = lambda n: snap[n]["frontier"]["top"][:15]
    came, left = [x for x in top(118) if x not in top(117)], [x for x in top(117) if x not in top(118)]
    changed = [i for i, r in snap[118]["forensic"]["ratings"].items() if snap[116]["forensic"]["ratings"].get(i) != r]
    status = [(i, snap[116]["hypotheses"][i], s) for i, s in snap[118]["hypotheses"].items() if i in snap[116]["hypotheses"] and snap[116]["hypotheses"][i] != s]
    by_site = [[s["site"], "правило для обучающих роботов" if s["class"] == OURS[0] else "свой список", ", ".join(map(str, s["steps"])) or "только проверка 24 декабря", outcome(s["site"])] for s in ours]
    P = [
        "# Ошибка загрузчика: что мы закрыли сами и что это изменило",
        "Собрано программой `code/access/build.py` из записанных данных. Дата разбора — 24 декабря 2026 года.",
        "## Коротко", *text["short"],
        "## Что произошло и когда", text["what"],
        table(["Когда", "Шаг", "Что было", "Вид", "В чём ошибка", "Как исправлено"], [[v["when"], v["step"], v["rule"], v["kind"], v["found"] or "—", v["fixed"]] for v in h]),
        "## Настоящие запреты и наши ошибки",
        f"Мы собрали все сайты, которые исследование когда-либо отклоняло, пропускало или откладывало: {c['sites']}. Каждый проверили заново.",
        table(["Что оказалось", "Сайтов", "Пояснение"], [[n, c["by"][k], t] for k, n, t in CLASSES]), text["sites_limits"],
        "### Сайты, закрытые по ошибке", table(["Сайт", "Почему закрыли", "На каких шагах отклоняли", "Что дал повтор"], by_site),
        "## Что могло зависеть от ошибки",
        f"В реестре шага 116 на эти сайты опирались {c['sources']} источников и {c['claims']} записей. {c['weak_sources']} источника были прочитаны не в оригинале, от них зависели {c['weak_claims']} записей и {c['hyps']} гипотез: {', '.join(dep['hyps_weak'])}. Хотя бы одну такую запись используют {c['hyps_any']} гипотез.",
        text["dependence"], "## Что дал повторный поиск",
        f"Повторов — {c['retried']}: " + ", ".join(f"{k} — {v}" for k, v in c["retries"].most_common()) + ".",
        text["search"], table(["Запись", "Что нашли", "Почему не видели раньше"], [[f["claim"], f["what"], CAUSES[f["cause"]]] for f in eff["facts"]]),
        "Причины: " + "; ".join(f"{CAUSES[k]} — {c['causes'][k]}" for k in CAUSES if c["causes"][k]) + ".",
        "### Исправленные записи", table(["Запись", "Что исправлено"], [[x["claim"], x["what"]] for x in eff["corrections"]]),
        "## До и после", "Шаг 116 — до исправления. Шаг 117 — обычный третий круг поиска, часть его прошла уже по новым правилам. Шаг 118 — возврат к тому, что раньше отклонили.",
        table(["Показатель", "Шаг 116", "Шаг 117", "Шаг 118"], metric),
        "## Влияние на граф", text["graph"], "## Влияние на выбор направлений", text["frontier"],
        "В первой пятнадцатке после шага 118 появились: " + (", ".join(came) or "никто") + ". Вышли: " + (", ".join(left) or "никто") + ".",
        "## Влияние на финансовую ревизию", text["forensic"], "Оценки, которые изменились: " + (", ".join(changed) or "нет") + ".",
        "## Гипотезы и выводы", text["hypotheses"], "Статус изменился: " + ("; ".join(f"{i} — «{a}» → «{b}»" for i, a, b in status) or "ни у одной") + ".",
        "## Настоящие отступления от правил владельцев", text["violations"], "## Что сделано, чтобы это не повторилось", text["prevention"], "## Что остаётся непроверенным", text["open"]]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n\n".join(P) + "\n", encoding="utf-8")
    print("отчёт:", OUT.relative_to(ROOT), "сайтов", c["sites"], "ошибочно закрыто", c["ours"], "находок", c["facts"])


if __name__ == "__main__":
    main()
