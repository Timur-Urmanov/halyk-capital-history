"""Расчёты шага 113: показатели, устойчивость, время, секторы, аномалии. Правила — prereg.json."""
import collections, itertools, json, math, pathlib, random, re, statistics
import networkx as nx
import ingest as I, metrics as T, model as M, schema as S
HERE = pathlib.Path(__file__).resolve().parent; P = json.loads((HERE / "prereg.json").read_text(encoding="utf-8")); SEEDS = P["seeds"]
LEGAL = {"bank", "company", "holding", "fund", "foreign_company", "asset", "association"}; STATE = {"state", "foreign_state", "ifi"}; PEOPLE = {"person", "family"}
RATE = {1994: 35.5, 1995: 61.0, 1996: 67.3, 1997: 75.4, 1998: 78.3, 1999: 119.5, 2000: 142.1, 2001: 146.7, 2002: 153.3, 2003: 149.6, 2004: 136.0, 2005: 132.9, 2006: 126.1, 2007: 122.6, 2008: 120.3, 2009: 147.5, 2010: 147.4, 2011: 146.6, 2012: 149.1, 2013: 152.1, 2014: 179.2}

def pairs(es, money=False):
    """Вес пары — число разных первоисточников по всем её записям, а не сумма по датам."""
    w = collections.defaultdict(set)
    for e in es: w[M.flow(e) if money else (e["source_id"], e["target_id"])] |= {M.root(x) for x in e["evidence_ids"]} or {e["id"]}
    return [(a, b, len(r)) for (a, b), r in w.items()]
def graph(es, proj, ver): return T.digraph(pairs(M.project(M.version(es, ver), proj), proj == "money"))
def usd(e):
    """Сумма в млн долларов по среднегодовому курсу; None, если валюта или год неизвестны."""
    a, c, y = e["amount"], (e["currency"] or "").lower(), (e["transaction_date"] or e["date_from"])[:4]
    if a is None or not c: return None
    k = 1e-6 if not re.search(r"млн|млрд|тыс", c) else 1e3 if "млрд" in c else 1e-3 if "тыс" in c else 1
    if "usd" in c or "долл" in c or "$" in c: return round(a * k, 3)
    if (e["transaction_date"] or e["date_from"])[:7] == "1999-12" and re.search("kzt|₸|тенге", c): return round(a * k / 138.2, 3)   # за 1999 год тенге подешевел в полтора с лишним раза, среднегодовой курс для декабря не годится
    if ("kzt" in c or "₸" in c or "тенге" in c) and y.isdigit() and int(y) in RATE: return round(a * k / RATE[int(y)], 3)
    return None

FORM = re.compile(r"^(ТОО|ОАО|ЗАО|АО|АК|НАК|НК|СП|ПК|Фирма|Корпорация|Банк|банк|Фонд)\s+")
def studied(g):
    """Изученность: сколько разных записей говорит о субъекте — тексты реестра и записи прочих таблиц."""
    txt = {k: (c["note"] or "") + " " + (c["seller"] or "") + " " + (c["buyer"] or "") for k, c in I.CLAIMS.items()}; out = {}; seen = collections.defaultdict(set)
    for e in g["edges"]:
        k = set(e["claim_ids"]) | {x for x in e["event_ids"] if not x.startswith(("text:", "claim:"))} or set(e["evidence_ids"])
        for v in (e["source_id"], e["target_id"]): seen[v] |= k
    for n in g["nodes"]:
        a = {x.strip("«» ") for x in [n["name"], *n["original_names"]]}; a = {FORM.sub("", x).strip("«» ") if n["type"] not in ("person", "family") else x for x in a}; a = sorted({x for x in a if 4 <= len(x) <= 60}, key=len)
        stem = [x for x in a if not any(y != x and y in x for y in a)]
        r = re.compile("|".join(r"\b" + re.escape(x) + (r"\b" if n["type"] in ("person", "family") and " " not in x else "") if not (n["type"] == "person" and " " in x and len(x) > 7) else r"\b" + re.escape(x[:-1]) for x in stem)) if stem else None
        need = [x[:-1] if n["type"] == "person" else x for x in stem]   # быстрый отбор подстрокой, затем точное выражение
        out[n["id"]] = len(seen[n["id"]] | ({k for k, t in txt.items() if any(x in t for x in need) and r.search(t)} if r else set()))
    return out

def all_metrics(es): return {p: {v: T.table(graph(es, p, v), p in ("ownership", "money")) for v in "ABCD"} for p in M.PROJ}, {p: {v: T.structure(graph(es, p, v)) for v in "ABCD"} for p in M.PROJ}

