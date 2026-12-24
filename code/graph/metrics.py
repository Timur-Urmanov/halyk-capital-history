"""Сетевые показатели. Библиотеки: igraph (основной счёт), networkx (сверка и структурные разборы). Случайность — только через заданные зёрна."""
import collections, concurrent.futures, hashlib, json, math, multiprocessing, os, pathlib, random, statistics
import igraph, networkx as nx

def digraph(pairs):
    """Простой ориентированный граф; вес — сумма независимых источников, не больше 3."""
    w = collections.Counter()
    for a, b, k in pairs: w[a, b] += k
    G = nx.DiGraph(); G.add_nodes_from(sorted({x for p in w for x in p}))
    for (a, b), k in sorted(w.items()): G.add_edge(a, b, weight=min(k, 3))
    return G

def undirected(D):
    U = nx.Graph(); U.add_nodes_from(D.nodes)
    for a, b, d in D.edges(data=True): U.add_edge(a, b, weight=min(3, d["weight"] + (U[a][b]["weight"] if U.has_edge(a, b) else 0)))
    return U

def to_ig(G):
    v = list(G.nodes); i = {n: k for k, n in enumerate(v)}; g = igraph.Graph(n=len(v), edges=[(i[a], i[b]) for a, b in G.edges], directed=G.is_directed()); g.vs["name"] = v
    if g.ecount(): g.es["weight"] = [d["weight"] for *_, d in G.edges(data=True)]
    return g

def betweenness(U):
    g = to_ig(U); n = g.vcount(); k = (n - 1) * (n - 2) / 2 or 1
    return dict(zip(g.vs["name"], (x / k for x in g.betweenness()))) if n > 2 else dict.fromkeys(U, 0.0)
def harmonic(U):
    g = to_ig(U); n = g.vcount()
    return {v: 0.0 if n < 2 or x != x else x for v, x in zip(g.vs["name"], g.harmonic_centrality(normalized=True))} if n else {}
def pagerank(D):
    g = to_ig(D); return dict(zip(g.vs["name"], g.pagerank(damping=0.85, weights="weight" if g.ecount() else None))) if g.vcount() else {}
def leiden(U, seed):
    random.seed(seed); g = to_ig(U)
    return dict(zip(g.vs["name"], g.community_leiden(objective_function="modularity", weights="weight", n_iterations=-1).membership)) if g.ecount() else {v: i for i, v in enumerate(U)}
def louvain(U, seed): return {v: i for i, c in enumerate(nx.community.louvain_communities(U, weight="weight", seed=seed)) for v in c}
def modularity(U, part):
    c = collections.defaultdict(set)
    for v, i in part.items(): c[i].add(v)
    return nx.community.modularity(U, c.values(), weight="weight") if U.number_of_edges() else 0.0
def sets(part):
    c = collections.defaultdict(set)
    for v, i in part.items(): c[i].add(v)
    return sorted((frozenset(s) for s in c.values()), key=lambda s: (-len(s), min(s)))
def jaccard(a, b): return len(a & b) / len(a | b) if a | b else 1.0

def table(D, directed=True):
    """Все показатели узлов одной проекции."""
    U = undirected(D); bt, h, pr, core = betweenness(U), harmonic(U), pagerank(D) if directed else {}, nx.core_number(U); art = set(nx.articulation_points(U)); comp = {v: i for i, c in enumerate(sorted(nx.connected_components(U), key=lambda c: (-len(c), min(c)))) for v in c}
    return {v: dict(in_degree=D.in_degree(v), out_degree=D.out_degree(v), degree=U.degree(v), betweenness=round(bt[v], 6), harmonic=round(h[v], 6), pagerank=round(pr[v], 6) if pr else None, core=core[v], articulation=v in art, component=comp[v]) for v in D.nodes}
def structure(D):
    U = undirected(D); wc = sorted((len(c) for c in nx.connected_components(U)), reverse=True); sc = [sorted(c) for c in nx.strongly_connected_components(D) if len(c) > 1]
    return dict(nodes=D.number_of_nodes(), edges=D.number_of_edges(), weak_components=len(wc), largest_share=round(wc[0] / len(U), 4) if wc else 0, strong_nontrivial=sorted(sc, key=lambda c: (-len(c), c)), articulation_points=sum(1 for _ in nx.articulation_points(U)), bridges=sum(1 for _ in nx.bridges(U)), max_core=max(nx.core_number(U).values(), default=0))
def rank(score, top=None):
    r = sorted(score, key=lambda v: (-score[v], v)); return r[:top] if top else r
def gini(xs):
    xs = sorted(xs); n = len(xs); s = sum(xs)
    return round(2 * sum((i + 1) * x for i, x in enumerate(xs)) / (n * s) - (n + 1) / n, 4) if s else 0.0
