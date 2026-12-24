"""Искусственные графы с известными ответами и отрицательные контроли."""
import itertools, random
import networkx as nx, pytest
import analyze as A, metrics as T, model as M, schema as S

class Ent(M.Entities):
    """Тестовый справочник: каждое имя — свой субъект, кроме заданных синонимов."""
    def __init__(self, alias=(), kinds=()): self.alias = dict(alias); self.kinds = dict(kinds); self.by = {}; self.comp = {}; self.drop = {"не назван"}; self.unresolved = __import__("collections").Counter()
    def get(self, n):
        if n in self.drop: return []
        if n in self.comp: return self.comp[n]
        i = self.alias.get(n, n); e = self.by.setdefault(i, dict(id=i, name=i, type=self.kinds.get(i, "company"), sector=None, aliases=[]))
        if n not in e["aliases"]: e["aliases"].append(n)
        return [i]
def raw(s, d, rel="own", a="2000", **k): return dict(dict(table="t", src=s, dst=d, relation=rel, date_from=a, date_to=k.pop("b", ""), transaction_date="", amount=None, currency=None, ownership_pct=None, evidence_ids=["X1"], claims=[], grade="A", read="original", modality="fact", asset=None, event=None, note="", cash=True, shown=None), **k)
def D(es, k=1): return T.digraph((a, b, k) for a, b in es)

def two_cliques(n=6):
    e = [(f"a{i}", f"a{j}") for i, j in itertools.combinations(range(n), 2)] + [(f"b{i}", f"b{j}") for i, j in itertools.combinations(range(n), 2)]; return D(e + [("a0", "b0")])

def test_star_and_path_centrality():
    m = T.table(D([("c", x) for x in "defgh"])); assert m["c"]["betweenness"] == 1 and m["d"]["betweenness"] == 0 and m["c"]["out_degree"] == 5 and m["d"]["in_degree"] == 1 and m["c"]["articulation"]
    p = T.table(D([("1", "2"), ("2", "3"), ("3", "4")])); assert p["2"]["betweenness"] == pytest.approx(2 / 3, abs=1e-5) and p["1"]["harmonic"] == pytest.approx((1 + .5 + 1 / 3) / 3, abs=1e-5)

def test_igraph_agrees_with_networkx():
    G = nx.gnm_random_graph(60, 110, seed=5, directed=True); G = T.digraph((str(a), str(b), 1) for a, b in G.edges); U = T.undirected(G); b, n = T.betweenness(U), nx.betweenness_centrality(U); h, k = T.harmonic(U), nx.harmonic_centrality(U); pr, q = T.pagerank(G), nx.pagerank(G, weight="weight", tol=1e-12, max_iter=1000)
    assert all(abs(b[v] - n[v]) < 1e-9 and abs(h[v] - k[v] / (len(U) - 1)) < 1e-9 and abs(pr[v] - q[v]) < 1e-7 for v in U)

def test_bridge_core_and_communities():
    G = two_cliques(); s = T.structure(G); U = T.undirected(G); assert s["bridges"] == 1 and s["articulation_points"] == 2 and s["max_core"] == 5
    for part in (T.leiden(U, 11), T.louvain(U, 11)): assert {frozenset(x) for x in T.sets(part)} == {frozenset(f"{c}{i}" for i in range(6)) for c in "ab"}
    assert T.leiden(U, 11) == T.leiden(U, 11)

def test_strong_components_need_direction():
    assert T.structure(D([("a", "b"), ("b", "c")]))["strong_nontrivial"] == [] and T.structure(D([("a", "b"), ("b", "c"), ("c", "a")]))["strong_nontrivial"] == [["a", "b", "c"]]

def test_negative_control_random_graph_has_weaker_communities():
    U = T.undirected(two_cliques(8)); H = [T.rewired(U, s) for s in (11, 23, 37)]
    assert all(dict(h.degree) == dict(U.degree) for h in H) and max(T.modularity(h, T.leiden(h, 11)) for h in H) < T.modularity(U, T.leiden(U, 11)) - .1

def test_retellings_become_one_edge_with_all_evidence():
    g = M.build(Ent(), [raw("X", "Y", ownership_pct=50.0, a="2003-05"), raw("X", "Y", ownership_pct=50.0, a="2003", evidence_ids=["X2"]), raw("X", "Y", ownership_pct=70.0, a="2005")])
    assert len(g["edges"]) == 2 and g["edges"][0]["evidence_ids"] == ["X1", "X2"] and g["edges"][0]["date_from"] == "2003-05"

def test_undated_record_is_not_glued_to_dated_one():
    assert len(M.build(Ent(), [raw("X", "Y", a="2003"), raw("X", "Y", a="")])["edges"]) == 2 and not M.compatible("", "2003") and M.compatible("2003", "2003-05") and not M.compatible("2003-04", "2003-05")

