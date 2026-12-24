"""Состояние автономного исследовательского прогона: загрузчик раундов, матрица ревизии гипотез, очередь задач, журнал.

Исходные данные лежат в code/history/state/*.json и ведутся координатором прогона (не генерируются).
build.py пишет их проверенные копии в data/history, report.py — читаемые отчёты.
Раунд (state/roundNN.json) применяется модулем archive_roundNN.py через apply_round(NN):
источники, утверждения, статусы гипотез, новые гипотезы, противоречия и связи попадают в те же реестры, что и шаги 49–69.
"""
import json, pathlib
import banks3 as B3
import origins as OR
import dormant as DM
import data as DT
import finance as FN
from archive_round51 import edge

ST = pathlib.Path(__file__).parent / "state"
CLS = dict(PRIM=DT.PRIM, OFF=DT.OFF, WIT=DT.WIT, PRESS=DT.PRESS, AN=DT.AN)
READ = dict(ORIG=DT.ORIG, EXTR=DT.EXTR, SNIP=DT.SNIP)
TYPES = dict(FACT=FN.FACT, RULE=FN.RULE, PARTY=FN.PARTY, PRESSR=FN.PRESSR)
KINDS = ("дата", "доля", "цена", "механизм", "владелец", "название")
ROUNDS = {}       # номер шага -> применённые данные
TABLES = []       # таблицы источников и использования средств
EXTRA = {}        # расширенные поля новых гипотез (критерии, альтернативы, ограничения)
COUPON_STATUS = {}  # фактические статусы купонных гипотез вместо заглушки
EDGE_STATUS = ("установлено", "расчёт", "сценарий", "неизвестно")