def assortativity(U, kind):
    nx.set_node_attributes(U, kind, "kind"); r = nx.attribute_assortativity_coefficient(U, "kind") if U.number_of_edges() else float("nan"); return None if r != r else round(r, 4)
def spearman(a, b):
    k = sorted(set(a) & set(b))
    if len(k) < 3: return None
    def rk(x):
        o = sorted(k, key=lambda v: x[v]); r = {}; i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]: j += 1
            for t in range(i, j + 1): r[o[t]] = (i + j) / 2
            i = j + 1
        return [r[v] for v in k]
    p, q = rk(a), rk(b); mp, mq = statistics.fmean(p), statistics.fmean(q); sp, sq = math.sqrt(sum((x - mp) ** 2 for x in p)), math.sqrt(sum((x - mq) ** 2 for x in q))
    return round(sum((x - mp) * (y - mq) for x, y in zip(p, q)) / (sp * sq), 4) if sp and sq else None
def residual(score, known):
    """Остаток ln(1 + 1000·посредничество) по ln(1 + число записей): что остаётся после поправки на изученность."""
    v = sorted(score); x = [math.log1p(known.get(k, 0)) for k in v]; y = [math.log1p(1000 * score[k]) for k in v]; mx, my = statistics.fmean(x), statistics.fmean(y); sxx = sum((a - mx) ** 2 for a in x); b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sxx if sxx else 0
    return {k: c - my - b * (a - mx) for k, a, c in zip(v, x, y)}, b
def rewired(U, seed):
    """Отрицательный контроль: те же степени, случайные концы."""
    H = nx.Graph(U.edges); nx.double_edge_swap(H, nswap=5 * H.number_of_edges(), max_tries=200 * H.number_of_edges(), seed=seed); nx.set_edge_attributes(H, 1, "weight"); return H
def rewired_fast(g, seed):
    """Случайный граф igraph с теми же степенями: для тысяч повторов."""
    random.seed(seed); h = g.copy(); h.rewire(n=10 * h.ecount()); return h
def _null_chunk(a):
    n, edges, test, ob, k, seeds = a; g = igraph.Graph(n=n, edges=edges); hit = dict.fromkeys(test, 0); tot = dict.fromkeys(test, 0.0); top = []
    for s in seeds:
        b = [x / k for x in rewired_fast(g, s).betweenness()]; top.append(max(b))
        for i in test: hit[i] += b[i] >= ob[i] - 1e-15; tot[i] += b[i]
    return hit, tot, top
def excess(U, reps, seed0=1000):
    """Доля случайных графов с теми же степенями, где посредничество узла не ниже нашего; поправка Бенджамини — Хохберга на число узлов."""
    g = igraph.Graph(n=len(U), edges=[(a, b) for a, b in nx.convert_node_labels_to_integers(U, ordering="default").edges]); names = list(U.nodes); n = len(names); k = (n - 1) * (n - 2) / 2
    ob = [x / k for x in g.betweenness()]; test = [i for i in range(n) if ob[i] > 0]; hit = [0] * n; tot = [0.0] * n; top = []
    # готовый счёт хранится рядом (вне git): ключ — сам граф, число повторов и зерно
    f = pathlib.Path(__file__).parent / ".cache" / (hashlib.sha256(repr((igraph.__version__, n, g.get_edgelist(), ob, reps, seed0)).encode()).hexdigest()[:20] + ".json")
    if f.exists(): hit, tot, top = json.loads(f.read_text())
    else:
        with concurrent.futures.ProcessPoolExecutor(min(8, os.cpu_count() or 1), mp_context=multiprocessing.get_context("fork")) as pool:   # у каждого графа своё зерно, поэтому число процессов на ответ не влияет
            for h, s, m_ in pool.map(_null_chunk, [(n, g.get_edgelist(), test, ob, k, range(seed0 + a, seed0 + min(a + 25, reps))) for a in range(0, reps, 25)]):
                for i in test: hit[i] += h[i]; tot[i] += s[i]
                top += m_
        f.parent.mkdir(exist_ok=True); f.write_text(json.dumps([hit, tot, top]))
    p = {i: (1 + hit[i]) / (1 + reps) for i in test}; m = len(test); o = sorted(test, key=lambda i: p[i]); q = {}; low = 1.0
    for r in range(m, 0, -1): low = min(low, p[o[r - 1]] * m / r); q[o[r - 1]] = low
    return {names[i]: dict(expected=round(tot[i] / reps, 5), p=round(p[i], 5), q=round(q[i], 5)) for i in test}, dict(reps=reps, tested=m, top1_mean=round(statistics.fmean(top), 4))