def by_kind(g):
    """Отдельно люди, юридические лица, государство. Люди соединены напрямую или через одну организацию в один год."""
    kind = {n["id"]: n["type"] for n in g["nodes"]}; es = M.version(M.project(g["edges"], "all"), "C"); out = {}
    for name, ks in (("юридические лица", LEGAL), ("государство", STATE)):
        D = T.digraph((e["source_id"], e["target_id"], e["independent_sources"]) for e in es if kind[e["source_id"]] in ks and kind[e["target_id"]] in ks); out[name] = dict(structure=T.structure(D), nodes=T.table(D))
    pp = [(e["source_id"], e["target_id"], e["independent_sources"]) for e in es if kind[e["source_id"]] in PEOPLE and kind[e["target_id"]] in PEOPLE]; mem = collections.defaultdict(set)
    for e in es:
        if kind[e["source_id"]] in PEOPLE and kind[e["target_id"]] in LEGAL and e["relation_type"] in S.OWNERSHIP | {"manage", "control"}:
            for y in M.years(e): mem[e["target_id"], y].add(e["source_id"])
    co = collections.Counter(); 
    for (_, y), s in mem.items():
        for a, b in itertools.combinations(sorted(s), 2): co[a, b] = 1
    D = T.digraph(pp + [(a, b, 1) for a, b in co]); out["люди"] = dict(structure=T.structure(D), nodes=T.table(D), direct=len({x[:2] for x in pp}), through_org=len(co)); return out

def stability(g, known):
    """Слои A, B, C (D в этом разрезе равен C), потеря 20% связей, удаление источников, случайные графы, другой способ записи сделки."""
    V = "ABC"; es = M.project(g["edges"], "economic"); bt = {v: T.betweenness(T.undirected(T.digraph(pairs(M.version(es, v))))) for v in V}; order = {v: T.rank(bt[v]) for v in V}; top = {v: order[v][:15] for v in V}; pos = {v: {x: i + 1 for i, x in enumerate(order[v])} for v in V}
    C = M.version(es, "C"); rng = random.Random(SEEDS[0]); drops = collections.Counter(); reps = 200
    for _ in range(reps): drops.update(T.rank(T.betweenness(T.undirected(T.digraph(pairs(rng.sample(C, round(.8 * len(C))))))), 15))
    src = collections.Counter(s for e in C for s in {M.root(x) for x in e["evidence_ids"]}); big = [s for s, _ in sorted(src.items(), key=lambda x: (-x[1], x[0]))[:40]]; loo = collections.Counter(); worst = []
    for s in big:
        left = [e for e in C if not e["evidence_ids"] or any(M.root(x) != s for x in e["evidence_ids"])]; b = T.betweenness(T.undirected(T.digraph(pairs(left)))); tt = T.rank(b, 15); loo.update(tt)
        worst.append(dict(source=s, edges_supported=src[s], edges_lost=len(C) - len(left), left_top15=sorted(set(top["C"]) - set(tt)), spearman=T.spearman(bt["C"], b)))
    def alone(xs): b = T.betweenness(T.undirected(T.digraph(pairs(xs)))); return {x: i + 1 for i, x in enumerate(T.rank(b)) if b[x] > 0}
    inn = lambda a, b: [e for e in C if any(a <= y <= b for y in M.years(e))]; early, late = alone(inn(1996, 2004)), alone(inn(2005, 2026)); outside = alone([e for e in C if not (e["claim_ids"] and all(I.CLAIMS[k]["asset"] in ("halyk", "almex") for k in e["claim_ids"]))]); tables = alone([e for e in C if set(e["tables"]) - {"claims_text"}]); alt = alone(M.version(M.project(g["edges"], "economic", "sale"), "C"))
    U = T.undirected(T.digraph(pairs(C))); ex, meta = T.excess(U, P["null_graphs"]); rows = []
    for v in sorted({x for tt in top.values() for x in tt} | {x for x, r in ex.items() if r["q"] <= .05}):
        n_in = sum(v in top[q] for q in V); d, l = drops[v] / reps, loo[v] / len(big); e = ex.get(v, {})
        rows.append(dict(id=v, ranks={q: pos[q].get(v) for q in V}, betweenness=round(bt["C"].get(v, 0), 5), versions_in_top15=n_in, share_after_20pct_loss=round(d, 3), share_after_source_loss=round(l, 3), stable=n_in >= 2 and v in top["C"] and d >= .8 and l >= .8, records=known.get(v, 0),
                         expected_by_degree=e.get("expected"), p=e.get("p"), q=e.get("q"), above_random=bool(e) and e["q"] <= .05, rank_1996_2004=early.get(v), rank_2005_2026=late.get(v), rank_without_halyk_records=outside.get(v), rank_tables_only=tables.get(v), rank_other_deal_form=alt.get(v)))
    rows.sort(key=lambda r: (not r["stable"], r["ranks"]["C"] or 9999)); null = []
    for s in SEEDS: H = T.rewired(U, s); null.append(dict(seed=s, modularity=round(T.modularity(H, T.leiden(H, s)), 4)))
    return dict(repeats=reps, sources_removed=len(big), rows=rows, spearman={f"{a}–{b}": T.spearman(bt[a], bt[b]) for a, b in itertools.combinations(V, 2)}, sources=sorted(worst, key=lambda x: (x["spearman"] or 0, -x["edges_supported"]))[:15], studied_vs_betweenness=T.spearman(bt["C"], known), random_graphs=meta, null=null, observed=dict(top1=round(max(bt["C"].values()), 4), modularity=round(T.modularity(U, T.leiden(U, SEEDS[0])), 4)),
                overlap_top15_other_deal_form=len(set(top["C"]) & {x for x, i in alt.items() if i <= 15}), overlap_top15_tables_only=len(set(top["C"]) & {x for x, i in tables.items() if i <= 15}), overlap_top15_late=len(set(top["C"]) & {x for x, i in late.items() if i <= 15}))