def load(name, default=None):
    p = ST / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def apply_round(n):
    """Применяет state/roundNN.json. Повторный вызов безопасен."""
    if n in ROUNDS: return ROUNDS[n]
    r = load(f"round{n}")
    src = r.get("sources", {})
    for k, (title, pub, date, cls, read, url, loc) in src.items():
        assert k not in B3.SRC3 and k not in DT.SRC and k not in FN.NEW_SRC, f"источник {k} уже есть"
        assert url.startswith("http"), k
        B3.SRC3[k] = (title, pub, date, CLS[cls], READ[read], url, loc)
        # Класс доказательности: A — первичный документ, прочитанный не по выдержке; B — официальный обзор; C — пресса/свидетельство; D — остальное и любые выдержки поиска.
        B3.CLASS[k] = "D" if read == "SNIP" else {"PRIM": "A", "OFF": "B", "PRESS": "C", "WIT": "C"}.get(cls, "D")
    B3.UP3.update(r.get("upstream", {}))
    B3.DEP3.extend(tuple(x) for x in r.get("deps", []))
    used = set()
    for c in r.get("claims", []):
        d, a, b, s, note = c[:5]; t = TYPES[c[5]] if len(c) > 5 else FN.FACT; asset = c[6] if len(c) > 6 else "almex"
        B3.NEW_C3.append((asset, d, DT.BAL, a, b, None, None, None, s, note, t)); used.add(s)
    used |= {e["new"] for e in load(f"fixes{n}", []) if e["field"] == "source"}   # источник, заменивший прежний в правке
    assert set(src) <= used, f"шаг {n}: источники без утверждений: {sorted(set(src) - used)}"
    ids = {h[0]: i for i, h in enumerate(OR.HYP)}
    dorm = {h["id"]: h for h in DM.HYPOTHESES}
    for u in r.get("hyp_updates", []):
        if u["id"] in ids:
            i = ids[u["id"]]; h = OR.HYP[i]
            if u.get("text"): h = (h[0], u["text"], h[2], h[3].rstrip(". ") + ". Прежняя формулировка: " + h[1], h[4])
            OR.HYP[i] = (h[0], h[1], u.get("status", h[2]), (h[3] + " " + u["basis_add"]).strip() if u.get("basis_add") else h[3], list(dict.fromkeys(h[4] + u.get("sources", []))))
        else:
            h = dorm[u["id"]]
            if u.get("status"): h["status"] = u["status"]
            if u.get("basis_add"): h["confirm"] = h["confirm"] + " " + u["basis_add"]
            h["sources"] = list(dict.fromkeys(h["sources"] + u.get("sources", [])))
    for h in r.get("new_hyps", []):
        assert h["id"] not in ids and h["id"] not in dorm, h["id"]
        for k in ("text", "status", "basis", "sources", "observation", "period", "actors", "alternatives", "confirm", "refute", "documents", "related", "limits", "priority"): assert k in h, (h["id"], k)
        if h.get("module") == "dormant":
            DM.HYPOTHESES.append(dict(id=h["id"], text=h["text"], status=h["status"], confirm=h["confirm"], refute=h["refute"], not_claimed=h["limits"], sources=h["sources"]))
        else:
            OR.HYP.append((h["id"], h["text"], h["status"], h["basis"], h["sources"]))
        EXTRA[h["id"]] = dict(h, step=n)
    OR.REQUESTS.extend(tuple(x) for x in r.get("requests", []))
    for x in r.get("conflicts", []):
        assert x["kind"] in KINDS and len(x["values"]) == len(x["sources"]) >= 2, x
        B3.CONF3.append((x.get("asset", "almex"), x["field"], x["values"], x["sources"], x["status"], x["kind"]))
        B3.RES3[(x.get("asset", "almex"), x["field"])] = (x["status"], x["resolution"])
    for x in r.get("conflict_updates", []):   # новая оценка прежнего противоречия; обе версии остаются
        B3.RES3[(x["asset"], x["field"])] = (x["status"], x["resolution"])
        if x.get("replace"):
            i = next(i for i, c in enumerate(B3.CONF3) if c[0] == x["asset"] and c[1] == x["field"]); c = B3.CONF3[i]; old, new = x["replace"]
            assert old in c[2], (x["field"], old)
            B3.CONF3[i] = (*c[:2], [new if v == old else v for v in c[2]], *c[3:])
    COUPON_STATUS.update(r.get("coupon_status", {}))
    links = [edge(*x) for x in r.get("links", [])]
    DM.COUNTERPARTIES["links"].extend(links)
    for t in r.get("tables", []):
        for row in t["rows"]: assert row["edge_status"] in EDGE_STATUS, row
        TABLES.append(dict(t, step=n))
    ROUNDS[n] = dict(step=n, title=r["title"], sources=list(src), claims=len(r.get("claims", [])), links=len(links),
                     status_changes=[u["id"] for u in r.get("hyp_updates", []) if u.get("status")], new_hypotheses=[h["id"] for h in r.get("new_hyps", [])])
    return ROUNDS[n]


def apply_source_edits(src):
    """Исправляет дату, способ чтения или место в прежнем источнике (раздел source_edits раунда). Возвращает журнал: что было, что стало и почему."""
    names, log = ("title", "publisher", "published", "doc_class", "read_as", "url", "locator"), {}
    for n in sorted(ROUNDS):
        for e in load(f"round{n}").get("source_edits", []):
            k, i, row = e["id"], names.index(e["field"]), list(src[e["id"]])
            later = [x["new"] for m in sorted(ROUNDS) if m > n for x in load(f"round{m}").get("source_edits", []) if x["id"] == k and x["field"] == e["field"]]
            assert row[i] in (e["old"], e["new"], *later), (n, k, e["field"], row[i])   # повторный вызов безопасен
            if row[i] not in later: row[i] = e["new"]   # более поздняя правка уже внесена
            src[k] = tuple(row)
            for d in (B3.SRC3, FN.NEW_SRC, DT.SRC):   # общий реестр собирают и build.py, и report.py
                if k in d: d[k] = tuple(row)
            if e["field"] == "read_as" and B3.CLS(k) == "D" and row[4] in READ.values() and row[4] != READ["SNIP"]:
                B3.CLASS[k] = {CLS["PRIM"]: "A", CLS["OFF"]: "B", CLS["PRESS"]: "C", CLS["WIT"]: "C"}.get(row[3], "D")   # прочитан сам текст, а не выдержка
            log.setdefault(k, []).append(dict(step=n, field=e["field"], old=e["old"], new=e["new"], why=e["why"]))
    return log


