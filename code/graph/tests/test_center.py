"""Центр сети: правило вывода записано заранее, числа отчёта совпадают с основным расчётом."""
import json, pathlib, sys
R = pathlib.Path(__file__).parents[3]; sys.path.insert(0, str(R / "code/graph"))
import center as C
L = lambda p: json.loads((R / p).read_text(encoding="utf-8")); D = L("data/graph/center.json"); P = L("code/graph/input/center_prereg_120.json")

def test_every_declared_run_is_present():
    k = set(D["runs"]); assert {"всё вместе", "без всех отраслей круга", "только связи, показанные до конца 2012 года", "без государства"} <= k and len([x for x in k if x.startswith("без отрасли: ")]) == len(D["sectors"]) >= 7
def test_full_run_equals_the_main_centrality():
    top = L("data/graph/centrality.json")["top50_by_betweenness"]
    for p in C.PROJ: assert [r["id"] for r in top[p]["C"]][:12] == [x[0] for x in D["runs"]["всё вместе"][p]["top"]]
def test_state_is_really_removed(): assert D["runs"]["без государства"]["economic"]["focus"]["state_kz"] is None
def test_verdict_rule():
    r = lambda *x: {k: {"economic": {"focus": {"halyk": [v, 0]}}} for k, v in zip(("всё вместе", "без отрасли: а", "без отрасли: б"), x)}
    assert C.verdict(r(2, 2, 3)).startswith("место банка устойчиво") and C.verdict(r(6, 7, 9)).startswith("центральность банка — следствие") and C.verdict(r(2, 4, 2)).startswith("место банка зависит") and C.verdict(r(6, 4, 9)).startswith("место банка зависит")
    assert C.verdict(D["runs"]) == D["verdict"]
def test_new_parts_are_not_glued_to_the_bank():
    s = C.separate([dict(source_id=a, target_id=b, claim_ids=[h], relation_type="own", tier="A", event_ids=[]) for a, b, h in (("a", "b", "H1"), ("b", "c", "H1"), ("x", "y", "H2"))], {"новая": {"H2"}}); assert s["new_subjects"] == 2 and s["new_independent_parts"] == 1
def test_report_warns_against_overreading(): t = (R / "reports/graph/18_CENTER.md").read_text(encoding="utf-8"); assert "а не размер, не влияние и не контроль" in t and P["step"] == 120
def test_later_rounds_use_the_same_rule():
    """Следующие круги: то же правило, условия записаны отдельно, отчёт показывает исходные места."""
    for k, x in D.get("later", {}).items():
        q = L(f"code/graph/input/center_prereg_{k}.json"); assert C.verdict(x["runs"]) == x["verdict"] and set(x["sectors"]) == set(L(f"code/graph/input/center_sectors_{k}.json"))
        assert f"Круг шага {k}" in (R / "reports/graph/18_CENTER.md").read_text(encoding="utf-8") and q["baseline"]["step"] == int(k) - 1
    pre = L("code/graph/input/center_prereg_122.json"); name = {e["id"]: e["label"] for e in L("data/graph/entities.json")["entities"]}
    assert "До круга, шаг 121" in C.text(D, name, P, [(122, D, pre)])
def test_order_of_two_banks_needs_a_clear_gap():
    """Близкие места не объявляются порядком: нужен разрыв и согласие всех расчётов без одной отрасли."""
    r = lambda *x: {k: {"economic": {"focus": {"kkb": [2, a], "halyk": [3, b]}}} for k, (a, b) in zip(("всё вместе", "без отрасли: а", "без государства"), x)}
    assert C.order(r((.20, .10), (.18, .10), (.1, .2))) == "kkb" and C.order(r((.10, .20), (.10, .18), (.1, .2))) == "halyk"
    assert C.order(r((.167, .164), (.17, .16), (.1, .2))) is None and C.order(r((.20, .10), (.10, .11), (.2, .1))) is None