def clusters(g):
    """Группа устойчива, если каждая из трёх проверок не ниже 0,6: другие зёрна, слой B, потеря 20% связей."""
    es = M.project(g["edges"], "economic"); parts = {}; mean = lambda c, ps, keep=None: statistics.fmean(max(T.jaccard(c & keep if keep is not None else c, s) for s in T.sets(p)) for p in ps); big = lambda U: U.subgraph(max(nx.connected_components(U), key=len)).copy()
    for v in "ABC": U = big(T.undirected(T.digraph(pairs(M.version(es, v))))); parts[v] = dict(U=U, leiden=[T.leiden(U, s) for s in SEEDS], louvain=[T.louvain(U, s) for s in SEEDS])
    U = parts["C"]["U"]; runs = parts["C"]["leiden"]; bi = max(range(len(runs)), key=lambda i: (round(T.modularity(U, runs[i]), 9), -i)); best, rest = runs[bi], runs[:bi] + runs[bi + 1:]
    def loss(W, s): r = random.Random(s); H = nx.Graph(); H.add_nodes_from(W.nodes); H.add_edges_from(r.sample(sorted(W.edges(data=True), key=lambda e: e[:2]), round(.8 * W.number_of_edges()))); return T.leiden(H, s)
    lost = [loss(U, s) for s in SEEDS]; out = []
    for i, c in enumerate(x for x in T.sets(best) if len(x) >= 4):
        jr, jl, jd = mean(c, rest), mean(c, parts["C"]["louvain"]), mean(c, lost); keep = set(parts["B"]["U"]); jb = mean(c, parts["B"]["leiden"], keep) if c & keep else 0.0; sub = U.subgraph(c); cut = sum(1 for a, b in U.edges if (a in c) != (b in c))
        out.append(dict(id=f"K{i+1:02d}", size=len(c), members=sorted(c, key=lambda v: (-sub.degree(v), v)), jaccard_runs=round(jr, 3), jaccard_louvain=round(jl, 3), jaccard_version_B=round(jb, 3), jaccard_loss20=round(jd, 3), mean=round(min(jr, jb, jd), 3), stable=min(jr, jb, jd) >= .6, inner_edges=sub.number_of_edges(), cut_edges=cut))
    null = []
    for s in SEEDS[:5]:   # то же правило без слоя B на случайных графах
        H = T.rewired(U, s); H = big(H); r0, more, ls = T.leiden(H, s), [T.leiden(H, q) for q in SEEDS if q != s], [loss(H, q) for q in SEEDS]; cs = [c for c in T.sets(r0) if len(c) >= 4]; null.append(dict(seed=s, groups=len(cs), pass_runs=sum(mean(c, more) >= .6 for c in cs), pass_runs_and_loss=sum(min(mean(c, more), mean(c, ls)) >= .6 for c in cs)))
    of = {v: k["id"] for k in out for v in k["members"]}; br = collections.defaultdict(list)
    for e in M.version(es, "C"):
        a, b = of.get(e["source_id"]), of.get(e["target_id"])
        if a and b and a != b: br[tuple(sorted((a, b)))].append(e["id"])
    leaf = {v for v, d in U.degree if d == 1}; wb = [tuple(sorted(x)) for x in nx.bridges(U)]
    return dict(clusters=out, links=[dict(a=a, b=b, edges=sorted(x), count=len(x)) for (a, b), x in sorted(br.items(), key=lambda x: (-len(x[1]), x[0]))], modularity={v: dict(leiden=round(statistics.fmean(T.modularity(parts[v]["U"], p) for p in parts[v]["leiden"]), 4), louvain=round(statistics.fmean(T.modularity(parts[v]["U"], p) for p in parts[v]["louvain"]), 4)) for v in parts}, null_rule=null,
                bridges_total=len(wb), bridges_to_single_link_subject=sum(a in leaf or b in leaf for a, b in wb), graph_bridges_between_clusters=sorted([a, b] for a, b in wb if of.get(a) and of.get(b) and of.get(a) != of.get(b)))