def register_ids():
    return [h[0] for h in OR.HYP] + [h[0] for h in __import__("coupon").HYP] + [__import__(m).HYP["id"] for m in ("aviso", "deval", "mgmt", "sugar", "restruct")] + [h["id"] for h in DM.HYPOTHESES]


MATRIX_FIELDS = ("formulation", "sub_claims", "evidence_for", "evidence_against", "source_independence", "sufficiency", "confirm_if", "refute_if",
                 "missing_links", "alternatives", "decisive_documents", "premature_closure", "recommended_status", "status_rationale")


def merges():
    """Гипотезы, ставшие подпунктами других. Запись и идентификатор не удаляются: иначе теряется история проверки."""
    return {x["id"]: x for x in load("merges", [])}


def mark_merged(register):
    ids = {h["id"] for h in register}; m = merges()
    for i, x in m.items():
        assert i in ids and x["into"] in ids and x["into"] not in m and x["why"], i  # без цепочек и висячих ссылок
    for h in register:
        if h["id"] in m: h["merged_into"] = m[h["id"]]["into"]
    return register


def matrix(register, models):
    """Матрица ревизии: каждая гипотеза реестра и каждая обобщающая модель — ровно одна запись."""
    m = load("revision_matrix", [])
    st = {h["id"]: h for h in register}; mod = {h["id"]: h for h in models}
    by = {x["id"]: x for x in m}; mg = merges()
    for i, h in EXTRA.items():  # новая гипотеза прогона: карточка ревизии строится из её регистрационных полей, пока нет отдельной ревизии
        if i not in by:
            for q in [q for r in ROUNDS for q in load(f"round{r}").get("evidence_fixes", []) if q["id"] == i]:   # довод уточнён позже: прежний текст хранится в правке
                assert q["old"] in h[q["list"]], q; h[q["list"]] = [q["new"] if v == q["old"] else v for v in h[q["list"]]]
            m.append(dict(id=i, formulation=h["text"], sub_claims=[h["observation"]], evidence_for=h.get("evidence_for", []), evidence_against=h.get("evidence_against", []),
                          source_independence="источники: " + (", ".join(h["sources"]) or "нет в реестре") + ("; указатели (оригинал не прочитан): " + ", ".join(h["lead_sources"]) if h.get("lead_sources") else ""),
                          sufficiency="недостаточно: гипотеза зарегистрирована в ходе прогона", confirm_if=h["confirm"], refute_if=h["refute"], missing_links=h["documents"] or ["не указано"], alternatives=h["alternatives"] or ["не указано"],
                          decisive_documents=[dict(document=d, where="", probability="средняя", priority=min(5, max(1, h["priority"]))) for d in h["documents"]] or [dict(document="не определён", where="", probability="низкая", priority=5)],
                          premature_closure="нет", recommended_status="оставить: " + st[i]["status"], status_rationale=h["limits"], reviewed_in_pass=h["step"] - 69))
            by[i] = m[-1]
    assert len(by) == len(m), "дубли в матрице ревизии"
    assert set(by) == set(st) | set(mod), (sorted(set(st) | set(mod) - set(by)), sorted(set(by) - set(st) - set(mod)))
    out = []
    for i in list(st) + list(mod):
        x = by[i]
        for k in MATRIX_FIELDS: assert x.get(k) not in (None, "", []) or k in ("evidence_against", "evidence_for"), (i, k)
        for d in x["decisive_documents"]: assert d["probability"] in ("высокая", "средняя", "низкая") and 1 <= d["priority"] <= 5, i
        out.append(dict(id=i, kind="модель" if i in mod else "гипотеза", module=st[i]["module"] if i in st else "accumulation",
                        register_status=st[i]["status"] if i in st else "обобщающая модель; победитель не выбран", **{k: x.get(k) for k in MATRIX_FIELDS}, **({"neutral": x["neutral"]} if x.get("neutral") else {}),
                        reviewed_in_pass=x.get("reviewed_in_pass", 1), new_in_run=i in EXTRA, extended=EXTRA.get(i), merged_into=mg.get(i, {}).get("into"), merge_reason=mg.get(i, {}).get("why")))
    return out


