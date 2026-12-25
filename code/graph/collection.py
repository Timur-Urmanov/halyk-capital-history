"""Держится ли центральное место банка на том, что о нём прочитано больше. Условия записаны заранее: input/collection_prereg_121.json.

Четыре расчёта убирают то, что могло появиться из-за выбора темы. Место в сети — не размер, не влияние и не контроль.
"""
import collections, json, multiprocessing, os, pathlib, random, re, statistics, sys
H = pathlib.Path(__file__).parent; R = H.parents[1]; sys.path.insert(0, str(H))
import analyze as Z, center as CE, frontier as FR, metrics as T, model as M
OWN = re.compile(r"(?<![а-яё])народн\w+ (?:сберегательн\w+ )?банк\w*(?! кита)|(?<![а-яё])халык(?! сити)|halyk", re.I); BANK = ("almex", "halyk"); BANK_TABLES = {"ownership_snapshots", "historical_bank_shareholders"}
FIRST = 3923; SEED = 121; RUNS = 200; MIN = 5; PROJ = CE.PROJ; FOCUS = CE.FOCUS
LABEL = {"A": "без записей о банке", "B": "поровну документов у каждой группы", "C": "без документов, где банк назван издателем или в заголовке", "D": "только сбор без задания искать банк"}
number = lambda c: int(c[1:])

def without_bank_topic(edges, asset):
    """A: связь остаётся, если есть запись с другим объектом или не банковская таблица."""
    def keep(e):
        if e["claim_ids"]: return any(asset.get(c) not in BANK for c in e["claim_ids"])
        return bool(set(e["tables"]) - BANK_TABLES)
    return [e for e in edges if keep(e)]
def own_sources(sources): return {s["id"] for s in sources if OWN.search(f"{s.get('title') or ''} {s.get('publisher') or ''}")}
def without_own_sources(edges, own): return [e for e in edges if not e["evidence_ids"] or set(e["evidence_ids"]) - own]
def decentral(edges, first=FIRST): return [e for e in edges if any(number(c) >= first for c in e["claim_ids"])]

def documents(edges, of, root):
    """Документы каждой группы; перепечатки сведены к исходному документу."""
    d = collections.defaultdict(set)
    for e in edges:
        for c in {of[e["source_id"]], of[e["target_id"]]}: d[c] |= {root(s) for s in e["evidence_ids"]}
    return d
def equal_documents(edges, of, root, rnd, docs=None, k=None):
    """B: в каждой группе не больше K случайных документов; K — медиана по группам, где документов пять и больше."""
    docs = docs or documents(edges, of, root); k = k or cap(docs); left = {c: set(rnd.sample(sorted(d), k)) if len(d) > k else d for c, d in sorted(docs.items())}
    return [e for e in edges if not e["evidence_ids"] or any(root(s) in left[c] for c in {of[e["source_id"]], of[e["target_id"]]} for s in e["evidence_ids"])]
def cap(docs): return int(statistics.median(sorted(len(d) for d in docs.values() if len(d) >= MIN)))

def places(edges): return {p: CE.focus(CE.table(edges, p)) for p in PROJ}
_JOB = []
def _one(i): return places(_JOB[i])
def repeat(many):
    """Повторы независимы и считаются в нескольких процессах; порядок и числа от этого не зависят."""
    global _JOB
    _JOB = many
    if len(many) < 8 or "fork" not in multiprocessing.get_all_start_methods(): return [places(s) for s in many]
    with multiprocessing.get_context("fork").Pool(min(4, os.cpu_count() or 1)) as pool: return pool.map(_one, range(len(many)), chunksize=8)
def middle(rows):
    """Медиана и границы 10–90%; отсутствие в расчёте считается местом после последнего."""
    out = {}
    for p in PROJ:
        out[p] = {}
        for v in FOCUS:
            a = sorted(r[p][v][0] if r[p][v] else 10**6 for r in rows); s = sorted(r[p][v][1] if r[p][v] else 0.0 for r in rows); q = lambda x, f: x[min(len(x) - 1, int(f * len(x)))]
            out[p][v] = dict(place=int(statistics.median_low(a)), low=q(a, .1), high=q(a, .9), share=round(statistics.median(s), 4))
    return out
def rule(pos):
    """Правило из условий: pos = {A,B,C,D: место}."""
    if all(pos[x] <= 3 for x in "ABC") and pos["D"] <= 5: return "место не объясняется выбором темы"
    if all(pos[x] > 5 for x in "ABD"): return "место — следствие выбора темы"
    return "частично зависит от сбора"