def timeline(g):
    """Годовые срезы без переноса поздних связей назад."""
    kind = {n["id"]: n["type"] for n in g["nodes"]}; sec = {n["id"]: n.get("sector") or "не указан" for n in g["nodes"]}; es = M.version(M.project(g["edges"], "all"), "C"); act = collections.defaultdict(list)
    for e in es:
        for y in M.years(e): act[y].append(e)
    out = []
    for y in sorted(act):
        ec = [e for e in act[y] if e["relation_type"] in S.ECONOMIC]
        if not ec: continue
        D = T.digraph(pairs(ec)); U = T.undirected(D); b = T.betweenness(U); s = T.structure(D); deg = dict(U.degree)
        out.append(dict(year=y, edges=len(ec), nodes=len(U), weak_components=s["weak_components"], largest_share=s["largest_share"], new_edges=sum(e["date_from"][:4] == str(y) for e in ec), relations=dict(sorted(collections.Counter(S.RELATIONS[e["relation_type"]][1] for e in ec).items())), sectors=dict(sorted(collections.Counter(sec[v] for v in U).items())),
                        top_betweenness=[[v, round(b[v], 4)] for v in T.rank(b, 8) if b[v] > 0], top_degree=[[v, deg[v]] for v in T.rank(deg, 8)], foreign=sum(kind[v] == "foreign_company" for v in U), privatization=sum(e["relation_type"] == "privatization" for e in ec), degree_gini=T.gini(list(deg.values()))))
    ys = [r for r in out if 1991 <= r["year"] <= 2024]; fam = sorted({k for r in ys for k in r["relations"]}); X = [[r["relations"].get(f, 0) / r["edges"] for f in fam] for r in ys]
    def cost(i, j): m = [statistics.fmean(c) for c in zip(*X[i:j])]; return sum((x - k) ** 2 for r in X[i:j] for x, k in zip(r, m))
    n = len(X); best = {}
    for k in range(1, 8):
        dp = {(0, 0): (0.0, ())}
        for q in range(1, k + 1):
            for j_ in range(1, n + 1):
                c = [(dp[q - 1, i][0] + cost(i, j_), dp[q - 1, i][1] + (i,)) for i in range(j_) if (q - 1, i) in dp and j_ - i >= 3]
                if c: dp[q, j_] = min(c)
        if (k, n) in dp: rss, cut = dp[k, n]; best[k] = ((N := n * len(fam)) * math.log(rss / N + 1e-12) + (k * len(fam) + k - 1) * math.log(N), cut)
    k = min(best, key=lambda q: best[q][0]); cut = list(best[k][1]) + [n]
    return dict(years=out, periods=[dict(start=ys[a]["year"], end=ys[b - 1]["year"], relations={f: round(statistics.fmean(X[i][q] for i in range(a, b)), 3) for q, f in enumerate(fam)}, edges=sum(ys[i]["new_edges"] for i in range(a, b))) for a, b in zip(cut, cut[1:])], period_choice={str(q): round(v[0], 1) for q, v in best.items()})

def sectors(g):
    sec = {n["id"]: n.get("sector") for n in g["nodes"]}; kind = {n["id"]: n["type"] for n in g["nodes"]}; out = {}
    for v in "BC":
        es = M.version(M.project(g["edges"], "economic"), v); m = collections.Counter((sec[e["source_id"]], sec[e["target_id"]]) for e in es if sec[e["source_id"]] and sec[e["target_id"]]); U = T.undirected(T.digraph(pairs(es))); K = U.subgraph([x for x in U if sec[x]]).copy()
        out[v] = dict(matrix=[dict(source=a, target=b, edges=k) for (a, b), k in sorted(m.items(), key=lambda x: (-x[1], x[0]))], assortativity_sector=T.assortativity(K, {x: sec[x] for x in K}), assortativity_type=T.assortativity(U.copy(), {x: kind[x] for x in U}), known_sector_share=round(len(K) / len(U), 3))
    return out

def concentration(g):
    es = M.version(g["edges"], "C"); out = []
    for r in S.RELATIONS:
        x = [e for e in es if e["relation_type"] == r]
        if len(x) < 5: continue
        d = collections.Counter(v for e in x for v in (e["source_id"], e["target_id"])); n = sum(d.values()); out.append(dict(relation=r, edges=len(x), subjects=len(d), gini=T.gini(list(d.values())), top=[[v, k] for v, k in sorted(d.items(), key=lambda t: (-t[1], t[0]))[:5]], top5_share=round(sum(sorted(d.values())[-5:]) / n, 3)))
    return out

def objects(g):
    """Проданный объект ребра. Метка «almex» — тема записи, а не предмет сделки; без предмета сделка в правила о цене не входит."""
    ids = {a: n["id"] for n in g["nodes"] for a in n["original_names"]}
    def f(e):
        if e["relation_type"] == "acquire": return e["target_id"]
        if e["relation_type"] == "issue": return e["source_id"]
        a = e["asset"]; return None if not a or a == "almex" else ids.get(I.ASSET[a]["name"], a) if a in I.ASSET else ids.get(a.removeprefix("elite:"), a.removeprefix("elite:"))
    return f