def queue():
    q = load("research_queue", [])
    assert len({t["id"] for t in q}) == len(q)
    for t in q: assert t["status"] in ("открыта", "выполнена", "заблокирована", "снята") and 1 <= t["priority"] <= 5, t["id"]
    return q


def progress():
    return dict(passes=load("progress_log", []), rounds=[ROUNDS[k] for k in sorted(ROUNDS)], failed_searches=load("search_log", []))


def tables():
    return TABLES


def leads(known_sources=()):
    """Указатели: сведения, увиденные только в поисковой выдаче или у зависимого пересказчика. Не входят в реестр утверждений и не меняют статусы."""
    out = load("leads", [])
    assert len({x["id"] for x in out}) == len(out)
    for x in out:
        assert x["source"]["url"].startswith("http") and x["limits"] and x["verification"] in ("оригинал не прочитан", "оригинал прочитан, перенесено в реестр", "оригинал прочитан, не подтверждено"), x["id"]
    return out


# ---------- читаемые отчёты ----------
def _l(x): return "; ".join(x) if isinstance(x, list) else (x or "—")


def revision_report(M):
    ch = [x for x in M if not x["recommended_status"].startswith("оставить")]
    pre = [x for x in M if not x["premature_closure"].startswith("нет")]
    o = ["# Ревизия реестра гипотез", "", f"Сгенерировано из `code/history/state/revision_matrix.json`. Записей: {len(M)} (гипотез {sum(x['kind'] == 'гипотеза' for x in M)}, обобщающих моделей {sum(x['kind'] == 'модель' for x in M)}). "
         "Статус — не вероятность. Машиночитаемая версия: `data/history/hypothesis_revision_matrix.json`.", "",
         f"- Рекомендовано изменить статус: {len(ch)}", f"- Признаки преждевременного закрытия: {len(pre)}", f"- Новых гипотез прогона: {sum(x['new_in_run'] for x in M)}",
         f"- Объединено как подпункты других гипотез: {sum(bool(x['merged_into']) for x in M)}; самостоятельных линий: {sum(x['kind'] == 'гипотеза' and not x['merged_into'] for x in M)}", "",
         "## Сводная таблица", "", "| ID | Модуль | Статус в реестре | Рекомендация | Преждевременное закрытие |", "|---|---|---|---|---|"]
    for x in M: o.append(f"| {x['id']} | {x['module']} | {x['register_status'][:120]} | {x['recommended_status'][:140]} | {x['premature_closure'][:120]} |".replace("\n", " "))
    if any(x["merged_into"] for x in M):
        o += ["", "## Объединённые гипотезы", "", "| ID | Подпункт гипотезы | Основание |", "|---|---|---|"]
        o += [f"| {x['id']} | {x['merged_into']} | {x['merge_reason']} |".replace("\n", " ") for x in M if x["merged_into"]]
    o += ["", "## Карточки"]
    for x in M:
        o += ["", f"### {x['id']}" + (f" → подпункт {x['merged_into']}" if x["merged_into"] else ""), "", f"**Формулировка.** {x['formulation']}", "", f"**Статус в реестре.** {x['register_status']}", "",
              "**Проверяемые утверждения.** " + _l(x["sub_claims"]), "", "**За.** " + _l(x["evidence_for"]), "", "**Против.** " + _l(x["evidence_against"]), "", *(["**Нейтральные сведения** о делах и судах: ни за, ни против. " + _l(x["neutral"]), ""] if x.get("neutral") else []),
              f"**Происхождение и независимость источников.** {x['source_independence']}", "", f"**Достаточность.** {x['sufficiency']}", "",
              f"**Подтверждается, если:** {x['confirm_if']}", "", f"**Опровергается, если:** {x['refute_if']}", "",
              "**Отсутствующие звенья.** " + _l(x["missing_links"]), "", "**Альтернативные объяснения.** " + _l(x["alternatives"]), "", "**Решающие документы.**", ""]
        o += [f"- (приоритет {d['priority']}, вероятность получения: {d['probability']}) {d['document']} — {d.get('where', '')}" for d in sorted(x["decisive_documents"], key=lambda d: d["priority"])]
        o += ["", f"**Преждевременное закрытие.** {x['premature_closure']}", "", f"**Рекомендация.** {x['recommended_status']}. {x['status_rationale']}"]
    return "\n".join(o) + "\n"


