"""Как меняется центр сети, когда в неё входят новые отрасли. Условия записаны заранее: input/center_prereg_120.json.

Отрасль круга — связи, которые держатся только на записях этого круга. Убираем её и считаем места заново.
Место на путях зависит от того, что изучено: это не размер, не влияние и не контроль.
"""
import json, multiprocessing, os, pathlib, sys
import networkx as nx
H = pathlib.Path(__file__).parent; R = H.parents[1]; sys.path.insert(0, str(H))
import analyze as Z, metrics as T, model as M, schema as S
FOCUS = ("state_kz", "halyk", "kkb", "t_kulibayev", "almex"); PROJ = ("economic", "money", "ownership")

def table(es, proj):
    """Места по слою C: {субъект: [место, доля кратчайших путей]}."""
    b = T.betweenness(T.undirected(Z.graph(es, proj, "C"))); return {v: [i + 1, round(b[v], 4)] for i, v in enumerate(T.rank(b))}
def focus(t): return {v: t.get(v) for v in FOCUS}
def top(t, k=12): return [[v, *t[v]] for v in sorted(t, key=lambda v: t[v][0])[:k]]

def variants(edges, state, sectors):
    """Все заранее объявленные расчёты: полный, без каждой отрасли, без всех новых, до конца 2012 года, без государства."""
    every = set().union(*sectors.values()) if sectors else set()
    without = lambda ids: [e for e in edges if not (e["claim_ids"] and set(e["claim_ids"]) <= ids)]
    out = {"всё вместе": edges}
    for k in sorted(sectors): out["без отрасли: " + k] = without(set(sectors[k]))
    if every: out["без всех отраслей круга"] = without(every)
    out["только связи, показанные до конца 2012 года"] = [e for e in edges if any(y <= 2012 for y in M.years(e))]
    out["без государства"] = [e for e in edges if not {e["source_id"], e["target_id"]} & state]
    return out

def separate(edges, sectors):
    """Субъекты, известные только по записям круга, и сколько из них не соединены с самой большой частью сети."""
    every = set().union(*sectors.values()) if sectors else set(); es = M.version(M.project(edges, "economic"), "C"); U = nx.Graph((e["source_id"], e["target_id"]) for e in es)
    old = {x for e in es if not (e["claim_ids"] and set(e["claim_ids"]) <= every) for x in (e["source_id"], e["target_id"])}; new = set(U) - old
    parts = sorted(nx.connected_components(U), key=lambda c: (-len(c), min(c))); core = parts[0] if parts else set()
    return dict(new_subjects=len(new), new_outside_core=len(new - core), new_independent_parts=sum(1 for c in parts[1:] if c <= new), parts=len(parts), core_share=round(len(core) / len(U), 4) if len(U) else 0)

def verdict(runs, who="halyk"):
    """Правило из заранее записанных условий; считается только по всем экономическим связям."""
    main = runs["всё вместе"]["economic"]["focus"][who]; less = [r["economic"]["focus"][who] for k, r in runs.items() if k.startswith("без отрасли: ")]
    pos = lambda x: x[0] if x else 10**6
    if pos(main) > 5 and less and all(pos(x) > 5 for x in less): return "центральность банка — следствие отбора"
    if pos(main) <= 3 and all(pos(x) <= 3 for x in less): return "место банка устойчиво к составу отраслей"
    return "место банка зависит от состава изученных отраслей"

def order(runs, a="kkb", b="halyk", gap=0.01):
    """Кто из двух впереди. Порядок считаем показанным, только если разрыв не меньше gap и ни одна отрасль его не меняет."""
    share = lambda r, v: (r["economic"]["focus"][v] or [0, 0.0])[1]; d = {k: share(r, a) - share(r, b) for k, r in runs.items() if k == "всё вместе" or k.startswith("без отрасли: ")}; m = d["всё вместе"]
    if abs(m) < gap or any(x * m <= 0 for x in d.values()): return None
    return a if m > 0 else b

def margin(runs, o, name, a="kkb", b="halyk"):
    """Насколько прочен вывод о порядке: запас над порогом и порядок в расчёте без государства."""
    s = lambda r, v: 100 * (runs[r]["economic"]["focus"][v] or [0, 0.0])[1]; n = lambda x, k=1: f"{x:.{k}f}".replace(".", ","); m = "всё вместе"; w = "без государства"
    g = abs(s(m, a) - s(m, b)); f = a if s(w, a) > s(w, b) else b
    t = f" Разрыв сейчас — {n(g, 2)} пункта при пороге в один пункт. Если убрать государство, впереди {name[f]}: {n(max(s(w, a), s(w, b)))}% против {n(min(s(w, a), s(w, b)))}%."
    return t + (" Поэтому вывод о порядке непрочный: один новый документ может его изменить." if o and (g < 1.25 or f != o) else "")

_JOB = []
def _one(i):
    es, p = _JOB[i]; t = table(es, p); return dict(focus=focus(t), top=top(t), subjects=len(t))
def spread(jobs):
    """Независимые расчёты — на нескольких ядрах; порядок и числа те же, что подряд."""
    global _JOB
    _JOB = jobs
    if len(jobs) < 8 or "fork" not in multiprocessing.get_all_start_methods(): return [_one(i) for i in range(len(jobs))]
    with multiprocessing.get_context("fork").Pool(min(4, os.cpu_count() or 1)) as pool: return pool.map(_one, range(len(jobs)), chunksize=1)