def month(s): m = re.match(r"(\d{4})-?(\d\d)?", s or ""); return int(m[1]) * 12 + (int(m[2]) - 1 if m[2] else 6) if m else None
def anomalies(g, st, known):
    """Поводы для проверки, а не нарушения. Обычные объяснения добавляет input/anomaly_notes.json."""
    es = M.version(M.project(g["edges"], "economic"), "C"); name = {n["id"]: n.get("label") or n["name"] for n in g["nodes"]}; kind = {n["id"]: n["type"] for n in g["nodes"]}; out = []
    obj = objects(g); add = lambda rule, key, what, ids, **k: out.append(dict(rule=rule, key=f"{rule}:{key}", what=what, edges=sorted(set(ids)), **k)); inc = collections.defaultdict(list)
    for e in es: inc[e["source_id"]].append(e); inc[e["target_id"]].append(e)
    b = T.betweenness(T.undirected(T.digraph(pairs(es)))); t50 = T.rank(b, 50); med = statistics.median(known.get(v, 0) for v in t50)
    for i, v in enumerate(t50[:15]):
        if known.get(v, 0) < med: add("broker", v, f"{name[v]}: место {i+1} по посредничеству при {known.get(v,0)} записях (медиана первых 50 — {med:g})", [e["id"] for e in inc[v]], subjects=[v])
    for v, xs in sorted(inc.items()):
        if kind[v] not in LEGAL: continue
        born = [month(e["date_from"]) for e in xs if e["relation_type"] == "found" and e["target_id"] == v and len(e["date_from"]) >= 4]; deals = [e for e in xs if e["relation_type"] in ("sale", "acquire", "privatization", "issue") and month(e["date_from"])]
        if born and [e for e in deals if 0 <= month(e["date_from"]) - min(born) <= 24]: add("short_lived", v, f"{name[v]}: участвует в сделке не позже чем через два года после учреждения", [e["id"] for e in deals if 0 <= month(e["date_from"]) - min(born) <= 24], subjects=[v])
    val = collections.defaultdict(list)
    for e in es:
        u = usd(e); p = e["ownership_pct"]
        if e["relation_type"] in ("acquire", "sale", "privatization") and u and p and p >= 1 and month(e["date_from"]) and obj(e): val[obj(e)].append((month(e["date_from"]), u / p * 100, e))
    for a, xs in sorted(val.items(), key=lambda t: str(t[0])):
        xs.sort(key=lambda x: (x[0], x[2]["id"])); seen = set()
        for (m1, v1, e1), (m2, v2, e2) in itertools.combinations(xs, 2):
            if 0 < m2 - m1 <= 24 and (min(len(e1["date_from"]), len(e2["date_from"])) >= 7 or e1["date_from"][:4] != e2["date_from"][:4]) and max(v1, v2) > 3 * min(v1, v2) and (m1, m2) not in seen: seen.add((m1, m2)); add("price_jump", f"{a}:{e1['date_from']}:{e2['date_from']}", f"{I.ASSET[a]['name'] if a in I.ASSET else name.get(a, a)}: цена в пересчёте на 100% {v1:.0f} → {v2:.0f} млн долларов, {e1['date_from']} → {e2['date_from']}", [e1["id"], e2["id"]], subjects=[])
    own = [e for e in es if e["relation_type"] in ("own", "beneficial", "acquire", "control")]; D = nx.DiGraph(); D.add_edges_from((e["source_id"], e["target_id"]) for e in own); ed = collections.defaultdict(list)
    for e in own: ed[e["source_id"], e["target_id"]].append(e)
    for c in sorted((c[(k := c.index(min(c))):] + c[:k] for c in nx.simple_cycles(D, length_bound=6)), key=lambda c: (len(c), c)):
        k = c.index(min(c)); c = c[k:] + c[:k]; hops = [ed[x, y] for x, y in zip(c, c[1:] + c[:1])]; common = set.intersection(*[{y for e in h for y in M.years(e)} for h in hops])
        add("cycle", "→".join(c), " → ".join(name[x] for x in c + c[:1]) + (f"; годы, когда показаны все звенья: {min(common)}–{max(common)}" if common else "; общего года у звеньев нет — круг только в накопленном графе"), [e["id"] for h in hops for e in h], subjects=list(c), simultaneous=bool(common))
    ch = collections.defaultdict(list)
    for e in es:
        if e["relation_type"] in ("acquire", "sale", "privatization", "issue") and len(e["date_from"]) == 10 and obj(e): ch[obj(e)].append(e)
    from datetime import date
    for a, xs in sorted(ch.items(), key=lambda t: str(t[0])):
        xs.sort(key=lambda e: (e["date_from"], e["id"])); best = []
        for i in range(len(xs)):
            w = [e for e in xs[i:] if (date.fromisoformat(e["date_from"]) - date.fromisoformat(xs[i]["date_from"])).days <= 31]
            if len({e["date_from"] for e in w}) >= 2 and len(w) >= 3 and len(w) > len(best): best = w
        if best: add("sync_change", a, f"{I.ASSET[a]['name'] if a in I.ASSET else name.get(a, a)}: {len(best)} записей об изменении держателей, {best[0]['date_from']} — {best[-1]['date_from']}", [e["id"] for e in best], subjects=[])
    done = set()
    for e in sorted(es, key=lambda e: (-(usd(e) or 0), e["id"])):
        if e["relation_type"] not in ("sale", "acquire", "privatization") or (usd(e) or 0) < 10 or not month(e["date_from"]): continue
        v = e["source_id"] if e["relation_type"] == "acquire" else e["target_id"]; key = (v, e["date_from"][:4], round(usd(e)))
        if key in done or kind[v] in STATE or v in P["state_owned"]: continue
        done.add(key); m = month(e["date_from"]); got = [x for x in inc[v] if month(x["date_from"]) is not None and 0 <= m - month(x["date_from"]) <= 36 and M.flow(x)[1] == v and x["relation_type"] in S.MONEY and x["id"] != e["id"]]; s = sum(usd(x) or 0 for x in got)
        if s < usd(e) / 2: add("funding_gap", f"{v}:{e['date_from']}:{round(usd(e))}", f"{name[v]}: покупка {usd(e):.0f} млн долларов, {e['date_from']}; в графе за три года найдено поступлений {s:.0f} млн", [e["id"]] + [x["id"] for x in got], subjects=[v], price_usd_m=usd(e), found_usd_m=round(s, 1))
    return out