PLACES = {"main": "главный вопрос", "with": "часть вопроса", "closed": "закрыта", "side": "отложена"}


def overview(register):
    """Обзор «взгляд сверху»: каждая гипотеза реестра — ровно в одной теме и на одном месте; вердикт — краткая сводка статуса, а не вероятность."""
    o = load("overview"); ids = [h["id"] for h in register]; it = [x for t in o["themes"] for x in t["items"]]
    assert sorted(x["id"] for x in it) == sorted(ids), sorted(set(ids) ^ {x["id"] for x in it})
    assert all(x["verdict"] in o["verdicts"] and x["line"] for x in it) and all(set(d["resolves"]) <= set(ids) for d in o["documents"])
    P = o["places"]; assert set(P) == set(ids), sorted(set(P) ^ set(ids))
    assert all(p["place"] in PLACES and (p["place"] != "with" or P[p["under"]]["place"] != "with") for p in P.values())
    mg = merges()
    for x in it: x["merged_into"] = mg.get(x["id"], {}).get("into", ""); x["place"] = P[x["id"]]["place"]
    o["counts"] = {k: sum(x["verdict"] == k for x in it) for k in o["verdicts"]}
    o["place_counts"] = {k: sum(x["place"] == k for x in it) for k in PLACES}
    return o


