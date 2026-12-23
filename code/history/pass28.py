"""Отчёт прохода 28 (шаг 98): ответы на открытые задачи, таблицы денег и акций, цепочка здания. Данные — state/pass28.json."""

f = lambda s: str(s).replace("|", "/").replace("\n", " ")


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(f(x) for x in r) + " |" for r in rows]


def report(d, sources):
    link = lambda ks: "; ".join(f"[{sources[k][1]}, {sources[k][2]}]({sources[k][5]})" for k in ks)
    r = ["# Проход по открытым задачам", "", f"Шаг {d['step']}, {d['date']}. Сгенерировано из `code/history/state/pass28.json`.", "", d["answer"], "", "## Ответы", ""]
    r += table(("Вопрос", "Ответ", "Чего не хватает"), d["questions"])
    for t in d["tables"]:
        r += ["", "## " + t["title"], "", t["note"], ""]
        rows = [row[:-1] + [link(row[-1])] if t.get("src") else row for row in t["rows"]]
        r += table(t["head"], rows)
    r += ["", "## Что проверено и не подтвердилось", ""] + [f"- {x}" for x in d["against"]]
    r += ["", "## Где может лежать ответ", ""] + table(("Документ", "У кого", "Что покажет"), d["places"])
    r += ["", "## Что не проверено", ""] + [f"- {x}" for x in d["not_checked"]]
    return "\n".join(r) + "\n"