def more_anomalies(g, cl):
    """Правила из дополнения к prereg.json."""
    es = M.version(g["edges"], "C"); name = {n["id"]: n.get("label") or n["name"] for n in g["nodes"]}; kind = {n["id"]: n["type"] for n in g["nodes"]}; sec = {n["id"]: n.get("sector") for n in g["nodes"]}; of = {v: k["id"] for k in cl["clusters"] for v in k["members"]}; out = []
    add = lambda rule, key, what, ids, subj: out.append(dict(rule=rule, key=f"{rule}:{key}", what=what, edges=sorted(set(ids)), subjects=subj)); own = collections.defaultdict(list)
    for e in es:
        if e["relation_type"] in ("own", "beneficial", "acquire") and kind[e["target_id"]] in LEGAL and e["date_from"][:4].isdigit(): own[e["target_id"]].append(e)
    for v, xs in sorted(own.items()):
        ys = sorted({y for e in xs for y in M.years(e)})
        if len(xs) < 3: continue
        for a, b in zip(ys, ys[1:]):
            if b - a >= 3: add("history_gap", f"{v}:{a}-{b}", f"{name[v]}: между {a} и {b} годом владельцы не показаны ни одной записью", [e["id"] for e in xs if a in M.years(e) or b in M.years(e)], [v])
    head = collections.defaultdict(list)
    for e in es:
        if e["relation_type"] in ("manage", "control") and kind[e["source_id"]] in PEOPLE and kind[e["target_id"]] in LEGAL and e["date_from"]: head[e["source_id"]].append(e)
    def overlap(a, b):
        """Периоды точно пересекаются: общая дата с точностью до месяца либо не меньше полного общего года."""
        lo, hi = max(a["date_from"], b["date_from"]), min(a["date_to"] or a["date_from"], b["date_to"] or b["date_from"])
        return (len(lo) >= 7 and len(hi) >= 7 and lo <= hi) or int(hi[:4]) - int(lo[:4]) >= 2 or (len(lo) >= 7) != (len(hi) >= 7) and int(lo[:4]) < int(hi[:4])
    for p, xs in sorted(head.items()):
        hit = [(a, b) for a, b in itertools.combinations(xs, 2) if a["target_id"] != b["target_id"] and overlap(a, b) and ((sec[a["target_id"]] and sec[b["target_id"]] and sec[a["target_id"]] != sec[b["target_id"]]) or (of.get(a["target_id"]) and of.get(b["target_id"]) and of[a["target_id"]] != of[b["target_id"]]))]
        if hit: o = sorted({e["target_id"] for h in hit for e in h}, key=lambda x: name[x]); ys = [int(max(a["date_from"], b["date_from"])[:4]) for a, b in hit]; add("shared_head", p, f"{name[p]}: {min(ys)}–{max(ys)}, одновременно " + ", ".join(name[x] for x in o[:8]) + (f" и ещё {len(o)-8}" if len(o) > 8 else ""), [e["id"] for h in hit for e in h], [p, *o[:12]])
    buy, sell = collections.defaultdict(list), collections.defaultdict(list)
    for e in es:
        m = month(e["date_from"]); 
        if m is None: continue
        if e["relation_type"] == "acquire": buy[e["source_id"], e["target_id"]].append((m, e))
        elif e["relation_type"] in ("sale", "privatization") and e["asset"]: buy[e["target_id"], e["asset"]].append((m, e)); sell[e["source_id"], e["asset"]].append((m, e))
    res = collections.defaultdict(dict)
    for (v, a), ss in sell.items():
        for m2, e2 in ss:
            for m1, e1 in buy.get((v, a), []):
                if 0 < m2 - m1 <= 36 and kind[v] not in STATE: res[v][a] = (e1, e2)
    for v, d in sorted(res.items()):
        if len(d) >= 2: add("repeat_intermediary", v, f"{name[v]}: купил и в пределах трёх лет продал {len(d)} объекта: " + ", ".join(I.ASSET[a]["name"] if a in I.ASSET else a.removeprefix("elite:") for a in sorted(d)), [e["id"] for p in d.values() for e in p], [v])
    for e in g["edges"]:
        if e["relation_type"] == "address": add("address", e["id"], f"{name[e['source_id']]} и {name[e['target_id']]}: общий адрес" + (f", {e['date_from']}" if e["date_from"] else ""), [e["id"]], [e["source_id"], e["target_id"]])
    return out