def overview_report(o):
    n = sum(o["counts"].values()); V = o["verdicts"]; P = o["places"]; X = {x["id"]: x for t in o["themes"] for x in t["items"]}; J = ", ".join
    r = ["# Гипотезы: взгляд сверху", "", f"Состояние на {o['date']}, шаг {o['step']}. Сгенерировано из `code/history/state/overview.json`; подробные карточки — в [HYPOTHESIS_REVISION.md](HYPOTHESIS_REVISION.md), "
         "прежние выводы — в [HYPOTHESIS_OVERVIEW_ARCHIVE.md](HYPOTHESIS_OVERVIEW_ARCHIVE.md). Отметка у гипотезы кратко передаёт статус реестра и не является вероятностью.", "", "## Коротко", ""]
    r += [f"{i}. {x}" for i, x in enumerate(o["summary"], 1)]
    r += ["", "## Главные вопросы", ""]
    for i, x in enumerate(o["answers"], 1): r += [f"### {i}. {x['q']}", "", x["a"], "", f"На чём держится: {x['level']}. Записи: {J(x['claims'])}. Что изменит ответ: {x['refute']}.", ""]
    r += ["## Кто покупал акции банка и что известно о деньгах", "", "| Дата | Покупатель | Акции | Сумма | Кому деньги | Что известно о деньгах | Записи |", "|---|---|---|---|---|---|---|"]
    r += [f"| {c['date']} | {c['buyer']} | {c['shares']} | {c['amount']} | {c['money_to']} | {c['known']} | {J(c['claims'])} |" for c in o["chain"]]
    r += ["", "## Т. Кулибаев и акции банка: что и когда раскрыто", "", "Первый столбец — дата события, предпоследний — когда о нём стало известно. Позднее раскрытие назад не переносится.", "",
          "| Событие | Что показывает источник | Чего не показывает | Чем подтверждено | Раскрыто | Записи |", "|---|---|---|---|---|---|"]
    r += [f"| {c['date']} | {c['shows']} | {c['not_shows']} | {c['level']} | {c['disclosed']} | {J(c['claims'])} |" for c in o["timeline"]]
    r += ["", "## Откуда могли взяться деньги: соперничающие объяснения", "", "Ни одно не доказано. Объяснения не исключают друг друга: разные покупки могли оплатить по-разному.", "", "| Объяснение | За | Против | Какой документ решит | Записи |", "|---|---|---|---|---|"]
    r += [f"| {c['title']} | {' '.join(c['pro'])} | {' '.join(c['con'])} | {c['document']} | {J(c['claims'])} |" for c in o["rivals"]]
    r += ["", "## Какие документы решат больше всего", "", "| Документ | Где искать | Какие гипотезы решает |", "|---|---|---|"] + [f"| {d['document']} | {d['where']} | {J(d['resolves'])} |" for d in o["documents"]]
    r += ["", "## Где больше не искать", "", "| Направление | Почему |", "|---|---|"] + [f"| {a} | {b} |" for a, b in o["stop"]]
    r += ["", "## Слабые места самой работы", ""] + [f"- {x}" for x in o["weak"]]
    r += ["", "## Что исправлено в этом обзоре", ""] + [f"- {x}" for x in o["corrected"]] + ["", "С чем рецензент предлагал пойти дальше, но мы не согласились:", ""] + [f"- {x}" for x in o["not_taken"]]
    c = o["place_counts"]
    r += ["", "## Гипотезы по местам", "", f"Всего {n}: главных вопросов {c['main']}, частей других вопросов {c['with']}, закрыто {c['closed']}, отложено {c['side']}. Это порядок чтения. Ни одна гипотеза не удалена, каждую проверяем отдельно.", "",
          "### Главные вопросы", "", "| Гипотеза | Вопрос | Отметка | Коротко | Что входит |", "|---|---|---|---|---|"]
    under = lambda i: J(f"{k} ({V[X[k]['verdict']]})" for k, p in P.items() if p.get("under") == i) or "—"
    r += [f"| {i} | {p['question']} | {V[X[i]['verdict']]} | {X[i]['line']} | {under(i)} |" for i, p in P.items() if p["place"] == "main"]
    r += ["", "### Закрытые", "", "| Гипотеза | Почему | Отметка |", "|---|---|---|"] + [f"| {i} | {p['why']} | {V[X[i]['verdict']]} |" for i, p in P.items() if p["place"] == "closed"]
    keep = {}
    for i, p in P.items():
        if p.get("keep"): keep.setdefault(p["keep"], []).append(i)
    r += ["", "### Отложено, но помнить надо", "", "Эти гипотезы не отвечают на вопрос о деньгах, но в них есть факты, которые нельзя терять, в том числе доводы против наших версий.", "", "| Факт | Гипотезы |", "|---|---|"] + [f"| {k} | {J(v)} |" for k, v in keep.items()]
    r += ["", "## Счёт", "", "| Отметка | Гипотез |", "|---|---|"] + [f"| {V[k]} | {v} |" for k, v in o["counts"].items()] + [f"| всего | {n} |", "", "# Все гипотезы по темам", "", "Звёздочкой отмечены главные вопросы."]
    for i, t in enumerate(o["themes"], 1):
        r += ["", f"## {i}. {t['title']}", "", t["conclusion"], "", "| | Гипотеза | Отметка | Место | Коротко |", "|---|---|---|---|---|"]
        r += [f"| {'★' if x['core'] else ''} | {x['id']}{' (часть ' + x['merged_into'] + ')' if x['merged_into'] else ''} | {V[x['verdict']]} | {PLACES[x['place']]}{': ' + P[x['id']]['under'] if x['place'] == 'with' else ''} | {x['line']} |" for x in t["items"]]
    return "\n".join(r) + "\n"


def overview_archive(o):
    return "\n".join(["# Прежние выводы обзора", "", f"Это выводы, накопленные до шага 110. Они сохранены дословно для истории; действующие ответы — в [HYPOTHESIS_OVERVIEW.md](HYPOTHESIS_OVERVIEW.md). Часть формулировок там исправлена: выводы 1, 2, 3, 8, 12 и 18 были сильнее документов или устарели.", ""]
                     + [f"{i}. {x}" for i, x in enumerate(o["archive"], 1)]) + "\n"


