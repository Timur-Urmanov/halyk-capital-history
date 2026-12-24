"""Искусственные графы с известным ответом. Запуск: python3 -m pytest test_frontier.py"""
import copy, itertools, json, pathlib, sys
import frontier as F

N = itertools.count()
def node(i, t="company", sector=None, country="KZ"): return dict(id=i, name=i, label=i, type=t, sector=sector, country=country, original_names=[i])
def edge(s, d, rel="own", y="2000", src="S1", ev=None, amount=None, pct=None, tier="B", claims=()):
    k = next(N); deal = rel in ("sale", "acquire", "privatization", "issue", "loan", "invest", "payment")
    return dict(id=f"G{k:05d}", source_id=s, target_id=d, relation_type=rel, date_from=y, date_to=y, transaction_date=y if deal else "", amount=amount, currency="USD млн" if amount else None, group_amount=None, group_currency=None, ownership_pct=pct, evidence_ids=[src], tier=tier, claim_ids=list(claims), hypothesis_id=[], event_ids=[ev] if ev else [], cash=True, shown_years=[int(y[:4])] if y else [])
def world():
    """Известный ответ: завод куплен фирмой Пустая (ничего не известно) и фирмой Ясная (владелец, история, кредит и продавец показаны)."""
    ns = [node("гос", "state"), node("человек", "person"), node("банк", "bank", "банк"), node("Пустая", sector="инвестиции"), node("Ясная", sector="инвестиции"), node("завод1", sector="металлы и добыча"), node("завод2", sector="металлы и добыча")]
    es = [edge("Пустая", "завод1", "acquire", "1996-05-01", "S1", "claim:H1", 50, claims=["H1"]), edge("гос", "Пустая", "privatization", "1996-05-01", "S1", "claim:H1", 50, claims=["H1"]),
          edge("Ясная", "завод2", "acquire", "1996-05-01", "S2", "claim:H2", 50, claims=["H2"]), edge("гос", "Ясная", "privatization", "1996-05-01", "S2", "claim:H2", 50, claims=["H2"]),
          edge("человек", "Ясная", "own", "1994", "S3", tier="A"), edge("человек", "Ясная", "own", "1995", "S4"), edge("человек", "Ясная", "own", "1996", "S4"), edge("банк", "Ясная", "loan", "1996-02-01", "S5", "K1", 40), edge("человек", "банк", "own", "1996", "S6")]
    return ns, es
def run(ns, es, **k): return F.frontier(ns, es, **k)
def row(f, i): return next(r for r in f["directions"] if r["node"] == i)

def test_known_answer():
    f = run(*world()); a, b = row(f, "Пустая"), row(f, "Ясная")
    same = lambda r: {k: x for k, x in r["profile"]["importance_parts"].items() if k != "early"}   # Ясная видна на два года раньше, прочая значимость равна
    assert same(a) == same(b) and a["importance"] < b["importance"] and a["study"] < b["study"] and a["rank_all"] < b["rank_all"] and b["status"].startswith("закрыто")   # место выше из-за пробелов, а не из-за значимости
    assert a["profile"]["owner"] == [] and b["profile"]["owner"][0]["name"] == "человек" and b["profile"]["owner_year"] == 1996
    assert b["profile"]["known_before"] is True and a["profile"]["known_before"] is False and (a["profile"]["deals_with_money_nearby"], b["profile"]["deals_with_money_nearby"]) == (0, 1)
    assert any("чем заплачено" in u for u in a["unknown"]) and not any("чем заплачено" in u for u in b["unknown"])
    lone = [x["label"] for x in f["without_owner"]]; assert "Пустая" in lone and "Ясная" not in lone

def test_isolated_component_is_kept():
    ns, es = world(); ns += [node("а"), node("б"), node("в"), node("одиночка")]; es += [edge("а", "б", "found", "1992", "S9"), edge("б", "в", "loan", "1993", "S9")]
    f = run(ns, es, clusters=[dict(id="K01", name="центр", members=[n["id"] for n in ns[:7]])])
    assert {row(f, x)["contour"] for x in "абв"} == {"S:а"} and row(f, "одиночка")["contour"] == "S:одиночка" and row(f, "Пустая")["contour"] == "K01"
    assert f["contours"]["S:а"]["separate"] and {b["contour"] for b in f["bias"]} >= {"K01", "S:а"}