def time_order(g, reps=500):
    """Сколько раз у одного субъекта поступление денег предшествует покупке; сравнение со случайными датами."""
    raw = [e for e in M.project(M.version(g["edges"], "C"), "money") if len(e["date_from"]) >= 7]; one = {}; [one.setdefault((*M.flow(e), e["date_from"][:7]), e) for e in sorted(raw, key=lambda e: (usd(e) is None, e["id"]))]; es = [one[k] for k in sorted(one)]; kind = {n["id"]: n["type"] for n in g["nodes"]}; BUY = {"sale", "privatization", "issue", "invest"}
    inn, outg = collections.defaultdict(list), collections.defaultdict(list)
    for i, e in enumerate(es):
        a, b = M.flow(e)
        if kind[b] not in STATE: inn[b].append(i)
        if kind[a] not in STATE and e["relation_type"] in BUY: outg[a].append(i)
    cand = [(i, j) for v in sorted(set(inn) & set(outg)) for i in inn[v] for j in outg[v] if i != j]; m = [month(e["date_from"]) for e in es]; count = lambda z: sum(0 <= z[j] - z[i] <= 36 for i, j in cand); obs = count(m); rng = random.Random(SEEDS[0]); null = []
    for _ in range(reps): z = m[:]; rng.shuffle(z); null.append(count(z))
    rows = []
    for i, j in cand:
        if 0 <= m[j] - m[i] <= 36:
            a, b = es[i], es[j]; u, w = usd(a), usd(b); rows.append(dict(subject=M.flow(b)[0], inflow=a["id"], purchase=b["id"], gap_months=m[j] - m[i], inflow_usd=u, purchase_usd=w, enough=None if u is None or w is None else u >= w))
    # записи одного дня у одного субъекта сильно зависимы: считаем и число субъектов
    win = {str(w): [sum(0 < m[j] - m[i] <= w for i, j in cand), sum(0 < m[i] - m[j] <= w for i, j in cand)] for w in (12, 24, 36, 60)}
    return dict(windows=win, money_edges=len(es), possible_pairs=len(cand), observed=obs, same_month=sum(m[i] == m[j] for i, j in cand), forward=sum(0 < m[j] - m[i] <= 36 for i, j in cand), reverse=sum(0 < m[i] - m[j] <= 36 for i, j in cand), expected=round(statistics.fmean(null), 1), null_min=min(null), null_max=max(null), p_value=round((1 + sum(x >= obs for x in null)) / (reps + 1), 4), subjects=len({r["subject"] for r in rows}), both_amounts_known=sum(r["enough"] is not None for r in rows), rows=sorted(rows, key=lambda r: (r["subject"], r["inflow"], r["purchase"])))