def queue_report(Q, P):
    o = ["# Очередь исследовательских задач и журнал прогона", "", "Сгенерировано из `code/history/state/research_queue.json`, `progress_log.json`, `search_log.json`. Возобновление: взять открытые задачи с наименьшим номером приоритета.", "",
         "## Открытые задачи", "", "| ID | Приоритет | Задача | Гипотезы | Зачем |", "|---|---|---|---|---|"]
    for t in sorted((t for t in Q if t["status"] == "открыта"), key=lambda t: (t["priority"], t["id"])):
        o.append(f"| {t['id']} | {t['priority']} | {t['task']} | {', '.join(t.get('hypotheses', []))} | {t.get('why', '')} |".replace("\n", " "))
    o += ["", "## Закрытые, заблокированные и снятые задачи", "", "| ID | Статус | Задача | Итог |", "|---|---|---|---|"]
    for t in Q:
        if t["status"] != "открыта": o.append(f"| {t['id']} | {t['status']} | {t['task']} | {t.get('result', '')} |".replace("\n", " "))
    o += ["", "## Журнал проходов"]
    for p in P["passes"]:
        o += ["", f"### Проход {p['pass']} ({p['date']}; шаг {p.get('step', '—')})", ""]
        for k, t in (("tested", "Проверенные гипотезы"), ("documents", "Найденные и проверенные документы"), ("new_facts", "Новые факты"), ("status_changes", "Изменения статусов"), ("new_hypotheses", "Новые гипотезы"),
                     ("conflicts", "Противоречия"), ("unavailable", "Недоступные документы"), ("rechecked", "Повторно проверенные выводы"), ("next", "Следующие задачи")):
            v = p.get(k)
            if v: o.append(f"- **{t}:** " + (_l(v) if not isinstance(v, (int, str)) else str(v)))
    o += ["", "## Безрезультатные и заблокированные поиски", "", "Состояния различаются: `url_unavailable` — адрес не открылся; `no_result` — запрос ничего не дал; `document_absent` — есть основания считать, что документа в открытом доступе нет; `access_blocked` — доступ закрыт (не обходился).", "",
          "| Направление | Запрос / документ | Где | Состояние | Причина | Следующая стратегия |", "|---|---|---|---|---|---|"]
    for s in P["failed_searches"]:
        o.append(f"| {s.get('agent', '')} | {s['query']} | {s.get('where', '')} | {s['state']} | {s.get('reason', '')} | {s.get('next_strategy', '')} |".replace("\n", " "))
    return "\n".join(o) + "\n"


def leads_report(X):
    o = ["# Непроверенные указатели", "", "Сведения, полученные только из поисковой выдачи или пересказа, когда оригинал открыть не удалось. Это НЕ установленные факты: они не входят в `historical_claims.json`, не меняют статусы гипотез и служат адресами для следующей проверки. "
         "Сообщения прессы о предполагаемых нарушениях в указатели не включаются.", "", f"Всего указателей: {len(X)}; оригинал ещё не прочитан: {sum(x['verification'] == 'оригинал не прочитан' for x in X)}.", ""]
    hy = sorted({h for x in X for h in x["hypotheses"]})
    for h in hy:
        o += [f"## {h}", "", "| ID | Дата | Содержание | Чего не доказывает | Источник | Проверка |", "|---|---|---|---|---|---|"]
        for x in X:
            if h in x["hypotheses"]:
                s = x["source"]; o.append(f"| {x['id']} | {x.get('date') or '—'} | {x['statement']} | {x['limits']} | [{s['publisher']}, {s.get('date') or 'б. д.'}]({s['url']}) — {s.get('locator') or ''} | {x['verification']} |".replace("\n", " "))
        o.append("")
    return "\n".join(o) + "\n"


def tables_report(T):
    o = ["# Таблицы источников и использования средств", "", "Каждое ребро цепочки «происхождение средств → держатель → операция → получатель → актив» оценено отдельно: установлено / расчёт / сценарий / неизвестно. Пустое ребро не заполняется догадкой.", ""]
    for t in T:
        o += [f"## {t['title']} (шаг {t['step']})", "", t.get("note", ""), "", "| Дата | Источник средств | Держатель | Операция | Получатель | Актив | Сумма | Валюта | Статус ребра | Документ |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in t["rows"]:
            o.append("| " + " | ".join(str(r.get(k) or "—") for k in ("date", "source_of_funds", "holder", "operation", "recipient", "asset", "amount", "currency", "edge_status", "source")) + " |")
        o.append("")
    return "\n".join(o) + "\n"