def test_component_joined_only_by_a_job_stays_separate():
    ns, es = world(); ns += [node("а"), node("б"), node("в")]; es += [edge("а", "б", "found", "1992", "S9"), edge("б", "в", "loan", "1993", "S9"), edge("человек", "а", "manage", "1995", "S9")]
    f = run(ns, es, clusters=[dict(id="K01", members=["гос", "человек", "банк", "Пустая", "Ясная", "завод1", "завод2"])]); assert row(f, "б")["contour"] == "S:а"

def test_more_links_without_new_gaps_do_not_raise_place():
    ns, es = world(); before = run(ns, es); more = ns + [node(f"ч{i}", "person") for i in range(12)]; es2 = es + [edge(f"ч{i}", "Ясная", "manage", "1996", "S3") for i in range(12)]; after = run(more, es2)
    a, b = row(before, "Ясная"), row(after, "Ясная")
    assert b["profile"]["links"] > a["profile"]["links"] and b["importance"] == a["importance"] and b["value"] <= a["value"]
    old = {n["id"] for n in ns}; place = lambda f: [r["node"] for r in f["directions"] if r["node"] in old].index("Ясная"); assert place(after) >= place(before)

def test_same_result_twice_and_in_any_order():
    ns, es = world(); a = run(ns, es); b = run(list(reversed(copy.deepcopy(ns))), list(reversed(copy.deepcopy(es)))); assert json.dumps(a, ensure_ascii=False) == json.dumps(b, ensure_ascii=False)

def test_input_is_not_changed():
    ns, es = world(); c = copy.deepcopy((ns, es)); run(ns, es); assert (ns, es) == c

def test_one_sided_deal_and_named_elsewhere():
    ns, es = world(); f = run(ns, es); assert any(x["buyers"] == ["Пустая"] and x["known_side"] == "продавец" for x in f["one_sided"]) and not any(x["buyers"] == ["Ясная"] for x in f["one_sided"])
    es += [edge("Ясная", "завод2", "acquire", "1996-06-01", "S7", "claim:H3")]; assert not any(x["buyers"] == ["Ясная"] for x in run(ns, es)["one_sided"])   # продавец назван в соседней записи о той же покупке

def test_different_auctions_of_one_text_are_not_merged():
    es = [edge("p", "x1", "acquire", "2004-11", "S1", "text:H9", 10), edge("s", "p", "sale", "2004-11", "S1", "text:H9", 10), edge("q", "x2", "acquire", "2004-11", "S1", "text:H9", 30), edge("s", "q", "sale", "2004-11", "S1", "text:H9", 30)]
    d = F.deals(es); assert [(x["buyers"], x["objects"], x["usd"]) for x in d] in ([({"p"}, {"x1"}, 10), ({"q"}, {"x2"}, 30)], [({"q"}, {"x2"}, 30), ({"p"}, {"x1"}, 10)])

def test_nominee_is_not_owner_and_chain_needs_common_year():
    ns = [node("ф"), node("х"), node("депозитарий"), node("ч", "person")]; f = run(ns, [edge("депозитарий", "ф", "nominee", "2000"), edge("ч", "депозитарий", "own", "2000")]); assert row(f, "ф")["profile"]["owner"] == []
    o = row(run(ns, [edge("х", "ф", "own", "2000"), edge("ч", "х", "own", "2010")]), "ф")["profile"]; assert o["owner"][0]["step"] == 2 and o["owner_year"] is None

def test_screen_and_quota():
    ns, es = world(); f = run(ns, es, screen={"Пустая": "отклонено при просмотре: проверка"}); assert "rank" not in row(f, "Пустая") and row(f, "Пустая")["status"].startswith("отклонено")
    rows = [dict(contour="K1", node=str(i), value=1 - i / 10) for i in range(6)] + [dict(contour="S:z", node="z", value=.1), dict(contour="S:z", node="zz", value=.05)]; q = F.quota(rows, 4); assert [r["node"] for r in q] == ["0", "1", "2", "3", "z"]