def compute(edges, nodes, sectors):
    state = {n["id"] for n in nodes if n["type"] in Z.STATE}; V = variants(edges, state, sectors)
    res = iter(spread([(es, p) for es in V.values() for p in PROJ])); runs = {k: {p: next(res) for p in PROJ} for k in V}
    return dict(runs=runs, separate=separate(edges, sectors), verdict=verdict(runs), sectors={k: len(v) for k, v in sectors.items()})

def main():
    L = lambda n: json.loads((R / "data/graph" / n).read_text(encoding="utf-8")); p = H / "input/center_sectors.json"
    return compute(L("multigraph.json")["edges"], L("entities.json")["entities"], json.loads(p.read_text(encoding="utf-8")) if p.exists() else {})

def text(d, name, pre, later=()):
    """Отчёт reports/graph/18_CENTER.md; числа только из расчёта. later — следующие круги: (номер шага, расчёт, условия)."""
    p = lambda x: "нет в расчёте" if not x else f"{x[0]}-е, {100*x[1]:.1f}%".replace(".", ",")
    tab = lambda h, rows: "\n".join(["| " + " | ".join(h) + " |", "|" + "---|" * len(h), *("| " + " | ".join(r) + " |" for r in rows)])
    title = {"economic": "Все экономические связи", "money": "Только деньги", "ownership": "Только собственность"}
    base = pre["baseline"]; who = [name[v] for v in FOCUS]; out = ["# Как меняется центр сети, когда входят новые отрасли",
        f"Правила записаны до сбора данных. Число — место субъекта и доля кратчайших путей через него. **Вывод по записанному правилу: {d['verdict']}.**",
        "Это положение на путях в собранном графе, а не размер, не влияние и не контроль. Новая отрасль сама снижает доли старых центров, поэтому снижение не доказывает, что прежний вывод был ошибкой."]
    for q in PROJ:
        rows = [[f"До круга, шаг {base['step']}", *(p(base[q].get(v)) for v in FOCUS[1:])]] + [[k, *(p(r[q]["focus"][v]) for v in FOCUS[1:])] for k, r in d["runs"].items()]
        out += [f"## {title[q]}", tab(["Расчёт", *who[1:]], rows)]
    m = d["runs"]["всё вместе"]["economic"]["top"]; w = d["runs"]["без государства"]["economic"]["top"]
    out += ["## Первые двенадцать по всем экономическим связям", tab(["Место", "Всё вместе", "Доля", "Без государства", "Доля"], [[str(i + 1), name[a[0]], f"{100*a[2]:.1f}%".replace(".", ","), name[b[0]], f"{100*b[2]:.1f}%".replace(".", ",")] for i, (a, b) in enumerate(zip(m, w))])]
    s = d["separate"]; out += ["## Самостоятельные части", f"Новых субъектов, известных только по этому кругу: {s['new_subjects']}. Не соединены с самой большой частью сети: {s['new_outside_core']}. Полностью новых отдельных частей: {s['new_independent_parts']}. Мы не искали связи, чтобы присоединить их к банку; отсутствие связи в графе не доказывает, что её не было.",
        "## Как читать", "- Расчёт «до конца 2012 года» не включает связи без даты, поэтому его доли сравнивают только между собой.\n- «Без отрасли» убирает связи, которые держатся только на записях этой отрасли в этом круге. Прежние записи о ней остаются.\n- Проверка убирает только записи этого круга. Сбор начинался с Народного банка, и о банках собрано больше документов, чем о заводах. Поэтому устойчивость к отраслям не исключает перекоса самого собрания.\n- Условия: [center_prereg_120.json](../../code/graph/input/center_prereg_120.json)."]
    for step, x, pr in later:   # следующий круг: другие отрасли, то же правило
        b = pr["baseline"]; out += [f"## Круг шага {step}: другие отрасли", f"Правило прежнее, записано до сбора. **Вывод: {x['verdict']}.**"]
        if step != later[-1][0]: out += ["Места пересчитаны на нынешнем графе, поэтому в них вошли и записи следующих кругов."]
        if "order_rule" in pr: o = order(x["runs"]); out += [f"Кто второй после государства: {'впереди ' + name[o] if o else 'порядок двух банков не различается'}. Правило: {pr['order_rule']}" + margin(x["runs"], o, name)]
        for q in PROJ:
            out += [f"### {title[q]}", tab(["Расчёт", *who[1:]], [[f"До круга, шаг {b['step']}", *(p(b[q].get(v)) for v in FOCUS[1:])]] + [[k, *(p(r[q]["focus"][v]) for v in FOCUS[1:])] for k, r in x["runs"].items() if not k.startswith("только связи")])]
        s = x["separate"]; out += [f"Новых субъектов, известных только по этому кругу: {s['new_subjects']}. Не соединены с самой большой частью сети: {s['new_outside_core']}. Полностью новых отдельных частей: {s['new_independent_parts']}.", f"Условия: [center_prereg_{step}.json](../../code/graph/input/center_prereg_{step}.json)."]
    return "\n\n".join(out) + "\n"