def patterns(g):
    """Закономерности по всем сделкам сразу. Описательные подсчёты: выборка — найденные записи, а не все сделки страны."""
    N = {n["id"]: n for n in g["nodes"]}; kind = {k: n["type"] for k, n in N.items()}; es = M.version(g["edges"], "C"); obj = objects(g); known_type = lambda v: kind[v] not in ("group", "unknown_party")
    owners = collections.defaultdict(list); people = collections.defaultdict(list)
    for e in es:
        if e["relation_type"] in ("own", "beneficial", "control", "found", "acquire") and M.years(e): owners[e["target_id"]].append(e)
    deals = {}
    for e in es:   # одна сделка = покупатель + объект + год; продажа и покупка — две записи одной сделки
        if e["relation_type"] not in ("sale", "privatization", "acquire") or not M.years(e): continue
        b = e["source_id"] if e["relation_type"] == "acquire" else e["target_id"]; o = obj(e)
        if o is None or kind[b] == "unknown_party" or b == o: continue   # выкуп своих акций — не смена владельца
        d = deals.setdefault((b, o, M.years(e)[0]), dict(buyer=b, object=o, year=M.years(e)[0], sellers=set(), edges=[], usd=None, state=False)); d["edges"].append(e["id"]); d["usd"] = d["usd"] or usd(e); d["group_usd"] = d.get("group_usd") or (usd(dict(e, amount=e["group_amount"], currency=e["group_currency"])) if e.get("group_amount") else None); d.setdefault("keys", set()).update(e["event_ids"], e["claim_ids"])
        if e["relation_type"] != "acquire": d["sellers"].add(e["source_id"]); d["state"] |= e["relation_type"] == "privatization" or kind[e["source_id"]] == "state"
    D = sorted(deals.values(), key=lambda d: (d["year"], d["buyer"], d["object"])); inn = collections.defaultdict(list)
    for e in es:
        if e["relation_type"] in S.MONEY and M.years(e): inn[M.flow(e)[1]].append(e)
    for d in D:
        b, y = d["buyer"], d["year"]; d["legal"] = kind[b] in LEGAL; near = [e for e in owners[b] if min(abs(y - q) for q in M.years(e)) <= 1]
        d["owner_shown"] = bool(near); d["person_shown"] = any(kind[e["source_id"]] in PEOPLE | STATE for e in near); d["money_shown"] = any(0 <= y - M.years(e)[0] <= 1 and e["relation_type"] in ("loan", "payment", "invest", "issue") for e in inn[b])
    def sales(xs):
        """Участники одной покупки — одна продажа: у них общий объект, год и запись."""
        out = []
        for d in xs:
            hit = [s for s in out if s[0]["object"] == d["object"] and s[0]["year"] == d["year"] and any(set(q["keys"]) & set(d["keys"]) for q in s)]; new = [d] + [q for s in hit for q in s]; out = [s for s in out if s not in hit] + [new]
        return out
    def cut(xs):
        ss = sales(xs); loc = [[d for d in s if d["legal"] and kind[d["buyer"]] != "foreign_company"] for s in ss]; loc = [s for s in loc if s]; extra = dict(sales=len(ss), sales_price_known=sum(any(d["usd"] or d["group_usd"] for d in s) for s in ss), sales_money_shown=sum(any(d["money_shown"] for d in s) for s in ss), local_sales=len(loc), local_sales_owner_shown=sum(any(d["owner_shown"] for d in s) for s in loc), local_sales_list=[dict(object=s[0]["object"], year=s[0]["year"], buyers=[d["buyer"] for d in s], owner_shown=any(d["owner_shown"] for d in s)) for s in loc] if len(loc) < 30 else [])
        L_ = [d for d in xs if d["legal"]]; return dict(**extra, deals=len(xs), price_known=sum(d["usd"] is not None for d in xs), money_shown=sum(d["money_shown"] for d in xs), legal_buyers=len(L_), owner_shown=sum(d["owner_shown"] for d in L_), person_or_state_shown=sum(d["person_shown"] for d in L_), local_buyers=sum(kind[d["buyer"]] != "foreign_company" for d in L_), local_owner_shown=sum(d["owner_shown"] for d in L_ if kind[d["buyer"]] != "foreign_company"))
    per = [(1991, 1995), (1996, 1998), (1999, 2011), (2012, 2025)]; hold = collections.defaultdict(list); back = []
    for d in D: hold[d["object"]].append(d)
    spans = []
    for o, xs in sorted(hold.items()):
        for i, a in enumerate(xs):
            for c in xs[i + 1:]:
                if a["buyer"] in c["sellers"] and c["year"] >= a["year"]: spans.append(dict(object=o, holder=a["buyer"], bought=a["year"], sold=c["year"], years=c["year"] - a["year"], next=c["buyer"], usd_in=a["usd"], usd_out=c["usd"])); break
        st = [a for a in xs if a["state"]]
        for c in xs:
            if kind[c["buyer"]] == "state" and any(a["year"] < c["year"] for a in st): back.append(dict(object=o, sold=min(a["year"] for a in st), returned=c["year"], buyer=c["buyer"], usd=c["usd"]))
    isf = lambda v: kind[v] in ("foreign_company", "foreign_state", "ifi"); ex = collections.Counter(); en = collections.Counter()
    for d in D:
        p = next(f"{a}–{b}" for a, b in per if a <= d["year"] <= b) if 1991 <= d["year"] <= 2025 else None
        if not p: continue
        en[p] += isf(d["buyer"]); ex[p] += any(isf(s) for s in d["sellers"]) and not isf(d["buyer"])
    bank = [d for d in D if kind.get(d["object"]) == "bank"]
    for d in D: d["sellers"] = sorted(d["sellers"])
    for d in D: d["keys"] = sorted(d["keys"])
    return dict(all=cut(D), state=cut([d for d in D if d["state"]]), banks=cut(bank), by_period={f"{a}–{b}": cut([d for d in D if a <= d["year"] <= b]) for a, b in per}, foreign_buyers=dict(en), foreign_exits=dict(ex), holding=dict(cases=len(spans), median_years=statistics.median(x["years"] for x in spans) if spans else None, up_to_2=sum(x["years"] <= 2 for x in spans), rows=spans), returned_to_state=back, deals=D)
