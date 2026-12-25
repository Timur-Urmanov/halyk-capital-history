"""Проверка на перекос сбора: расчёты делают ровно то, что записано в условиях, и повторяются."""
import json, pathlib, random, sys
H = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H))
import collection as C
PRE = json.loads((H / "input/collection_prereg_121.json").read_text(encoding="utf-8"))
def e(i, a, b, ev=(), cl=(), tables=("claims_text",)): return dict(id=i, source_id=a, target_id=b, evidence_ids=list(ev), claim_ids=list(cl), tables=list(tables), relation_type="own")

def test_bank_topic_removed_only_when_nothing_else_supports():
    asset = {"H1": "halyk", "H2": "almex", "H3": "capital"}
    es = [e("1", "a", "b", cl=["H1", "H2"]), e("2", "a", "c", cl=["H1", "H3"]), e("3", "a", "d", tables=["ownership_snapshots"]), e("4", "a", "f", tables=["ownership_snapshots", "elite_edges"])]
    assert [x["id"] for x in C.without_bank_topic(es, asset)] == ["2", "4"]
def test_own_source_names():
    yes = ["Проспект Halyk Bank, 2006", "Отчёт Народного банка", "Список лиц Халыка", "АО «Народный Банк Казахстана»", "Народный сберегательный банк"]; no = ["Народный банк Китая", "Международный народный фонд", "Национальный банк Казахстана", "Народная газета"]
    assert C.own_sources([dict(id=str(i), title=t, publisher="") for i, t in enumerate(yes + no)]) == {str(i) for i in range(len(yes))}
def test_edge_survives_with_another_document():
    assert [x["id"] for x in C.without_own_sources([e("1", "a", "b", ev=["H"]), e("2", "a", "b", ev=["H", "K"]), e("3", "a", "b")], {"H"})] == ["2", "3"]
def test_decentral_boundary(): assert [x["id"] for x in C.decentral([e("1", "a", "b", cl=["H3922"]), e("2", "a", "b", cl=["H3923"]), e("3", "a", "b")])] == ["2"]
def test_boundary_is_first_claim_of_step_114():
    st = H.parents[1] / "code/history/state"; own = sum(len(json.loads((st / f"round{n}.json").read_text(encoding="utf-8"))["claims"]) for n in range(114, 121))
    assert 5283 - own + 1 == C.FIRST
def test_equal_documents_limits_every_group_and_repeats():
    es = [e(str(i), "a", "b", ev=[f"s{i}"]) for i in range(20)] + [e(f"x{i}", "c", "d", ev=[f"t{i}"]) for i in range(5)]; of = dict(a="K1", b="K1", c="K2", d="K2"); root = lambda s: s
    docs = C.documents(es, of, root); assert C.cap(docs) == 12
    r = [C.equal_documents(es, of, root, random.Random(1), docs, 7) for _ in range(2)]; assert r[0] == r[1]; assert sum(x["source_id"] == "a" for x in r[0]) == 7 and sum(x["source_id"] == "c" for x in r[0]) == 5
def test_rule_matches_prereg():
    assert C.rule(dict(A=3, B=3, C=3, D=5)) == "место не объясняется выбором темы"
    assert C.rule(dict(A=6, B=6, C=1, D=6)) == "место — следствие выбора темы"
    assert C.rule(dict(A=4, B=2, C=3, D=8)) == "частично зависит от сбора"
    assert PRE["subjects"] == list(C.FOCUS) and set(PRE["runs"]) == set("ABCD") and str(C.RUNS) in PRE["runs"]["B"] and str(C.SEED) in PRE["runs"]["B"] and f"H{C.FIRST}" in PRE["runs"]["D"]
def test_parallel_repeats_equal_plain():
    es = [e(str(i), a, b, ev=["s"]) for i, (a, b) in enumerate([("state_kz", "halyk"), ("halyk", "kkb"), ("kkb", "almex")])]
    for x in es: x.update(relation_type="own", tier="A", modality="fact", confidence=1.0, date_from=None, date_to=None, transaction_date=None, ownership_pct=None, amount=None)
    assert C.repeat([es] * 9) == [C.places(es)] * 9
def test_report_shows_unstable_conclusion():
    v = {k: "частично зависит от сбора" for k in C.FOCUS[1:]}; pl = {k: dict(A=1, B=5, C=1, D=9) for k in C.FOCUS}; one = {k: [1, .1] for k in C.FOCUS}; run = {p: one for p in C.PROJ}
    d = dict(full=run, runs={x: run for x in "ABCD"}, edges=dict(full=1, A=1, B=1, C=1, D=1), cap=1, repeats=1, verdict=v, places=pl, falls={k: [] for k in v}); was = dict(step=120, places=pl, verdict={**v, "t_kulibayev": "место — следствие выбора темы"}); name = {k: k for k in C.FOCUS}
    assert "Вывод менялся: t_kulibayev" in C.text(d, name, PRE, was) and "Выводы не менялись" in C.text(d, name, PRE, dict(was, verdict=v))
def test_saved_result_and_report_agree():
    R = H.parents[1]; d = json.loads((R / "data/graph/collection.json").read_text(encoding="utf-8")); c = json.loads((R / "data/graph/center.json").read_text(encoding="utf-8"))["runs"]["всё вместе"]
    for p in C.PROJ: assert d["full"][p] == c[p]["focus"]
    assert d["seed"] == C.SEED and d["repeats"] == C.RUNS and all(C.rule(d["places"][v]) == x for v, x in d["verdict"].items())
    t = (R / "reports/graph/19_COLLECTION.md").read_text(encoding="utf-8"); assert all(x in t for x in d["verdict"].values()) and all(x in t for x in PRE["caveats"])
def test_one_old_disagreement_is_enough():
    """Вывод, который хоть раз был другим, остаётся ненадёжным, даже если два последних расчёта совпали."""
    v = {k: "частично зависит от сбора" for k in C.FOCUS[1:]}; d = dict(verdict=v); other = dict(verdict={**v, "almex": "место — следствие выбора темы"})
    assert C.unstable(d, [other, dict(verdict=v)]) == ["almex"] and C.unstable(d, [dict(verdict=v)]) == []