def compute(edges, nodes, clusters, claims, sources, runs=RUNS):
    N = {n["id"]: n for n in nodes}; of = FR.contours(N, edges, clusters)[0]; ix = FR.source_index(sources); root = lambda s: ix.get(s, (s, False))[0]
    asset = {c["id"]: c["asset"] for c in claims}; eco = [e for e in edges if e["relation_type"] not in FR.WEAK]; docs = documents(eco, of, root); k = cap(docs); rnd = random.Random(SEED)
    sets = {"A": without_bank_topic(edges, asset), "C": without_own_sources(edges, own_sources(sources)), "D": decentral(edges)}
    many = [equal_documents(eco, of, root, rnd, docs, k) for _ in range(runs)]; res = {x: places(s) for x, s in sets.items()}; res["B"] = middle(repeat(many)); full = places(edges)
    at = lambda x, v: res["B"]["economic"][v]["place"] if x == "B" else (res[x]["economic"][v] or [10**6])[0]
    return dict(full=full, runs=res, edges=dict(full=len(edges), A=len(sets["A"]), B=int(statistics.median(map(len, many))), C=len(sets["C"]), D=len(sets["D"])), cap=k, repeats=runs, seed=SEED,
                verdict={v: rule({x: at(x, v) for x in "ABCD"}) for v in FOCUS[1:]}, places={v: {x: at(x, v) for x in "ABCD"} for v in FOCUS},
                falls={v: [x for x in "ABCD" if at(x, v) > (5 if x == "D" else 3)] for v in FOCUS[1:]})

def unstable(d, was):
    """У кого вывод хотя бы раз отличался от нынешнего."""
    return [v for v in FOCUS[1:] if any(q["verdict"][v] != d["verdict"][v] for q in was)]
def main():
    L = lambda n: json.loads((R / "data" / n).read_text(encoding="utf-8"))
    return compute(L("graph/multigraph.json")["edges"], L("graph/entities.json")["entities"], L("graph/clusters.json")["clusters"], L("history/historical_claims.json"), L("history/source_dependency.json")["sources"])
def text(d, name, pre, was=None):
    """Отчёт reports/graph/19_COLLECTION.md; числа только из расчёта."""
    pct = lambda x: f"{100*x:.1f}%".replace(".", ",")
    def cell(x):
        if not x: return "нет в расчёте"
        if isinstance(x, dict): return "нет в расчёте" if x["place"] >= 10**6 else f"{x['place']}-е ({x['low']}–{'нет' if x['high'] >= 10**6 else x['high']}), {pct(x['share'])}"
        return f"{x[0]}-е, {pct(x[1])}"
    tab = lambda h, rows: "\n".join(["| " + " | ".join(h) + " |", "|" + "---|" * len(h), *("| " + " | ".join(map(str, r)) + " |" for r in rows)])
    title = {"economic": "Все экономические связи", "money": "Только деньги", "ownership": "Только собственность"}; who = FOCUS
    out = ["# Не создан ли центр самим сбором", "Исследование начиналось с Народного банка, и о нём прочитано больше, чем о других. Эта проверка убирает из графа то, что могло появиться из-за выбора темы, и считает места заново. Правила записаны до расчётов.",
        "## Вывод по записанному правилу", tab(["Субъект", "Вывод", "Где место падает ниже порога"], [[name[v], d["verdict"][v], "; ".join(LABEL[x] for x in d["falls"][v]) or "нигде"] for v in FOCUS[1:]]),
        "Порог: третье место в расчётах A, B и C, пятое в расчёте D. Вывод «следствие выбора темы» относится к месту в сети, а не к сделкам и долям: записанные факты от него не меняются.",
        "## Что убирали", tab(["Расчёт", "Что осталось", "Связей"], [["полный граф", "всё", d["edges"]["full"]], *[[x, LABEL[x], d["edges"][x]] for x in "ABCD"]]),
        f"В расчёте B каждой группе случайно оставляли не больше {d['cap']} документов, {d['repeats']} раз; показаны среднее по порядку место и границы, в которые попали 80% повторов."]
    if was:   # тот же расчёт на прежних графах: вывод надёжен, только если ни разу не менялся
        was = [was] if isinstance(was, dict) else was; pl = lambda x: "нет" if x >= 10**6 else f"{x}-е"; row = lambda q, v: ", ".join(pl(q["places"][v][x]) for x in "ABCD"); w = unstable(d, was)
        out += ["## Насколько вывод устойчив", "Тот же расчёт на прежних графах и на нынешнем. Порядок мест: A, B, C, D.", tab(["Субъект", *(z for q in was for z in (f"Шаг {q['step']}", "Вывод тогда")), "Сейчас", "Вывод сейчас"], [[name[v], *(z for q in was for z in (row(q, v), q["verdict"][v])), row(d, v), d["verdict"][v]] for v in FOCUS[1:]]),
            ("Вывод менялся: " + ", ".join(name[v] for v in w) + ". Место стоит на границе порога, поэтому вывод здесь ненадёжен, каким бы ни был последний расчёт; надёжен только сам разброс мест.") if w else "Выводы не менялись."]
    for p in PROJ: out += [f"## {title[p]}", tab(["Расчёт", *(name[v] for v in who)], [["полный граф", *(cell(d["full"][p][v]) for v in who)], *[[x + ": " + LABEL[x], *(cell(d["runs"][x][p][v]) for v in who)] for x in "ABCD"]])]
    out += ["## Чего эта проверка не доказывает", "\n".join("- " + c for c in pre["caveats"])]
    return "\n\n".join(out) + "\n"
if __name__ == "__main__": print(json.dumps(main(), ensure_ascii=False, indent=1))