def test_unnamed_parties_and_loops_are_dropped():
    g = M.build(Ent(alias={"Фирма X": "X"}), [raw("не назван", "Y"), raw("Фирма X", "X")]); assert g["edges"] == [] and sum(g["stats"]["dropped"].values()) == 2

def test_joint_buyers_do_not_multiply_money():
    e = Ent(); e.comp = {"консорциум": ["A", "B", "C"]}; [e.get(x) for x in "ABC"]; g = M.build(e, [raw("S", "консорциум", "sale", amount=41.0, currency="USD млн")]); assert len(g["edges"]) == 3 and all(x["amount"] is None for x in g["edges"])

def test_tiers_are_nested_and_strict():
    assert S.tier("own", "A", "fact", "original") == "A" and S.tier("own", "C", "reported", "extract") == "B" and S.tier("own", "A", "party", "original") == "C" and S.tier("own", "A", "fact", "snippet") == "C" and S.tier("address", "A", "fact", "original") == "D"
    es = [dict(tier=t) for t in "ABCD"]; assert [len(M.version(es, t)) for t in "ABCD"] == [1, 2, 3, 4]

def test_kinship_loan_and_address_are_not_ownership():
    for r in ("kin", "loan", "address", "coincidence", "joint", "manage", "professional", "pledge"): assert r not in S.OWNERSHIP and not M.PROJ["ownership"](dict(relation_type=r))

def test_late_link_is_not_moved_back_and_event_is_one_year():
    e = lambda r, a, b="": dict(relation_type=r, date_from=a, date_to=b)
    assert list(M.years(e("own", "2003-05-26", "2006"))) == [2003, 2004, 2005, 2006] and list(M.years(e("sale", "2001-11-20", "2009"))) == [2001] and list(M.years(e("own", ""))) == [] and list(M.years(e("own", "2004", "2001"))) == [2004]

def test_money_flows_from_buyer_to_seller():
    assert M.flow(dict(relation_type="sale", source_id="продавец", target_id="покупатель")) == ("покупатель", "продавец") and M.flow(dict(relation_type="loan", source_id="банк", target_id="фирма")) == ("банк", "фирма")

def test_currency_conversion():
    x = lambda a, c, d="2001": A.usd(dict(amount=a, currency=c, transaction_date="", date_from=d))
    assert x(41, "USD млн") == 41 and x(6090.55, "KZT млн") == pytest.approx(41.5, abs=.1) and x(5, "GBP млн") is None and x(100, "KZT млн", "") is None and x(2, "млрд ₸", "2004") == pytest.approx(14.7, abs=.1)

def graph_of(rows, kinds=()): return M.build(Ent(kinds=dict(kinds)), rows)
def test_cycles_found_only_when_real_and_dated():
    ring = graph_of([raw("A", "B"), raw("B", "C"), raw("C", "A")]); a = [x for x in A.anomalies(ring, None, {}) if x["rule"] == "cycle"]; assert len(a) == 1 and a[0]["simultaneous"]
    late = graph_of([raw("A", "B", a="1999"), raw("B", "A", a="2005")]); a = [x for x in A.anomalies(late, None, {}) if x["rule"] == "cycle"]; assert len(a) == 1 and not a[0]["simultaneous"]
    assert not [x for x in A.anomalies(graph_of([raw("A", "B"), raw("B", "C")]), None, {}) if x["rule"] == "cycle"]

def test_funding_gap_respects_time_and_amount():
    buy = raw("P", "Q", "acquire", a="2004-06", amount=30.0, currency="USD млн", asset="Q"); f = lambda *r: [x for x in A.anomalies(graph_of([buy, *r]), None, {}) if x["rule"] == "funding_gap"]; loan = lambda d, a: raw("L", "P", "loan", a=d, amount=a, currency="USD млн")
    assert len(f()) == 1 and not f(loan("2003-05", 20.0)) and len(f(loan("2003-05", 5.0))) == 1 and len(f(loan("2005-01", 50.0))) == 1 and len(f(loan("1999", 50.0))) == 1

def test_price_jump_needs_same_object_and_short_gap():
    p = lambda a, u, o="Z": raw("P" + a, o, "acquire", a=a, amount=u, currency="USD млн", ownership_pct=50.0, asset=o); f = lambda *r: [x for x in A.anomalies(graph_of(list(r)), None, {}) if x["rule"] == "price_jump"]
    assert len(f(p("2004-06", 10.0), p("2004-09", 40.0))) == 1 and not f(p("2004-06", 10.0), p("2009-09", 40.0)) and not f(p("2004-06", 10.0), p("2004-09", 40.0, "W")) and not f(p("2004-06", 10.0), p("2004-09", 20.0))

def test_studied_bias_correction():
    known = {f"n{i}": i for i in range(1, 30)}; score = {k: v / 1000 for k, v in known.items()}; score["n3"] = .02; r, slope = T.residual(score, known); assert slope > 0 and T.rank(r)[0] == "n3" and T.spearman(score, known) > .8

def test_period_detection_finds_known_break():
    rng = random.Random(1); rows = [raw(f"p{y}{i}", f"q{y}{i}", "privatization" if y < 2000 else "loan", a=str(y)) for y in range(1991, 2011) for i in range(6)]; g = graph_of(rows); t = A.timeline(g); assert t["periods"][0]["start"] == 1991 and any(p["start"] == 2000 for p in t["periods"])

# --- ошибки, найденные независимым пересчётом ---
def test_unknown_form_of_holding_is_only_a_suspicion():
    import ingest as I; assert I.FORM["форма не установлена"] == "suspected"
    with pytest.raises(KeyError): I.FORM["новая неизвестная форма"]
    assert I.held("Bank of New York", "own") == I.held("Центральный депозитарий", "own") == "nominee" and I.held("Алмэкс", "own") == "own"
def test_different_money_operations_of_one_table_stay_apart():
    a = [raw("F", "B", "deposit", a=d, amount=60000.0, currency="KZT млн", table="historical_credit_flows", event=e) for d, e in (("2009", "K41"), ("2009-01-30", "K62"))]; assert len(graph_of(a)["edges"]) == 2
    b = [dict(a[0]), dict(a[1], table="другая", event=None)]; assert len(graph_of(b)["edges"]) == 1
def test_new_record_must_fit_every_record_of_the_group():
    g = graph_of([raw("H", "B", a="2005", ownership_pct=p) for p in (10.0, 10.5, 11.0)]); assert len(g["edges"]) == 2
def test_values_come_from_the_most_reliable_record():
    g = graph_of([raw("H", "B", a="2005", grade="C", modality="reported", ownership_pct=10.4, evidence_ids=["X1"]), raw("H", "B", a="2005", ownership_pct=10.0, evidence_ids=["X2"])]); assert len(g["edges"]) == 1 and g["edges"][0]["ownership_pct"] == 10.0 and g["edges"][0]["value_tier"] == "A"
def test_only_observed_years_count():
    g = graph_of([raw("P", "B", "beneficial", a="2006", b="2012", shown=["2006", "2012"]), raw("P", "C", a="2006", b="2008")]); y = {e["target_id"]: M.years(e) for e in g["edges"]}; assert y == {"B": [2006, 2012], "C": [2006, 2007, 2008]}
def test_noncash_operations_are_not_money():
    g = graph_of([raw("A", "B", "invest", cash=False), raw("A", "C", "invest")]); assert [e["target_id"] for e in M.project(g["edges"], "money")] == ["C"] and len(M.project(g["edges"], "economic")) == 2
def test_one_deal_enters_the_economic_view_once():
    g = graph_of([raw("S", "B", "sale", event="E1"), raw("B", "O", "acquire", event="E1"), raw("S", "Z", "sale", event="E2")]); pick = lambda k: {(e["source_id"], e["target_id"]) for e in M.project(g["edges"], "economic", k)}
    assert pick("acquire") == {("B", "O"), ("S", "Z")} and pick("sale") == {("S", "B"), ("S", "Z")}
def test_weight_is_the_number_of_distinct_sources():
    g = graph_of([raw("A", "B", a=str(y), evidence_ids=["X1"]) for y in (2001, 2003, 2005)]); assert A.pairs(g["edges"]) == [("A", "B", 1)]
def test_year_only_dates_are_not_ordered_by_month():
    rows = [raw("I", "B", "invest", a="2001", amount=5.0, currency="USD млн"), raw("S", "B", "sale", a="2001-06", amount=5.0, currency="USD млн")]; assert A.time_order(graph_of(rows))["money_edges"] == 1
def test_consecutive_jobs_are_not_simultaneous():
    rows = [raw("P", "X", "manage", a="2000", b="2002"), raw("P", "Y", "manage", a="2002", b="2004"), raw("Q", "X", "manage", a="2000", b="2004"), raw("Q", "Y", "manage", a="2001", b="2004")]; g = graph_of(rows, kinds={"P": "person", "Q": "person"})
    cl = dict(clusters=[dict(id="K1", members=["X"]), dict(id="K2", members=["Y"])]); assert [a["subjects"][0] for a in A.more_anomalies(g, cl) if a["rule"] == "shared_head"] == ["Q"]
def test_random_graph_check_finds_a_bridge_and_corrects_for_many_tests():
    U = T.undirected(two_cliques()); r, meta = T.excess(U, 200); assert meta["reps"] == 200 and r["a0"]["p"] < .05 and all(x["q"] >= x["p"] for x in r.values()) and T.excess(U, 200)[0] == r
