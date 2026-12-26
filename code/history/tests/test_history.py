import json, pathlib, re, sys, datetime
import pytest
R = pathlib.Path(__file__).resolve().parents[3]
for k in ("build", "report", "data", "finance"): sys.modules.pop(k, None)
sys.path.insert(0, str(R/"code/history"))
import build, report, finance as FN
from data import *
L = lambda n: json.loads((R/f"data/history/{n}.json").read_text(encoding="utf-8"))
YR = build.YR
def test_tables_match_code(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "D", tmp_path); build.main(); q = sorted((R/"data/history").glob("*.json")); assert [p.name for p in q] == sorted(p.name for p in tmp_path.glob("*.json"))
    for p in q: assert json.loads(p.read_text(encoding="utf-8")) == json.loads((tmp_path/p.name).read_text(encoding="utf-8")), p.name
def test_reports_match_code():
    for p, f in report.FILES.items(): assert p.read_text(encoding="utf-8") == f(), p.name
def test_claims_and_flows_reference_registries():
    for c in L("historical_claims"): assert c["asset"] in ASSETS and c["source"] in SRC and SRC[c["source"]][5].startswith("http")
    for f in L("financing_claims"):
        assert f["source"] in SRC and f["currency"] in ("USD", "KZT") and (f["amount"] is None or f["amount"] > 0) and all(a in ASSETS for a in f["assets"]), f["id"]
def test_every_asset_and_source_used():
    Q = L("historical_claims"); assert {c["asset"] for c in Q} == set(ASSETS)
    used = {c["source"] for c in Q} | {f["source"] for f in L("financing_claims")} | {s["source"] for s in L("ownership_snapshots")} | {k["source"] for k in L("careers_historical")} | {t["source"] for t in L("trans_world_dossier")} | {b for x in L("historical_bank_registry")["banks"] for b in x["sources"]} | {c["source"] for c in L("historical_bank_registry")["bank_count"]} | {c["source"] for c in L("historical_bank_registry")["licences_cancelled"]} | {x["source"] for x in L("historical_bank_shareholders")+L("historical_credit_flows")["flows"]+L("collateral_registry")} | {s["source"] for c in L("historical_credit_flows")["reinvestment_chains"] for s in c["steps"]} | {s for x in L("source_conflicts") for s in x["sources"]} | {x["source"] for x in L("halyk_state_relations")["ledger"]+L("halyk_state_relations")["before_support"]+L("capital_flow_graph")["roles"]+L("eurasian_bank_track")["steps"]} | {s for o in L("halyk_state_relations")["options"] for s in o["sources"]} | {L("halyk_state_relations")["decree_644"]["source"]} | {s for c in L("foreign_source_families")["swiss_cases"] for s in c["sources"]} | {x["source"] for x in L("foreign_source_families")["mfi_findings"]+L("foreign_source_families")["foia"]}
    replaced = {x["old"] for c in Q for x in c.get("corrections", []) if x["field"] == "source"}   # перепечатка, заменённая оригиналом, остаётся в реестре как история
    assert set(SRC)-used <= {"IMF96"} | replaced, set(SRC)-used
def test_dates_valid():
    for c in L("historical_claims")+L("ownership_snapshots"):
        d = c.get("event_date", c.get("date"))
        if d:
            assert re.fullmatch(r"\d{4}(-\d\d){0,2}", d), d; p = [int(x) for x in d.split("-")]; datetime.date(p[0], p[1] if len(p) > 1 else 1, p[2] if len(p) > 2 else 1)
def test_no_time_leak():
    """Событие не позже публикации; период не позже последнего документа об объекте."""
    for c in L("historical_claims")+L("financing_claims"):
        if YR(c["event_date"]) and YR(c["published"]): assert YR(c["event_date"]) <= YR(c["published"]), c["id"]
    S = {s["id"]: s for s in L("ownership_snapshots")}
    for r in L("historical_asset_registry"):
        last = max([YR(SRC[s][2]) or 0 for s in r["sources"]]+[2012 if r["later_owner_in_ranking"] else 0])
        for p in r["periods"]: assert p["start"] < p["last_confirmed"] <= last+1, r["id"]
def test_bank_founding_before_events():
    Q = L("historical_claims")
    for b in L("historical_bank_registry")["banks"]:
        if YR(b["founded"]): assert all(YR(c["event_date"]) >= YR(b["founded"]) for c in Q if c["asset"] == b["id"] and c["event_date"]), b["id"]
def test_shares_consistent():
    for s in L("ownership_snapshots"):
        assert all(0 < h["share"] <= 100 for h in s["holders"]) and s["total_known"] <= 100.0001, s["id"]
    for c in L("historical_claims"): assert c["stake_pct"] is None or 0 < c["stake_pct"] <= 100
def test_management_tender_not_ownership():
    for c in L("historical_claims"):
        if c["mechanism"] in (MAN, CON, AWD, FN.ANNOUNCE, FN.AGR, FN.INTENT): assert not c["is_ownership"] and c["price_usd_m"] is None, c["id"]
def test_money_kinds_kept_apart():
    F = L("financing_claims"); assert {"платёж", "обязательство вложить", "принятый долг", "фактические вложения"} <= {f["kind"] for f in F}
    for c in L("historical_claims"): assert not (c["price_usd_m"] and c["pledged_usd_m"] and c["price_usd_m"] == c["pledged_usd_m"])
def test_graph_matches_registry():
    g = L("financial_flows"); n = {x["id"] for x in g["nodes"]}; assert {e["id"] for e in g["edges"]} == {f["id"] for f in L("financing_claims")} and all(e["source"] in n and e["target"] in n for e in g["edges"])
    page = (R/"docs/history/index.html").read_text(encoding="utf-8"); d = json.loads(re.search(r"const D=(\{.*?\}),\$=", page, re.S).group(1))
    assert {f["id"] for f in d["F"]} == {f["id"] for f in L("financing_claims")} and {c["id"] for c in d["Q"]} == {c["id"] for c in L("historical_claims")} and {s["id"] for s in d["SN"]} == {s["id"] for s in L("ownership_snapshots")}
    assert 'max="2012"' in page
def test_entities_not_merged():
    E = {e["id"]: e for e in L("legal_entities")["entities"]}
    for p in L("legal_entities")["not_merged"]: assert p["a"] in E and p["b"] in E and E[p["a"]]["name"] != E[p["b"]]["name"]
def test_conflicts_kept_with_status():
    X = L("source_conflicts"); assert all(len(x["values"]) >= 2 and len(x["values"]) == len(x["sources"]) and x["status"] and all(s in SRC for s in x["sources"]) for x in X)
    k = {(x["asset"], x["field"]) for x in X}; assert {("mmg", "доля"), ("kazchrome", "цена"), ("shnos", "покупатель"), ("ktk", "размер пакета банка")} <= k
def test_first_pass_audit():
    s = L("summary"); assert sum(s["first_pass_check"].values()) == 100
    for c in L("historical_claims")[:100]:
        if c["check"] == FN.NOT: assert c["note"], c["id"]
def test_dependent_sources_not_counted_twice():
    assert not build.independent("LUND", "USGS97") and not build.independent("SHN01", "PKZ04") and build.independent("CCG99", "PKZ04") and not build.independent("CCG99", "CCG99W")
def test_unknown_stays_unknown():
    s = L("summary"); assert sum(s["first_holder_kind"].values()) == s["first_holder_assets"] and s["first_holder_later_in_ranking"]["не установлено"] > 0
    assert any(f["amount"] is None for f in L("financing_claims"))
def test_no_winner_hypothesis():
    H = L("accumulation_hypotheses"); assert "не выбран" in H["verdict"] and len(H["hypotheses"]) == 6

import banks3 as B3
def test_evidence_grades():
    for c in L("historical_claims"): assert c["evidence"] in "ABCD", c["id"]
    for x in L("historical_bank_shareholders")+L("historical_credit_flows")["flows"]+L("collateral_registry"): assert x["evidence"] == B3.CLS(x["source"]) and x["source"] in SRC
def test_control_forms_valid_and_distinct():
    forms = L("bank_industry_network")["control_forms"]; assert len(set(forms)) == len(forms) == 9
    for z in L("collateral_registry"): assert z["form"] in forms and z["asset"] in ASSETS, z["id"]
    for x in L("historical_bank_shareholders"): assert x["form"] in forms and x["bank"] in ASSETS and (x["share"] is None or 0 < x["share"] <= 100)
def test_bank_shares_not_over_100():
    from collections import defaultdict
    t = defaultdict(float)
    for x in L("historical_bank_shareholders"):
        if x["form"] not in (B3.PLG, B3.BEN) and x["share"]: t[(x["bank"], x["date"])] += x["share"]
    assert all(v <= 100.0001 for v in t.values()), t
def test_bta_support_not_summed():
    F = {f["id"]: f for f in L("historical_credit_flows")["flows"]}; assert F["K07"]["amount"] == 60 and F["K08"]["amount"] == 62 and F["K07"]["lender"] != F["K08"]["lender"]
    t = "".join(p.read_text(encoding="utf-8") for p in (R/"reports/history").glob("*.md")); assert not re.search(r"\$122 млн|\$212 млн[^»]", t) and "212 млн»" in t
    assert "не суммиру" in L("historical_credit_flows")["note"]
def test_halyk_pledge_not_linked_to_almex():
    t = (R/"reports/history/HALYK_PRIVATIZATION.md").read_text(encoding="utf-8"); assert "не задокументирована" in t
    for z in L("collateral_registry"): assert "Алмекс" not in z["holder"]
    assert all(f["source"] != "MAR01" or "Алмекс" not in f["borrower"] for f in L("historical_credit_flows")["flows"])
def test_unknown_amounts_stay_none():
    F = {f["id"]: f for f in L("historical_credit_flows")["flows"]}; assert F["K01"]["amount"] is None and F["K03"]["amount"] == 6900 and "номинал" in F["K28"]["evidence_note"]
def test_conflicts_classified():
    for x in L("source_conflicts"): assert x["kind"] in ("дата", "доля", "цена", "механизм", "владелец", "название") and len(x["original_wording"]) >= 2, x["id"]
def test_page_has_bank_layer():
    page = (R/"docs/history/index.html").read_text(encoding="utf-8"); d = json.loads(re.search(r"const D=(\{.*?\}),\$=", page, re.S).group(1))
    assert {f["id"] for f in d["BC"]} == {f["id"] for f in L("historical_credit_flows")["flows"]} and {z["id"] for z in d["BZ"]} == {z["id"] for z in L("collateral_registry")} and len(d["BS"]) == len(L("historical_bank_shareholders"))

def test_ownership_pledge_and_beneficial_control_kept_apart():
    cats = set(B3.CATEGORY.values()); assert len(cats) == len(B3.CATEGORY)
    for x in L("historical_bank_shareholders") + L("collateral_registry"): assert x["category"] == B3.CATEGORY[x["form"]]
    # залог не входит в сумму долей и не записан как владение того же держателя на ту же дату
    sh = L("historical_bank_shareholders")
    pl = {(x["bank"], x["date"], x["holder"]) for x in sh if x["form"] == B3.PLG}
    own = {(x["bank"], x["date"], x["holder"]) for x in sh if x["form"] == B3.DIR}
    assert not (pl & own)
    # показания стороны о бенефициаре не превращаются в запись о владении
    for c in L("historical_claims"):
        if c["claim_type"] == B3.PARTY: assert c["stake_pct"] is None or c["mechanism"] in (B3.BAL, B3.ANN), c["id"]
def test_halyk_option_payments_total():
    F = {f["id"]: f for f in L("historical_credit_flows")["flows"]}; assert F["K43"]["amount"] + F["K58"]["amount"] == 19981

def test_state_ledger_flows_and_balances_apart():
    import halyk_state as HS
    D = L("halyk_state_relations"); led = {x["id"]: x for x in D["ledger"]}
    assert {x["kind"] for x in D["ledger"]} <= {"поток", "остаток"} and {x["category"] for x in D["ledger"]} <= set(HS.CATS)
    assert sum(x["amount_kzt_m"] for x in D["ledger"] if x["category"] == "прямая капитализация") == 60000
    # то, что пересекается, перечислено и не складывается
    ns = {x["item"] for x in D["not_summed"]}; assert {"G03", "G21", "G22", "G24", "G25"} <= ns
    assert all(led[i]["kind"] == "остаток" for i in ("G07", "G21", "G22"))
    assert "не государственный расход" in led["G24"]["note"]
def test_documented_money_is_conserved():
    P = {p["party"].split(" ")[0]: p["net_equity_cash"] for p in L("halyk_state_relations")["participants"]}
    assert P["государство"] == 8296 and P["банк"] == -22436 and P["«Алмэкс»"] == 14140
    assert P["государство"] + P["банк"] + P["«Алмэкс»"] == 0
    assert P["миноритарные"] is None and P["заёмщики"] is None
def test_unknown_terms_stay_none():
    D = L("halyk_state_relations"); assert D["economics"]["deposit"]["rate_paid"] is None
    assert all(o["premium"] is None and o["approvals"] is None for o in D["options"])
    assert L("eurasian_bank_track")["world_bank_table_date"] is None
def test_counterfactuals_kept_apart():
    C = L("counterfactuals"); assert "не установленные факты" in C["note"]
    assert all("контрфакт" not in (x["note"] or "") for x in L("halyk_state_relations")["ledger"])
    assert [s["block_discount"] for s in C["scenarios"]] == [0, 0.2, 0.4]
def test_gap_259_not_resolved_by_guess():
    G = L("halyk_state_relations")["gap_259"]; assert G["difference"] == 259 and G["verdict"].startswith("Не разрешено") and len(G["candidates"]) >= 3
def test_capital_flow_graph_is_money_only():
    G = L("capital_flow_graph"); nd = set(G["nodes"])
    for e in G["edges"]: assert e["source"] in nd and e["target"] in nd and "владение" not in e["kind"]
    assert all(set(r) >= {"financier", "acquirer", "risk", "owner_after", "income", "returned_to_state"} for r in G["roles"])
def test_halyk_reports_ru_en_agree():
    ru = (R/"reports/history/HALYK_CAPITAL_HISTORY.md").read_text(encoding="utf-8"); en = (R/"reports/history/HALYK_CAPITAL_HISTORY_EN.md").read_text(encoding="utf-8")
    for a, b in (("19 981", "19,981"), ("8 296", "8,296"), ("68 296", "68,296"), ("14 140", "14,140")): assert a in ru and b in en, (a, b)
def test_page_has_capital_mode():
    page = (R/"docs/history/index.html").read_text(encoding="utf-8"); d = json.loads(re.search(r"const D=(\{.*?\}),\$=", page, re.S).group(1))
    assert '"cap","Капитал"' in page and len(d["CG"]["edges"]) == len(L("capital_flow_graph")["edges"])
def test_pref_dividends_consistent_with_option_terms():
    E = L("halyk_state_relations")["economics"]; assert abs(E["irr_pref_with_dividends"] - E["contractual_pref_return"]) < 0.3
    assert E["irr_pref_without_dividends"] < E["irr_pref_with_dividends"]
def test_interested_parties_dates_without_verdict():
    I = L("halyk_state_relations")["interested_parties"]; assert "не доказывает" in I["conclusion"] and len(I["timeline"]) >= 8
    assert [t["date"] for t in I["timeline"]] == sorted(t["date"] for t in I["timeline"])
def test_pre_support_uses_contemporaneous_report():
    P = L("halyk_state_relations")["before_support"]; assert sum(x["source"] == "HAL08" for x in P) >= 10
def test_state_shares_in_private_trust_kept_as_trust():
    z = [x for x in L("collateral_registry") if x["id"] == "Z32"][0]; assert z["form"] == B3.TRU and z["category"] == "доверительное управление"
def test_remaining_preferred_shares_reconcile():
    L_ = {x["id"]: x for x in L("halyk_state_relations")["ledger"]}; assert L_["G32"]["amount_kzt_m"] == round(6232399 * 200.28 / 1e6)
    assert 196232499 - 150000000 - 40000000 - 6232399 == 100
def test_foreign_families_cover_all_sources():
    D = L("foreign_source_families"); ids = [s for f in D["families"] for s in f["sources"]]
    assert len(ids) == len(set(ids)) and D["domestic_sources"] + D["foreign_sources"] == len(SRC)
    assert all(f["sources"] for f in D["families"])
def test_leaks_are_pointers_not_ownership():
    import foreign_sources as FS
    for c in L("historical_claims"):
        if c["source"] in FS.LEAK_SRC:
            assert c["stake_pct"] is None and c["claim_type"] != B3.PARTY and ("не установлен" in (c["note"] or "") or "не найдено" in (c["note"] or "")), c["id"]
def test_indictments_are_party_positions():
    for c in L("historical_claims"):
        if c["source"] in ("DOJG03", "DOJG04"): assert c["claim_type"] == B3.PARTY and "позиция обвинения" in c["note"].lower()
def test_closed_investigations_marked_closed():
    for c in L("foreign_source_families")["swiss_cases"]: assert c["status"].startswith("закрыто")


def test_halyk_ownership_graph_sums_and_unknowns():
    """Снимки владения складываются в 100%, залог и бенефициары не суммируются, неизвестные стороны помечены."""
    import halyk_graph as HG
    assert HG.check() == []
    out = HG.output()
    for s in out["snapshots"]:
        assert all(r["form"] not in HG.SUMMED for r in s["extra"])
    unk = [e for e in out["edges"] if "не установлен" in e["source"] + e["target"] or "Не установленные" in e["source"]]
    assert unk and all(not e["known"] for e in unk)
    page = (R / "docs/history/index.html").read_text(encoding="utf-8")
    assert '"hg","Граф Народного"' in page and "function hg()" in page
def test_index_only_sources_marked():
    import foreign_sources as FS
    for k in FS.INDEX_ONLY:
        s = B3.SRC3[k]; assert s[4] == FS.SNIP and s[6].startswith(FS.INDEX_MARK), k
    cl = [c for c in L("historical_claims") if c.get("source") in FS.INDEX_ONLY or c.get("src") in FS.INDEX_ONLY]
    assert cl and all("поисковому индексу" in (c.get("note") or "") for c in cl)
def test_almex_2004_note11_and_cashflow_arithmetic():
    n11 = [9283171, 5862551, -672, -114728, -14904, 3324602, -18316848]
    assert sum(n11) == 23172
    assert abs(18316848 - (12454296 + 5862551)) <= 1
    cf = [14039249, -5862701, -47528417, 14192793, 20981668, -1080200, 33690]
    assert sum(cf) == -5223918 and 5862701 - 5862551 == 150
    assert 34729498 - 6279093 - 12454296 - 5862551 == 10133558
    kmg = {"loans": (6105694, 1196362), "dep": (72995966, 627549)}
    assert kmg["loans"][0] - kmg["loans"][1] == 4909332 and kmg["dep"][0] - kmg["dep"][1] == 72368417
    c = L("historical_claims"); t = " ".join(x["note"] or "" for x in c if x["source"] == "ALMXFS04")
    assert "4 093 439" in t and "23 172" in t
def test_marchenko_layer_and_almex_conflicts():
    K = [x for x in L("careers_historical") if x["person"] == "Г. Марченко"]
    assert len(K) >= 6 and any("помощник президента" in x["role"] for x in K)
    X = L("source_conflicts"); f = {x["field"] for x in X if x["asset"] in ("almex", "halyk")}
    assert {"дата получения контроля над банком", "доля группы в банке на 30.09.2004"} <= f
def test_halyk_2004_share_balance_closes():
    # 01.07 → 27.09.2004: «Дельта» + «Азия-Инвест» → серия 16.09; прочие ← серия 21.09; +13 у «Алмэкса»
    assert 4077431 + 7202837 == 11280268
    others_0107 = 74060461 - 57432451 - 7202837 - 7156566
    assert 13548862 - others_0107 == 11280255
    assert 11280268 - 11280255 == 13 == 70533075 - 57432451 - 13100611
    assert 87161072 - 13100611 == 74060461
    # сценарии дохода (тыс. ₸)
    assert 34729498 - 6279093 - 12454296 - 5862551 - 4093439 == 6040119
def test_sept_2004_series_recorded():
    c = [x for x in L("historical_claims") if x["source"] == "KASEW040921"]
    assert any("778,78" in (x["note"] or "") for x in c) and any("ГИПОТЕЗЫ" in (x["note"] or "") for x in c)
    E = L("halyk_ownership_graph")["edges"]; assert sum(1 for e in E if e["date"] in ("2004-09-16", "2004-09-21") and not e["known"]) == 2
def test_halyk_2006_trace_arithmetic():
    assert 736122100 == 10 * (70533075 + 3079135)
    assert round(736122100 / (899016660 - 1633610) * 100, 2) == 82.03
    assert 899016660 - 736122100 - 1633610 == 161260950 >= 11280255 * 10
    assert 39023403 - 34634779 == 4388624

def test_coupon_layer():
    C = L("coupon_privatization"); S = {x["id"] for x in L("source_dependency")["sources"]}
    assert len(C["funds"]) >= 10 and {f["no"] for f in C["funds"]} >= {"041", "169"}
    assert all(s in S for f in C["funds"] for s in f["sources"]) and all(e["ref"] in S for e in C["edges"]) and all(f["source"] in S for f in C["funnel"])
    nodes = {r.split(",")[0] for r in (R/"data/elite/nodes.csv").read_text(encoding="utf-8-sig").splitlines()[1:]}
    assert all(f["ranking_node"] in nodes for f in C["funds"] if f["ranking_node"])
    assert any("Кулибаев" in a for a in C["absent"]) and len(C["not_linked"]) >= 3
    assert all(h["refute"] for h in C["hypotheses"])
    # 1,1 млрд купонов → 3,1 млрд ₸ номинала ≈ 2,8 ₸ на купон
    assert round(3.1 / 1.1, 1) == 2.8 and round(90 / 1100 * 100) == 8

def test_altynalmas_2008_shares_and_coupon_concentration():
    assert round(13168 / 47406 * 100, 2) == 27.78 and round((13168 + 32483) / (47406 + 32483) * 100, 2) == 57.14
    assert round(424403034 / 725032533 * 100, 1) == 58.5
    Q = L("historical_claims")
    assert any(c["asset"] == "altynalmas" and c["event_date"] == "2008-05" and c["stake_pct"] == 27.78 for c in Q)
    assert any(c["source"] == "WB97MP" and "Сверено визуально" in c["note"] for c in Q)

def test_atf_2000_shareholders_and_hatf_bound():
    sh = [x for x in L("historical_bank_shareholders") if x["bank"] == "atf" and x["date"] == "2000-08-04"]
    assert len(sh) == 6 and round(sum(x["share"] for x in sh), 1) == 97.6
    assert not any("лмэкс" in x["holder"] or "Кулибаев" in x["holder"] for x in sh)
    assert round(1.48 / 7.196878 * 100, 1) == 20.6 and round(2.96 / 7.196878 * 100) == 41

def test_hacc_lower_bound():
    eq, hal, re_, issue7 = 7226236, 5901842, 7196878, 13020620 * 100 // 1000
    assert eq - hal == 1324394 and round(hal / eq * 100) == 82
    assert re_ - (hal - issue7) == 2597098 and re_ > hal
    assert any(c["source"] == "ALMXFS04B" and "2 597 098" in c["note"] and c["note"].startswith("[по поисковому индексу") for c in L("historical_claims"))

def test_step32_early_traces():
    Q = L("historical_claims")
    assert any(c["source"] == "ALMXP06R" and c["event_date"] == "1996-06-24" for c in Q)
    assert any(c["source"] == "HAL02P9" and "H-DELTA" in c["note"] for c in Q)
    assert round((53 + 241 + 287228) / 1e6, 2) == 0.29

def test_step33_delta_and_careers():
    K = L("careers_historical")
    assert sum(1 for k in K if k["person"] == "Т. Кулибаев") >= 6
    assert any(c["source"] == "HSBK04MD" and "Азербаева, 58" in c["note"] for c in L("historical_claims"))
    assert any("H-OIL" in (c["note"] or "") for c in L("historical_claims"))

def test_step34_asia_invest_ratio():
    # шаг 71: 1,32 млн ₸ оказались капиталом Казтелепорта; расчётный признак ≈1 050 снят, исходные записи сохранены с пометкой
    q = [c for c in L("historical_claims") if "1,32 млн" in (c["note"] or "") and c["source"] in ("HSBK04M7", "KASE991222T")]
    assert len(q) == 2 and all("шагом 71" in c["note"] for c in q)
    assert "снят" in next(h for h in L("almex_origin_map")["hypotheses"] if h["id"] == "H-AI")["status"]
    assert any(c["source"] == "DFOAI" and "НЕ подтверждено" in c["note"] for c in L("historical_claims"))

def test_origin_map():
    O = L("almex_origin_map"); S = {x["id"] for x in L("source_dependency")["sources"]}
    assert O["target"]["unexplained_min_kzt_thousand"] == 2597098
    assert all(s in S for h in O["hypotheses"] for s in h["sources"]), [s for h in O["hypotheses"] for s in h["sources"] if s not in S]
    assert {h["id"] for h in O["hypotheses"]} >= {"H-ATF", "H-ACC", "H-DELTA", "H-OIL", "H-AI"} and len(O["requests"]) >= 6

def test_step36_channels():
    assert 5 + 17 + 29 + 5 == 56 and 23 + 19 + 41 + 10 == 93 and round(56 / 93 * 100) == 60
    C = L("coupon_privatization")
    assert any(h["id"] == "C6" for h in C["hypotheses"]) and any("канал 3" in f["step"] for f in C["funnel"])

def test_c6_registry_tally():
    A = {a["id"]: a for a in L("historical_asset_registry")}
    ids = ["zhez", "balkh", "karmet", "kazchrome", "ssgpo", "paz", "zhairem", "kazzinc", "uktmp"]
    passed = [i for i in ids if any(p["kind"] in ("иностранный", "совместный") or (i == "kazzinc" and "Metalou" in p["holder"]) for p in A[i]["periods"])]
    later_kz = [i for i in passed if A[i]["periods"][-1]["kind"] == "казахстанский"]
    assert len(passed) == 9 and len(later_kz) == 6, (passed, later_kz)

def test_step37_foreign_archives():
    Q = L("historical_claims")
    r = [c for c in Q if c["source"] == "ZGRESON"]
    assert r and "НА ПРЕДЪЯВИТЕЛЯ" in r[0]["note"] and r[0]["event_date"] == "2006-12-07"
    assert any(c["source"] == "IDB26" and c["claim_type"] != "факт" and "УКАЗАТЕЛЬ ИЗ УТЕЧКИ" in c["note"] for c in Q)


def test_step37c_shab_archive():
    Q = L("historical_claims")
    n = {c["event_date"]: c for c in Q if c["source"].startswith("SHAB9")}
    assert "ИМЕННЫХ" in n["1993-09-22"]["note"]
    assert "ТРАСТОВЫЕ МАНДАТЫ" in n["1995-02-22"]["note"]
    assert "НА ПРЕДЪЯВИТЕЛЯ" in n["1995-07-13"]["note"]
    assert "Kasachstan" in n["1995-08-28"]["note"] and "НЕ показывает" in n["1995-08-28"]["note"]
    assert "2 600 000" in n["1997-06-19"]["note"]
    assert any(c["source"] == "EPRESON" and "НЕ создавалась" in c["note"] for c in Q)


def test_step38_zhairem_chain():
    Q = [c for c in L("historical_claims") if c["asset"] == "zhairem"]
    src = {c["source"] for c in Q}
    assert {"KARAV98ZH", "JGOKM02", "SHAB99OLBA", "SHAB99OLBB", "PECK04N"} <= src
    p = [c for c in Q if c["source"] == "PECK04N"][0]
    assert "НЕ СВЕРЕН" in p["note"] and p["claim_type"] != "факт"
    assert all(c["note"].startswith("[по поисковому индексу") for c in Q if c["source"] == "JGOKM02")
    assert any("оболочка" in c["note"] for c in Q if c["source"] == "SHAB99OLBA")
    cp = L("coupon_privatization")
    assert any("Тутынушы" in f["name"] for f in cp["funds"])
    assert any(e["target"] == "Olberg Holding AG (Цуг)" for e in cp["edges"])


def test_step39_rule_and_us_case():
    Q = L("historical_claims")
    r = [c for c in Q if c["asset"] == "zhairem" and "РАСЧЁТ ПО НОРМЕ" in c["note"]][0]
    assert "2,31" in r["note"] and "НЕ ВЫВОД О НАРУШЕНИИ" in r["note"]
    us = [c for c in Q if c["asset"] == "nakosta_ext"]
    assert all(c["claim_type"] != "факт по документу" for c in us if c["source"] in ("USAMC05", "USCMP04", "USDEP16A", "USDEP16C"))
    assert any("нельзя" in c["note"] for c in us if c["source"] == "USDEP16C")
    srcs = json.dumps(L("historical_claims"), ensure_ascii=False)
    for name in ("Куркаев", "Kurkaev", "Krukayev", "Kiritchenko", "Кириченко"):
        assert name not in srcs
def test_step40_aviso_hypothesis():
    d = L("aviso_hypothesis"); h = d["hypothesis"]
    assert h["id"] == "H-AVISO" and h["confirm"] and h["refute"] and h["against_note"] and h["recipients"] and all(r["final"] for r in h["recipients"]) and "не подтверждена" in h["status"]
    Q = [c for c in L("historical_claims") if c["asset"] == "aviso"]
    assert len(Q) >= 10 and all(c["event_date"][:4] <= "1995" or c["source"] in ("JAMES99", "ECHR06NAK", "EVI127107", "TIMEKZ14", "OTS14LG", "TENGRI15") for c in Q)
    # версия следствия и позиция стороны не выдаются за факт
    assert all(c["claim_type"] != "факт по документу" for c in Q if c["source"] in ("KOMM99AV", "KOMM99SM", "KOMM94MOD", "AQMOLA21", "INFORM16"))
    # частные лица и обвинения третьим лицам из показаний — не вносятся
    blob = json.dumps([Q, d], ensure_ascii=False)
    for bad in ("Смоленск", "Байназаров", "Нечаев", "Аманов", "Гайтукаев", "Ковальков"): assert bad not in blob, bad
    assert all(r["result"] != "есть совпадение корня названия — требует ручной проверки, связью не считается" or r["hits"] for r in d["participants_matched"])
def test_step41_deval_cards():
    d = L("deval_hypothesis"); S = {s["id"] for s in L("source_dependency")["sources"]}
    assert d["hypothesis"]["confirm"] and d["hypothesis"]["refute"] and d["cards"]
    for c in d["cards"]:
        assert [x["step"] for x in c["steps"]] == ["ухудшение до продажи", "заниженная цена", "восстановление после продажи", "перепродажа иностранцу с премией"], c["asset"]
        assert all(x["status"] in ("документ", "косвенно", "не установлено", "против") and x["sources"] and set(x["sources"]) <= S for x in c["steps"]), c["asset"]
        assert c["alternatives"] and c["comparator"]
        assert c["chain_complete"] == all(x["status"] == "документ" for x in c["steps"])
    # отраслевой фон обязателен и берётся из источника
    assert all(v["source"] in S for v in d["sector_background"].values())
def test_step41_mgmt_graph():
    d = L("mgmt_rotation"); names = {p for p, *_ in FN.CAREER}
    assert d["matches"] and {"P5"} <= set(d["counts"])  # контрольный (ожидаемый) паттерн присутствует
    for m in d["matches"]:
        assert m["alternatives"] and m["refute_if"] and len(m["sequence"]) >= 2
        # люди — либо уже названные в проекте, либо роли
        assert m["person"] in names or not re.search(r"^[А-ЯA-Z]\. ", m["person"]), m["person"]
    blob = json.dumps(d, ensure_ascii=False)
    for bad in ("Салихов", "Сарсенов", "Крымкулов", "Гинатулин", "Абишев", "Саддики", "Бизаков"): assert bad not in blob, bad
def test_no_private_names_anywhere():
    # фамилии частных лиц из судебных материалов не должны попадать ни в данные, ни в отчёты
    for p in list((R/"data/history").glob("*.json")) + list((R/"reports/history").glob("*.md")) + [R/"docs/history/index.html"]:
        t = p.read_text(encoding="utf-8")
        for bad in ("Kiritchenko", "Кириченко", "Куркаев", "Kurkaev", "Krukayev", "Petron"): assert bad not in t, (p.name, bad)
def test_step44_sugar_and_ties():
    d = L("sugar_case"); h = d["hypothesis"]
    assert h["id"] == "H-SUGAR" and h["confirm"] and h["refute"] and h["not_claimed"]
    assert {t["layer"] for t in d["ties"]} == {"социальная", "финансовая"}
    # самая ранняя документированная дата социальной связи — не 1992 год
    assert all(t["earliest_documented"] in (None, "2010") for t in d["ties"] if t["layer"] == "социальная")
    # 1992 → приватизация: финансовая цепочка не установлена
    assert any(t["layer"] == "финансовая" and "авизо" in t["a"] and t["status"] == "не установлено" for t in d["ties"])
    av = L("aviso_hypothesis")["hypothesis"]; assert "revision_2026_12_20" in av
    reg = {x["id"] for x in L("hypothesis_register")}; assert {"H-AVISO", "H-DEVAL", "H-MGMT", "H-SUGAR", "H-ATF"} <= reg
    # частные лица из венского дела и банкир — только ролями
    blob = json.dumps(d, ensure_ascii=False)
    for bad in ("Кошляк", "Koshlyak", "Тимралиев", "Хасенов", "Zeitlinger"): assert bad not in blob, bad
def test_step45_rr_metal():
    m = L("metal_rr"); dv = L("deval_hypothesis")
    assert {c["asset"] for c in dv["cards"]} >= {"lead", "tekeli"} and dv["summary"]["chain_complete"] == 0
    assert m["managers"][0]["assets"] == ["lead", "tekeli"] and m["managers"][0]["alternatives"] and m["managers"][0]["refute_if"]
    assert "нет" in m["sugar_metal_flows"]["result"]  # потоки сахар↔металлургия не установлены
    Q = {c["source"]: c for c in L("historical_claims") if c["asset"] in ("lead", "tekeli")}
    assert {"P637", "P1187", "P698"} <= set(Q)
    # управление — не собственность, цены нет
    assert all(c["price_usd_m"] is None for c in L("historical_claims") if c["asset"] in ("lead", "tekeli") and c["mechanism"] == "управление")
    assert L("mgmt_rotation")["counts"]["P6"] == 1
def test_step46_restruct():
    d = L("restruct_hypothesis"); h = d["hypothesis"]
    assert h["id"] == "H-RESTRUCT" and h["confirm"] and h["refute"] and "не утверждает" in h["not_claimed"]
    for c in d["chains"]:
        st = {s["step"]: s for s in c["steps"]}
        # стоимость, платежи и судьба обязательств документами не установлены — не выдаём их за установленные
        assert st["стоимость активов и платежи"]["status"] == "не установлено" and st["судьба обязательств"]["status"] == "не установлено"
        # вывод аналитика о собственнике не повышается до документа (кейсы, где источник — Пек)
        if "PECK04SH" in st["собственник"]["sources"]: assert st["собственник"]["status"] != "документ"
    X = [x for x in L("source_conflicts") if x["asset"] == "ypm"]; assert any("владел" in x["field"] for x in X)
    assert "H-RESTRUCT" in {x["id"] for x in L("hypothesis_register")}
def test_step47_kazzinc_restruct():
    d = L("restruct_hypothesis"); c = [x for x in d["chains"] if x["case"].startswith("Три")][0]
    st = {s["step"]: s for s in c["steps"]}
    assert st["отделение ценных активов"]["status"] == "документ" and st["стоимость активов и платежи"]["status"] == "не установлено"
    Q = [q for q in L("historical_claims") if q["source"] in ("P1453", "P890")]; assert len(Q) == 2


def test_removed_surname_hashed():
    """Фамилия, удалённая из истории по решению владельца, проверяется только по хешу, чтобы не хранить её в репозитории."""
    import hashlib, re as _re
    H = {(4, "7f9b8afa4d00835eadb5e352e6912edfb6edc2abc86d4a1658434315c1b8f67a")}
    root = R
    for d in ("data", "reports", "docs", "code"):
        for p in (root / d).rglob("*"):
            if not p.is_file() or p.suffix not in (".py", ".json", ".md", ".html", ".csv", ".txt"): continue
            for w in set(_re.findall(r"[A-Za-z]{4,}", p.read_text(errors="ignore"))):
                for n, h in H:
                    assert len(w) != n or hashlib.sha256(w.lower().encode()).hexdigest() != h, p.name


def test_step48_ypm_end_value():
    d = L("restruct_hypothesis"); c = [x for x in d["chains"] if x["case"].startswith("Шымкентский")][0]
    st = {s["step"]: s for s in c["steps"]}
    assert st["оценка активов в конце цикла"]["status"] == "пресса"
    assert any(x["asset"] == "kazzinc" and "1997" in x["field"] for x in L("source_conflicts"))

def test_step49_dormant_and_compensation():
    d = L("dormant_hypotheses"); p = d["profit_2002"]; c = d["compensation"]
    assert p["pretax"] - p["writeback"] == p["pretax_excluding_writeback"] == -1524890
    assert p["net"] == 1871163
    assert sum(r["amount_kzt_thousand"] for r in d["repayments"]) == d["total_repaid_kzt_thousand"] == 629874
    assert c["issue_kzt_thousand"] == 12500000 and c["outstanding"][0]["amount_kzt_thousand"] == 7070000
    assert d["dividends"]["common_declared"] == 0 and d["dividends"]["preferred_paid_2003"] == 383142
    assert {"H-DORMANT", "H-COMP"} <= {h["id"] for h in d["hypotheses"]}
    assert {"H-DORMANT", "H-COMP"} <= {h["id"] for h in L("hypothesis_register")}
    assert all(h["confirm"] and h["refute"] and h["not_claimed"] and set(h["sources"]) <= set(SRC) for h in d["hypotheses"])
    assert all(r["amount"] != 12500 for r in L("financing_claims") if r["source"] == "MAOKO02")
    assert {r["year"] for r in d["early_related_party_balances"]} == {1998, 1999, 2000}
    assert not build.independent("CHHAL02", "HAL02")
    assert not build.independent("CHHAL04", "HAL04F")


def test_step50_preprivilege_mechanisms():
    d = L("dormant_hypotheses"); e = d["prepriv"]
    assert {"H-PREDEBT", "H-PENSION-AGENT", "H-GSEC-TAX", "H-FX-HEDGE", "H-TRADE-FUND"} <= {h["id"] for h in L("hypothesis_register")}
    assert e["lost_assets_pct_lower_bound"] == 65 and e["lost_assets_date"] == "1992-12-31"
    assert sum(x["amount"] for x in e["allocations"][:2]) == 42536
    assert all(x["kind"] in {"бюджетное назначение", "ассигнования"} for x in e["allocations"])
    p = e["pension"]
    assert (p["planned_borrowing"], p["planned_return"]) == (10403400, 14171700)
    assert p["net_to_fund"][-1] == dict(year=1997, amount=900000, estimated=True)
    assert [x["tax_effect"] for x in e["securities"]] == [253171,568226,707496]
    assert e["fx"]["amount"] == 939991 and e["fx"]["settlement_date"] > e["fx"]["receivable_date"]
    assert all(x["source"] in SRC and x["kind"] for x in e["links"])
    assert len(e["links"]) == 13 and len({x["kind"] for x in e["links"]}) >= 5
    assert not build.independent("BUD94EXEC", "BUD94SAV")
    assert not build.independent("IMF98PF", "IMF98")
    assert not any(f["source"] in {"BUD94EXEC","BUD97SAV","PEN97BUD","WB93SAV"} for f in L("financing_claims"))

def test_step51_counterparties():
    d = L("dormant_hypotheses")
    c = d["counterparties"]
    ids = {h["id"] for h in L("hypothesis_register")}
    assert {"H-NPF-FOUNDERS","H-OIL-PROJECT","H-OIL-NOTES","H-POST-RESTRUCT","H-OIL-BONDS"} <= ids
    assert len(c["links"][:28]) == 28
    assert {x["group"] for x in c["links"][:28]} == {"npf","oil","post"}
    assert all(x["source"] in SRC and x["kind"] for x in c["links"])
    assert [r["pct"] for r in c["npf_stakes"]]==[20.8,10.18,5,10]
    assert c["npf_stakes"][1]["date"]=="2003-05"
    assert c["post"]["office_reduction_plan"]==300 and c["post"]["savings_plan_kzt_thousand"]==100000
    assert c["post"]["repayment_date"]=="2003-02-17"
    assert c["oil"]["collateral_deposit_kzt_thousand"]==11800000
    assert c["oil"]["facility_usd_m"]==c["oil"]["refinance_usd_m"]==81.6
    assert round(sum(c["bond"][x] for x in ("bank_pct","pension_pct","other_pct")),2)==100
    assert not any(f["source"] in {"KTO04AUD","EBRD28462","POST99DEC","POST00PROG","POST00AGM","POST03MEM","ISDBPOST14","NPF99REU"} for f in L("financing_claims"))


def test_step52_payment_infrastructure():
    c=L("dormant_hypotheses")["counterparties"]; a,b=c["npc"]["stakes"]
    import archive_round56 as a56
    assert len([x for x in c["links"][:124] if x["group"] in {"npc","npf","post","oil"} and x["source"] not in a56.sources])==58 and len([x for x in c["links"] if x["group"]=="npc"])==26
    assert b["capital_kzt_thousand"]-a["capital_kzt_thousand"]==500000
    assert a["shares"]==b["shares"]==27650 and a["investment_kzt_thousand"]==b["investment_kzt_thousand"]==138250
    assert round(100*a["investment_kzt_thousand"]/a["capital_kzt_thousand"],2)==a["halyk_pct"]
    assert round(100*b["investment_kzt_thousand"]/b["capital_kzt_thousand"],2)==b["halyk_pct"]
    assert c["post"]["management_end"]=="2001-05-10"
    assert c["post"]["repayment_date"] < c["post"]["bond_placement_date"]
    assert {h["id"] for h in L("hypothesis_register")} >= {"H-NPC","H-CARD-INFRA","H-POST-REFINANCE"}
    assert len(c["npc"]["card_earnings_conflict"])==2

def test_step53_npc_lifecycle():
    c=L("dormant_hypotheses")["counterparties"]["npc"]
    p=c["purchase_2005"]
    assert p["shares"]*p["price_kzt"]==p["calculated_gross_kzt"]==170508200
    assert p["seller"] is None
    assert len(c["later"])==3 and c["losses"][-1]["loss_m"]==80.4
    assert {"H-NPC-STAKE","H-NPC-COMPETITION"} <= {h["id"] for h in L("hypothesis_register")}

def test_step54_telecom_venture_and_career_networks():
    d=L("dormant_hypotheses"); c=d["counterparties"]; h={x["id"]:x for x in d["hypotheses"]}
    assert {"H-DIANETLINE", "H-TELECOM","H-VENTURE-JV","H-ALMATY-VC","H-ABG-TELECOM","H-CAREER-NET","H-KTC-PRIV","H-KTC-VISOR"} <= set(h)
    import archive_round55 as a55, archive_round56 as a56
    old_links=[x for x in c["links"][:124] if x["source"] not in a55.sources and x["source"] not in a56.sources]
    assert len(old_links)==101
    for g,n in {"career":11,"telecom":23,"venture":9}.items():
        assert len([x for x in old_links if x["group"]==g])==n
    assert not any("Кулибаев" in x["origin"] and "Visor" in x["destination"] for x in c["links"])
    assert any(x["date"]=="2004-01-05" and "Артыгалин" in x["origin"] and x["destination"]=="КазМунайГаз" for x in c["links"])
    assert any(x["date"]=="2004-01-05" and "Абдрахманов" in x["origin"] and x["destination"]=="KazTransCom" for x in c["links"])
    import archive_round54 as a54
    assert not any(f["source"] in a54.sources for f in L("financing_claims"))
    assert round(50/2600*100,2)==1.92
    assert "без" in h["H-KTC-VISOR"]["not_claimed"] or "Не выводить" in h["H-KTC-VISOR"]["not_claimed"]

def test_step55_ktc_sale_and_halyk_credit():
    d=L("dormant_hypotheses"); c=d["counterparties"]; k=c["ktc_sale"]; p=c["ktc_halyk_credit"]
    assert k["calculated_kmg_common"]==1192338
    assert k["calculated_gross_kzt"]==1728890100
    assert round(k["calculated_gross_kzt"]/1e6,1)==k["monthly_turnover_kzt_m"]
    assert k["exact_transaction_price"] is None and k["exact_transaction_share_count"] is None
    assert p["drawn_kzt_thousand"]==1200000 and p["ending_balance_kzt_thousand"]==0
    assert p["repayment_date"]<p["due_date"] and p["acquisition_financing"] is None
    assert len(c["links"][:131])==131 and all(x["group"]=="capital" for x in c["links"][131:])
    assert {"H-KTC-CONTRACT","H-KTC-HALYK-CREDIT"}<={h["id"] for h in d["hypotheses"]}
    assert not any(x["source"]=="KZTCDEC05" and x["is_ownership"] for x in L("historical_claims"))

def test_step56_npf_capital_and_asset_separation():
    d=L("dormant_hypotheses"); z=d["counterparties"]["npf_capital"]
    snapshots={r["date"]:r for r in z["snapshots"]}
    assert all(sum(h["shares"] for h in r["holders"])==r["shares"] for r in snapshots.values())
    assert snapshots["2003-05-03"]["holders"][0]["shares"]==312576
    assert round(snapshots["2003-05-03"]["holders"][0]["pct"],3)==69.461
    assert snapshots["2004-10-01"]["holders"][2]["shares"]==snapshots["2012-09-01"]["holders"][2]["shares"]==99920
    assert round(snapshots["2012-09-01"]["holders"][0]["pct"],4)==95.5981
    assert z["purchase_2003"]["new_shares"]+z["purchase_2003"]["kegoc_shares"]==266768
    assert z["purchase_2003"]["conditional_residual_kzt_thousand"]==133847
    assert z["purchase_2003"]["verified_kegoc_price_kzt_thousand"] is None
    assert z["own_parent_shares"]["basis"]=="пенсионные активы клиентов"
    assert z["own_parent_shares"]["price"] is None and z["exit"]["price"] is None
    assert sum(r["amount"] for r in z["kto_dividends_kzt_m"])==274
    assert z["group_commissions"][-1]["amount_kzt_m"]==0
    assert {"H-NPF-SELF-HOLD","H-NPF-COMMISSION"}<={h["id"] for h in d["hypotheses"]}

def test_step57_npf_portfolio():
    d=L("dormant_hypotheses"); p=d["counterparties"]["npf_portfolio"]
    r={x["date"]:x for x in p["snapshots"]}
    assert all(x["common"]+x["preferred"]==x["total"] for x in r.values() if x["common"] is not None)
    assert p["primary_2002"]["payment_kzt"] is None and p["primary_2002"]["source_of_funds"] is None
    assert round(100*r["2003-01-01"]["preferred"]/r["2003-01-01"]["preferred_outstanding"],2)==72.97
    assert p["jump_2009"]["end"]-p["jump_2009"]["start"]==100334636 and p["jump_2009"]["price"] is None
    assert r["2010-12-31"]["common"]*10==r["2012-12-31"]["common"]==r["2013-12-31"]["common"]
    assert len({r[date]["preferred"] for date in ("2010-12-31","2011-12-31","2012-12-31","2013-12-31")})==1
    assert r["2012-12-31"]["preferred_outstanding"]<r["2011-12-31"]["preferred_outstanding"]
    assert r["2014-12-31"]["holder"]=="ЕНПФ"
    assert "H-NPF-2009-JUMP" in {h["id"] for h in d["hypotheses"]}
    assert all(x["source"] in SRC for x in r.values())

def test_step58_early_capital():
    o=L("almex_origin_map"); e=o["early_capital"]; h={x["id"] for x in o["hypotheses"]}
    assert {"H-SPARTI","H-FOREIGN-PAIR","H-CHFM-PERIMETER","H-MMG-CASH"} <= h
    assert [r["other_assets_kzt_thousand"] for r in e["foreign_pairs"]]==[1957198,2166995]
    assert all(x["other_assets_kzt_thousand"]==x["other_liabilities_kzt_thousand"] for x in e["foreign_pairs"])
    assert e["cash_2003"]["opening_cash"]+e["cash_2003"]["operating_net"]+e["cash_2003"]["investing_net"]==e["cash_2003"]["closing_cash"]
    assert e["auction"]["payment_source"] is None and e["mmg"]["actual_contribution"] is None
    assert e["chimpharm"][0]["visor_shares"]-e["chimpharm"][1]["visor_shares"]==59010
    assert all(s in SRC for s in e["source_ids"])
    assert not any(x["source"] in {"CHFM03","CHFM04","KWR01MMG","VISOR03KZT"} for x in L("financing_claims"))
    assert "Не доказанный минимум" in o["target"]["note"]

def test_step59_nelson_capital():
    o=L("almex_origin_map"); n=o["early_capital"]["nelson"]
    assert n["announced_subscription"]["actual_payment_usd"] is None
    assert n["announced_subscription"]["korinth_halyk_pct"] is None
    assert n["auction_date"]<n["first_koa_oil"]<n["exit_date"]
    assert n["csfb"]["draw_2003_usd"]+n["csfb"]["draw_2004_usd"]==n["csfb"]["facility_usd"]
    assert n["csfb"]["guarantee_paid_usd"] is None
    assert n["chaparral"]["cash_at_acquisition_usd"]==0
    assert sum(x["shares"] for x in n["exits"])==566393162
    assert sum(x["proceeds_usd"] for x in n["exits"])==1241318582
    for x in n["cash"]:
        assert x["opening_cash"]+x["operating_net"]+x["investing_net"]+x["financing_net"]==x["closing_cash"]
    assert n["sparti_members"]["company"]=="EU GUARDLINE LLP"
    assert {"H-KORINTH-2000","H-NELSON-HSBK","H-NELSON-EII-TRACE","H-XENA-SPARTI"} <= {h["id"] for h in o["hypotheses"]}
    assert not any(x["source"] in {"NELRNS04","NELRNS05","NELSEC04","NELWSJ00"} for x in L("financing_claims"))

def test_step60_consortium_and_nelson_advance():
    o=L("almex_origin_map"); e=o["early_capital"]; c=e["consortium_perimeter"]; a=e["nelson"]["shareholder_advance"]
    assert c["auction_date"] < c["kipros"]["affiliation_date"] < c["kipros"]["disclosure_date"]
    assert c["kipros"]["controller_at_auction"] is None and c["bid_payment_source"] is None
    assert c["alt_taraz"]["bid_contribution"] is None and c["alt_taraz"]["historical_identity"] is None
    assert c["auction_date"] < c["alt_taraz"]["reported_buyout"]
    assert c["rakhimzhan"]["bidder_bin"] is None and len({x["bin"] for x in c["rakhimzhan"]["candidates"]} | {c["rakhimzhan"]["petroleum"]["bin"]})==3
    assert c["mercury"]["bidder_identity"] is None and c["raimbek"]["revenue"] is None
    assert a["opening_usd"]+a["interest_2003_usd"]-a["offset_warrants_usd"]==a["closing_usd"]
    assert a["warrants_gross_usd"]-a["offset_warrants_usd"]==a["warrants_net_equity_usd"]
    assert a["payer"] is None and a["payment_date"] is None and a["halyk_payment"] is None
    assert {"H-KIPROS-2001","H-ALTYN-TARAZ","H-RAKHIMZHAN-ID","H-CONSORTIUM-NET","H-MERCURY-SUCCESSION","H-NELSON-ADVANCE"} <= {h["id"] for h in o["hypotheses"]}
    import archive_round60 as r
    assert len(r.links)==13
    assert not any(x["source"] in r.sources for x in L("financing_claims"))
    assert all(s in SRC for s in r.sources)

def test_step61_mercury_trace():
    import archive_round61 as r
    o=L("almex_origin_map"); m=o["early_capital"]["mercury_trace"]; d=m["debt"]; l=m["lux"]
    assert m["origin_date"] < "2001-11-20" < m["transfer_date"] < m["ao_date"] < m["sale_date"]
    assert m["auction_bidder_rnn"] is None and m["auction_contribution"] is None and m["cash_settlement"] is None
    assert m["decision_2008"] < m["successor_registration_date"] and m["shareholders_at_decision"]==2 and m["transfer_act"] is None
    assert l["mercury_shares"]+l["sakiyev_shares"]==l["total_shares"] and l["paid_eur"]==l["total_shares"]*100 < l["authorized_eur"]
    assert l["founder_rnn"] is None and l["assets_value"] is None
    assert len(d["rows"])==11 and len(d["by_lender"])==6
    assert sum(x["balance_kzt_thousand"] for x in d["rows"])==sum(d["by_lender"].values())==d["row_sum"]==11927282
    assert d["halyk_balance"]==8030680 and d["delta"]==3 and d["halyk_pct"]==67.33 and d["auction_payment"] is None
    assert m["sale_price_kzt"]==640000000 and m["sale_shares"]==100000
    assert m["tsai_holdings"][0]["shares"]==m["tsai_holdings"][1]["shares"]==68860770
    assert {"H-MERCURY-SUCCESSION","H-MERCURY-CREDIT","H-MERCURY-TSKHAI"} <= {h["id"] for h in o["hypotheses"]}
    assert sum(h["id"]=="H-MERCURY-SUCCESSION" for h in o["hypotheses"])==1
    assert len(r.links)==31
    assert all(s in SRC for s in r.sources)
    assert not any(x["source"] in r.sources for x in L("financing_claims"))

def test_step62_family_caspian_and_exact_credit():
    import archive_round62 as r
    o=L("almex_origin_map"); m=o["early_capital"]["mercury_trace"]
    assert m["founder"]=="Цхай Яков Андреевич" and m["transferee"]=="Ли Татьяна Андреевна"
    assert len(m["family"]["relations"])==2
    assert m["family"]["transfer_price"] is None and m["family"]["auction_bidder_identity"] is None
    assert m["family"]["relations"][1]["disclosed"]=="2014-10-01"
    d=m["debt"]; e=d["exact"]
    assert sum(e["rows_kzt"])==e["total_kzt"]==d["printed_total"]*1000
    assert all(a//1000==b["balance_kzt_thousand"] for a,b in zip(e["rows_kzt"],d["rows"]))
    assert e["halyk_kzt"]==8030682370 and e["rounded_delta_explained"] and e["table_total_unit_conflict"]
    c=m["caspian"]
    assert c["mercury_participation"] is None and c["halyk_payment"] is None
    assert [h["pct"] for h in c["holdings"]]==[.00002,2.82,3.65,5.9]
    assert c["holdings"][-1]["basis"]!="уставный капитал"
    assert "H-TSKHAI-CASPIAN" in {h["id"] for h in o["hypotheses"]}
    assert len(r.links)==13 and not any(x["source"] in r.sources for x in L("financing_claims"))

def test_step63_dostar_early_archives():
    import archive_round63 as r
    o=L("almex_origin_map"); x=o["early_capital"]["dostar"]; h=x["hanwha"]
    assert h["capital_usd"]==625000==h["foreign_recorded_usd"]+h["dostar_nominal_usd"]
    assert h["foreign_approval_usd"]==375000 and h["dostar_nominal_usd"]==250000
    assert all(h[k] is None for k in ("dostar_paid_usd","payment_form","local_partner_bin","actual_privatization","actual_opening","halyk_funding"))
    assert x["registry"]["same_as_1995_partner"] is None
    assert x["bank"]["pct"]==7.94 and x["bank"]["press_pct"]==72 and not x["bank"]["reconciled"]
    assert x["bank"]["price"] is None and x["bank"]["actual_payment"] is None
    assert not x["market"]["contract_verified"] and x["market"]["price"] is None
    assert x["pharma"]["sold_pct"]+x["pharma"]["retained_pct"]==100 and x["pharma"]["founding_capital"] is None
    assert {"H-DOSTAR-HANWHA","H-DOSTAR-MARKETS","H-DOSTAR-PHARMA"} <= {h["id"] for h in o["hypotheses"]}
    assert len(r.links)==10 and sum(x[-1] for x in r.links)==1
    assert not any(f["source"] in r.sources for f in L("financing_claims"))

def test_step64_contacts_market_and_pond_provenance():
    import archive_round64 as r
    o=L("almex_origin_map"); x=o["early_capital"]["dostar"]; n=x["network_2000"]; m=x["market"]; p=x["ponds"]
    assert n["interview_date"]=="2000-09" and n["onion_tonnes"]==1000 and n["karatal_agreements_usd"]==1500000
    assert all(n[k] is None for k in ("onion_profit","onion_payee","actual_disbursement","bank_contribution","appointment_causality","halyk_funding"))
    assert x["registry"]["official_date"]=="1995-01-05" and x["registry"]["same_as_1995_partner"] is None
    assert m["registration_to_candidate_days"]==81 and m["bin"]!=m["later_bin"]
    assert not m["contract_verified"] and all(m[k] is None for k in ("price","seller","transfer_date","transfer_price"))
    assert p["creation_year"]==1960 and p["beach_count"]==4 and p["registration_date"]=="2013-12-06"
    assert all(p[k] is None for k in ("earlier_operator","privatization_date","seller","price","land_title","water_title","dam_title"))
    assert {"H-DOSTAR-SOCIAL-CAPITAL","H-DOSTAR-PONDS"} <= {h["id"] for h in o["hypotheses"]}
    assert len(r.links)==18 and sum(x[-1] for x in r.links)==1
    assert not any(f["source"] in r.sources or f["source"]=="ARIRANGTSK" for f in L("financing_claims"))

def test_step65_seven_rivers_sellers():
    import archive_round65 as r
    x=L("almex_origin_map")["early_capital"]["dostar"]["seven_rivers"]
    assert x["dostar_s_registration"]=="1998-04-02" and x["dostar_s_bin"] is None
    assert x["announced_krw"]==1240000000 and x["actual_subscription_payment"] is None
    assert x["caspian_shares"]==155000 and x["caspian_pct"]==50 and x["yuri_to_caspian_date"] is None
    assert [s["contract"] for s in x["sales"]]==["2013-04-29","2013-04-30"]
    assert {s["securities_transfer"] for s in x["sales"]}=={"2013-06-10","2013-06-28"}
    assert all(s["price"] is None and s["shares"] is None for s in x["sales"])
    assert x["full_control"]=="2013-06-28" and x["voting_shares_decision"]==801415 and x["later_shares_2016"]==2000000
    assert x["buyer_funds"] is None and x["halyk_funding"] is None
    assert not any(f["source"] in r.sources for f in L("financing_claims"))

def test_step66_ponds_lg_logycom_distinct_rights_and_sales():
    import archive_round66 as r
    o=L("almex_origin_map"); x=o["early_capital"]["dostar"]; p=x["ponds"]; g=x["lg"]; c=x["logycom"]
    assert p["reported_resale_period"]=="осень 2016" and p["land_title_reported_date"]=="2017-05-29"
    assert p["planned_investment_kzt"]==650000000 and all(p[k] is None for k in ("land_act_number","privatization_date","resale_price","trust_agreement","actual_investment","water_title"))
    assert x["market"]["court_outcome"] is None and not x["market"]["contract_verified"]
    assert g["lg_pct_1998"]==g["lg_pct_1999"]==g["lg_pct_2004"]==100
    assert g["planned_usd"]==9200000 and g["reported_investment_usd"]==8700000
    assert all(g[k] is None for k in ("seller","property_price","dostar_equity","dostar_receipts","halyk_funding"))
    assert c["entry_shares"]+c["second_shares"]==c["caspian_shares"]==sum(t["shares"] for t in c["exit_sales"])
    assert c["entry_paid_kzt"]+c["second_contract_kzt"]==c["exit_contract_total_kzt"]==sum(t["contract_kzt"] for t in c["exit_sales"])
    assert sum(c["register_2012"].values())-sum(c["auction_shares"])==1 and c["buyer_pct"]==100
    assert all(c[k] is None for k in ("second_payment","exit_paid_kzt","buyer_ubo","halyk_funding"))
    assert len(r.links)==13 and len(r.sources)==17
    assert not any(f["source"] in r.sources for f in L("financing_claims"))

def test_step67_nominee_and_pharma_document_inventory():
    import archive_round67 as r
    o=L("almex_origin_map"); x=o["early_capital"]["dostar"]; b=x["bank"]["register_trace"]; p=x["pharma"]
    assert b["halyk_shares"]==754000 and b["halyk_pct"]==11.91
    assert round(100*b["halyk_shares"]/(b["issued_common_2002"]+b["issued_preferred_2002"]),2)==b["halyk_pct"]
    assert b["issued_common_2002"]-b["issued_common_2001"]==b["new_shares"]==1569000
    assert b["issue_nominal_kzt"]+b["issue_premium_kzt"]==b["issue_realization_kzt"]==682461000
    assert b["trade_volume_shares"]-b["halyk_shares"]==637 and not b["halyk_listed_ge5_oct"]
    assert b["halyk_bonds_nominal_kzt"]==288440000 and b["syndicate_usd"]==13000000
    assert all(b[k] is None for k in ("halyk_beneficial","halyk_acquisition_date","halyk_purchase_price","trade_is_halyk_sale","trade_counterparties","issue_subscriber_payments","halyk_oct_pct","halyk_bonds_price","syndicate_participant_amounts","auction_funding"))
    assert p["bin"]=="000940002952" and p["rnn"]=="600300113214" and p["license_date"]=="2001-10-17"
    assert p["trust_date"]=="2007-09-17" and len(p["participants_2008"])==4 and len(p["participants_2011"])==6
    assert all(p[k] is None for k in ("trust_object","trust_terms","shvalov_identity","participant_pct","founding_capital","price","halyk_funding"))
    assert not p["audit_obtained"] and not p["original_charter_obtained"]
    assert "H-HALYK-CASPIAN-REGISTER" in {h["id"] for h in o["hypotheses"]}
    assert all(s in SRC for s in r.sources) and len(r.links)==20
    assert not any(f["source"] in r.sources for f in L("financing_claims"))

def test_step68_agromash_rehab_and_kuat_credit():
    import archive_round68 as r
    o=L("almex_origin_map"); x=o["early_capital"]["dostar"]; a=x["agromash"]; k=x["kuat"]
    assert a["planned_transmission_kzt"]+a["planned_engine_kzt"]==a["planned_rehab_kzt"]==37432000
    assert a["auction_date"]=="2003-03-19" and len(a["auction_lots"])==2
    assert a["dbk_application_usd"]==27000000 and a["dbk_facility_usd"]==20200000
    assert a["dbk_draw_start"]=="2004-05" and a["dbk_tenor_years"]==15 and a["dbk_stage2_planned_usd"]==10400000
    assert a["russian_supplier_units"]==28 and a["russian_supplier_contract_kzt"]==200324675
    assert all(a[i] is None for i in ("rehab_disbursed","auction_price","auction_funder","canonical_share","investment_source","dbk_disbursed","dbk_stage2_disbursed","exit_price","exit_paid","local_subsidiary_transfer","russian_supplier_paid","dostar_receipts","halyk_funding"))
    assert k["credit_balance_kzt"]==12349864000 and k["project_announced_usd"]==185000000 and k["reported_dostar_revenue_floor_usd"]==1000000000
    assert all(k[i] is None for i in ("revenue_period","revenue_perimeter","revenue_audited","yuri_share_pct","credit_balance_2003","share_purchase_funding","dostar_receipts","halyk_funding"))
    assert {"H-AGROMASH-ASSET-REHAB","H-KUAT-CREDIT"} <= {h["id"] for h in o["hypotheses"]}
    assert len(r.links)==14 and sum(t[-1] for t in r.links)==4
    assert not any(f["source"] in r.sources for f in L("financing_claims"))

def test_step69_temir_nominee():
    import archive_round69 as r
    o=L("almex_origin_map"); x=o["early_capital"]["dostar"]; t=x["temir_register"]; b=x["bank"]["register_trace"]
    assert t["dostar_shares"]*t["nominal_per_share_kzt"]==t["dostar_nominal_kzt"]==200000000
    assert not t["dostar_listed_gt5_2001"] and not t["dostar_listed_gt5_2002"]
    assert t["turnover_1998_2001_shares"]==31146 < t["dostar_shares"]
    assert t["jan_nominee_shares"]==t["march_nominee_shares"]==200000
    assert round(100*t["jan_nominee_shares"]/t["jan_announced_shares"],2)==t["jan_nominee_pct"]==5.41
    assert round(100*t["march_nominee_shares"]*1000/t["march_paid_kzt"],2)==t["march_nominee_pct"]==7.41
    assert sum(t["jan_listed_shares"])==2244379 and sum(t["jan_listed_shares"])*1000>t["jan_audit_paid_kzt"]>t["jan_printed_paid_kzt"]
    assert t["jan_audit_paid_kzt"]+t["issue_2003_shares"]*t["issue_2003_price_kzt"]==t["end_2003_paid_kzt"]
    assert all(t[k] is None for k in ("dostar_legal_identity","dostar_tsai_affiliation","disposal_price","disposal_counterparty","dostar_to_halyk_nominee","jan_nominee_beneficiary","march_nominee_beneficiary","halyk_auction_funding"))
    assert b["march_halyk_shares"]==b["halyk_shares"]==754000 and b["march_halyk_role"]=="номинальный держатель" and b["march_halyk_beneficial"] is None
    assert b["holder_role"]=="акционер или номинальный держатель"
    assert "H-TEMIR-DOSTAR-NOMINEE" in {h["id"] for h in o["hypotheses"]}
    assert len(r.sources)==8 and len(r.links)==7
    assert not any(f["source"] in r.sources for f in L("financing_claims"))
def test_step70_revision_matrix_queue_and_leads():
    import research_state as RSN
    reg=L("hypothesis_register"); M=L("hypothesis_revision_matrix"); models=L("accumulation_hypotheses")["hypotheses"]
    # каждая гипотеза реестра и каждая модель — ровно одна карточка ревизии
    assert [x["id"] for x in M]==[h["id"] for h in reg]+[h["id"] for h in models] and len({x["id"] for x in M})==len(M)>=86
    for x in M:
        assert x["confirm_if"] and x["refute_if"] and x["alternatives"] and x["decisive_documents"] and x["recommended_status"].startswith(("оставить","изменить")), x["id"]
        assert x["premature_closure"].startswith(("нет","да")), x["id"]
    st={h["id"]:h["status"] for h in reg}
    # отсутствие документов не закрывает гипотезу; заглушек статуса не осталось
    assert st["H-1990"].startswith("открыта") and not any(s=="см. купонный слой" or "не проверяема" in s for s in st.values())
    new={x["id"] for x in M if x["new_in_run"]}; assert {"H-ISSUE5-BLOCK-2002","H-NPF-2009-PREEMPT","H-TEMIR-ASTANA-BLOCK","H-ALTYN-ALMA-SURVIVAL"}<=new<=set(st)
    for x in M:
        if x["new_in_run"]:
            e=x["extended"]; assert all(e.get(k) for k in ("observation","period","actors","confirm","refute","limits")) and 1<=e["priority"]<=5, x["id"]
    # указатели не попадают в реестр утверждений и не подменяют источники
    U=L("unverified_leads"); S={s["id"] for s in L("source_dependency")["sources"]}
    assert U and all(u["limits"] and u["source"]["url"].startswith("http") for u in U)
    SD={s["id"]:s for s in L("source_dependency")["sources"]}
    # ключ указателя либо новый, либо тот же уже учтённый документ (тот же адрес); прочитанным оригиналом указатель не становится
    for u in U:
        k=u["source"]["key"]
        if u["verification"]=="оригинал не прочитан" and k in SD: assert SD[k]["url"]==u["source"]["url"], u["id"]
    Q=L("research_queue"); assert any(t["status"]=="открыта" for t in Q) and len({t["id"] for t in Q})==len(Q)
    P=L("research_progress"); assert P["passes"][0]["pass"]==1 and {s["state"] for s in P["failed_searches"]}<={"url_unavailable","no_result","document_absent","access_blocked"}
    for t in L("source_use_tables"): assert all(r["edge_status"] in RSN.EDGE_STATUS for r in t["rows"])
def test_step71_verified_originals():
    import archive_round71 as r
    a=r.applied; S={s["id"]:s for s in L("source_dependency")["sources"]}
    assert len(a["sources"])>=150 and a["claims"]>=250
    # в реестр шага 71 попали только прочитанные документы, не поисковые выдержки
    assert all(S[k]["read_as"] in (ORIG,EXTR) for k in a["sources"])
    st={h["id"]:h["status"] for h in L("hypothesis_register")}
    assert "снят" in st["H-AI"] and st["H-DOSTAR-PONDS"].startswith("не подтверждена") and "не подтверждается" in st["H-MMG-CASH"]
    assert "Казкоммерцбанка" in st["H-NELSON-HSBK"] and st["H-GSEC-TAX"].startswith("индивидуальной налоговой льготы нет")
    assert {"H-ALMEX-KKB-35","H-ATF-NOMINEE","H-2009-PLACEMENT-PRICE","H-AI-HOLDER","H-SUGAR-DILUTION"}<=set(st)
    # способность платить не равна платежу; номинальное держание не равно собственности
    o={h["id"]:h for h in L("almex_origin_map")["hypotheses"]}
    assert "конечный плательщик не установлен" in o["H-MMG-CASH"]["status"]
    # строгий минимум не заменён сценарием
    assert L("almex_origin_map")["target"]["unexplained_min_kzt_thousand"]==2597098
    blob=json.dumps(L("historical_claims"),ensure_ascii=False)
    for bad in ("Alshinba","Алшинбаев","Гутова"): assert bad not in blob, bad
    U=L("unverified_leads"); assert sum(u["verification"]!="оригинал не прочитан" for u in U)>=40
    P=L("research_progress"); assert [p["pass"] for p in P["passes"]][:2]==[1,2] and len(P["rounds"])>=2
    X=[x for x in L("source_conflicts") if "цена продажи госпакета 20.11.2001" in x["field"]]; assert X and "6,09" in " ".join(X[0]["values"])


def test_step72_third_pass():
    import archive_round72 as r
    a=r.applied; S={s["id"]:s for s in L("source_dependency")["sources"]}
    assert len(a["sources"])>=50 and a["claims"]>=75
    assert all(S[k]["read_as"] in (ORIG,EXTR) for k in a["sources"])
    # один документ — один ключ: адрес API и адрес страницы KASE не порождают дубликат источника
    ids=[re.search(r"kase\.kz/(?:api/news|ru/information/news/show)/(\d+)",s["url"]) for s in S.values()]
    ids=[m.group(1) for m in ids if m]; new=[re.search(r"news/(\d+)",S[k]["url"]) for k in a["sources"]]
    for m in new:
        if m: assert ids.count(m.group(1))==1, m.group(1)
    st={h["id"]:h["status"] for h in L("hypothesis_register")}
    # исправления аудита шага 71: совпадение чисел и самоописание не выдаются за установленный факт
    assert "расчёт по совпадению" in st["H-NPF-2009-JUMP"] and "самоописание" in st["H-KUAT-CREDIT"]
    assert "не документирована" in st["H-PONDS-LATE-ENTRY"] and "исключён" not in st["H-ISSUE5-BLOCK-2002"]
    # номинальное держание не равно собственности; сценарий помечен как сценарий
    assert "номинальное держание" in st["H-HALYK-CASPIAN-REGISTER"] and "не установлен" in st["H-HALYK-CASPIAN-REGISTER"]
    assert "противоречие" in st["H-ATF-NOMINEE"] and "не опровергнута" in st["H-TARA-ALMEX-2001"] and "не подтверждается" in st["H-CONSORTIUM-NET"]
    # аудит шага 72: совпадение чисел — не тождество пакетов; слух не переносится даже в слой указателей
    assert "не прослежено" in st["H-HALYK-CASPIAN-REGISTER"] and "независимой рыночной цены нет" in st["H-ISSUE5-STATE-WAIVER"]
    assert "rumored" not in json.dumps(L("unverified_leads"),ensure_ascii=False) and "H-TEMIR-ASTANA-SHELL" not in st
    assert "сценарий" in st["H-2009-RESALE"]
    h={x["id"]:x for x in L("hypothesis_register")}
    assert "не утверждение о нарушении" in json.dumps(h["H-2009-RESALE"],ensure_ascii=False)
    assert "H-ATF-ISSUE7-697" not in st and {"H-AKB-1999","H-RP-LATE-2001","H-ANSDELL-30","H-KZIS-NPF-TRANSFER"}<=set(st)
    C=json.dumps(L("historical_claims"),ensure_ascii=False)
    assert "на 26.06.02 согласно имеющимся на KASE документам" in C and "20.10.2009 размещено 65 259 845" in C
    assert L("almex_origin_map")["target"]["unexplained_min_kzt_thousand"]==2597098
    P=L("research_progress"); assert [p["pass"] for p in P["passes"]][:3]==[1,2,3] and len(P["rounds"])>=3


def test_step73_merges_keep_history():
    reg={h["id"]:h for h in L("hypothesis_register")}; M={x["id"]:x for x in L("hypothesis_revision_matrix")}
    mg={i:h["merged_into"] for i,h in reg.items() if h.get("merged_into")}
    # подпункт остаётся в реестре со своим статусом и ссылается на самостоятельную гипотезу, без цепочек
    assert len(mg)>=22 and all(v in reg and v not in mg and reg[i]["status"] for i,v in mg.items())
    assert all(M[i]["merged_into"]==v and M[i]["merge_reason"] for i,v in mg.items())
    Q=L("research_queue"); assert all(t.get("result") for t in Q if t["status"]!="открыта")


def test_step73_fourth_pass():
    import archive_round73 as r
    a=r.applied; S={s["id"]:s for s in L("source_dependency")["sources"]}
    assert len(a["sources"])>=100 and a["claims"]>=160 and all(S[k]["read_as"] in (ORIG,EXTR) for k in a["sources"])
    st={h["id"]:h["status"] for h in L("hypothesis_register")}; C=json.dumps(L("historical_claims"),ensure_ascii=False)
    # клиент номинала АТФБанка не назван: ни одна из двух расшифровок блока не выдаётся за установленную
    assert "32,93%" in st["H-ATF-NOMINEE"] and "клиент не назван" in st["H-ATF-NOMINEE"] and "не разрешено" in st["H-ATF-NOMINEE"]
    stale=[w for w in ("Следовательно, весь перепроданный госпакет","после выпуска ≈239 530") if w in C]; assert stale==[]  # не сравниваем мегабайтную строку в самом assert: pytest зависает на diff
    assert 18075334-220431==17854903
    # дата списка не датирует контроль над «Кипросом»: он не установлен и не опровергнут
    assert "не установлен и не опровергнут" in st["H-KIPROS-2001"]
    # пенсионный фонд в 2001 году не был дочерним
    h={x["id"]:x for x in L("hypothesis_register")}
    assert "дочернего пенсионного фонда" not in json.dumps(h["H-NPF-BIRLIK"],ensure_ascii=False)
    # нефтяные каналы: спред — расчёт, сверхдоход не объявляется
    assert "сверхдоход не подтверждён и не исключён" in st["H-OIL-PROJECT"] and "не подтверждена" in st["H-ANSDELL-30"]
    # сравнение 120 ₸ с балансом не выдаётся за доказательство занижения; мотив 7-й эмиссии не доказан
    assert "не доказан" in st["H-ISSUE5-STATE-WAIVER"] and st["H-CAPITAL-GAP-2002"].startswith("ослаблена")
    bad=[c["id"] for c in L("historical_claims") if "Нехватка капитала — установленный мотив" in (c.get("note") or "")]; assert bad==[]
    assert [p["pass"] for p in L("research_progress")["passes"]][:4]==[1,2,3,4]
    # аудит шага 73: у каждого обновления статуса есть источник; лимит кредита не выдаётся за выдачу
    R=json.load(open(pathlib.Path(r.__file__).parent/"state"/"round73.json",encoding="utf-8"))
    assert all(u["sources"] for u in R["hyp_updates"])
    mt=next(t for t in L("source_use_tables") if "МунайТасу" in t["title"]); assert "лимит" in mt["rows"][0]["amount"] and "не раскрыта" in mt["rows"][2]["amount"]
    # вторая граница — условная: все акции не ниже номинала; первая не меняется
    T=L("almex_origin_map")["target"]; assert T["unexplained_if_all_at_par_kzt_thousand"]==7196878-(5901842-3087774)==4382810 and "не подтверждена" in T["note"]
    x=next(c for c in L("source_conflicts") if c["field"]=="цена госпакета 2001 года"); assert x["status"]=="разрешено расчётом" and len(x["values"])==2


def test_step74_fifth_pass():
    import archive_round74 as r
    a=r.applied; S={s["id"]:s for s in L("source_dependency")["sources"]}
    assert len(a["sources"])>=130 and a["claims"]>=175 and all(S[k]["read_as"] in (ORIG,EXTR) for k in a["sources"])
    # документы с сайтов, ответивших отказом, в шаг не входят
    assert [k for k in a["sources"] if any(h in S[k]["url"] for h in ("imf.org","sec.gov","jamestown.org","web.archive.org"))]==[]
    C=L("historical_claims"); st={h["id"]:h["status"] for h in L("hypothesis_register")}
    # тендер 16,7% — 10.12.1999; 01.12.1999 остаётся датой завершения 4-й эмиссии
    assert [c["id"] for c in C if c["source"] in ("KASE991222T","KASE121263R") and c["event_date"]=="1999-12-01"]==[]
    assert any(c["source"]=="KASE991222E" and c["event_date"]=="1999-12-01" for c in C)
    # баланс счетов — расчёт, продавец не назван; снятие залога — слова руководителя, а не документ
    assert "не названы" in st["H-ALMEX-2001-NOMINEE-SOURCE"] and "по словам" in st["H-ISSUE5-BLOCK-2002"]
    assert 5312000<=round(0.24*54226000)-7671832<=5400000
    # контроль над CAP по отчётности 2006–2007 годов не переносится на 2001 год; связанность 2007 года не объяснена
    assert "не переносится" in st["H-CAP-CONTROL"] and "основание связанности не названо" in st["H-KSS-HALYK"]
    # нормативы выполнялись до эмиссий 2002 года
    assert "уже на 01.03.2002" in st["H-CAPITAL-GAP-2002"]
    R=json.load(open(pathlib.Path(r.__file__).parent/"state"/"round74.json",encoding="utf-8"))
    assert all(u["sources"] for u in R["hyp_updates"])
    # на шаге 75 письмо 1999 года получено прямым запросом и сверено; прежняя пометка об отказе снята только поэтому
    loi=[c for c in C if c["source"] in ("IMFLOI99","IMFLOI99R")]; assert sum("прямым запросом" in c["note"] for c in loi)==2 and all("отклонил прямой запрос" not in c["note"] for c in loi)
    assert [p["pass"] for p in L("research_progress")["passes"]][:5]==[1,2,3,4,5]

def test_step74_audit():
    """Поправки независимого аудита шага 74: все 180 утверждений сверены с документами."""
    import re
    C=L("historical_claims"); st={h["id"]:h["status"] for h in L("hypothesis_register")}; N=lambda k:" ".join(c["note"] for c in C if c["source"]==k)
    # однофамилец с 7,21% не смешивается с В. К. Кимом
    assert "однофамильцем В. К. Кима" in " ".join(c["note"] or "" for c in C)
    # CITIC купила компанию-владельца, а не долю в Каражанбасмунае
    assert "все акции Nations Energy" in N("CITICRES07")
    # число и дата размещения — из формы 88(2); 400 × 6 875 = 2 750 000
    assert 400*6875==2750000 and "400 акций" in N("CHKSS_88_2") and "не заполнены" in N("CHKSS_88_3")
    # время переговоров о слиянии неясно; дата публикации не выдаётся за дату события
    assert all(not c["event_date"] for c in C if c["source"]=="WB21607" and "continuing talks" in (c["note"] or ""))
    # статья OGJ не считается двумя подтверждениями
    assert len([c for c in C if c["source"]=="OGJ970721"])==1
    # ослабленные формулировки статусов
    assert "не согласуется с актом 1990 года" in st["H-TSKHAI-CASPIAN"] and "опровергнута" not in st["H-TSKHAI-CASPIAN"]
    assert "не доказано" in st["H-CASPIAN-FLOODGATE"] and "ровно на норме" in st["H-CAPITAL-GAP-2002"]
    # почтовые адреса компаний и номера кредитных договоров в реестр не попадают
    T=json.dumps(C,ensure_ascii=False)+json.dumps(L("source_conflicts"),ensure_ascii=False)
    assert not re.search(r"Orlyplein|Grote Markt|KS 01-06-20|№ 646",T)


def test_step75_sixth_pass():
    import archive_round75 as r
    a=r.applied; S={s["id"]:s for s in L("source_dependency")["sources"]}; C=L("historical_claims"); st={h["id"]:h["status"] for h in L("hypothesis_register")}
    assert len(a["sources"])>=140 and a["claims"]>=195 and all(S[k]["read_as"] in (ORIG,EXTR) for k in a["sources"])
    R=json.load(open(pathlib.Path(r.__file__).parent/"state"/"round75.json",encoding="utf-8")); assert all(u["sources"] for u in R["hyp_updates"])
    # документы SEC прочитаны через WebFetch: это выписка с пометкой способа, а не оригинал
    sec=[k for k in a["sources"] if "sec.gov" in S[k]["url"]]; assert len(sec)>=25
    assert all(S[k]["read_as"]==EXTR and "WebFetch" in R["sources"][k][6] for k in sec)
    # материалы, полученные с чужим User-Agent, и веб-архивы не вошли
    assert not [k for k in a["sources"] if any(h in S[k]["url"] for h in ("adilet.zan.kz","web.archive.org"))]
    # общий совладелец документирован раскрытием; доля — расчёт, нарушение не утверждается
    k=st["H-KSS-HALYK"]; assert k.startswith("подтверждена только в части") and "расчёт" in k and "нарушение не установлены" in k and "льготность" in k
    assert abs(46120/50400/2-0.4575)<5e-4
    # цена госпакета больше прироста поступлений IV квартала, но неуплаты это не доказывает
    assert 82-78<6.09 and "неуплаты не доказывает" in st["H-MMG-CASH"] and "конечный плательщик не установлен" in st["H-MMG-CASH"]
    # новая гипотеза слабая, с альтернативой про цинковый завод; деньги «Алмэкса» ею не объясняются
    h=next(x for x in R["new_hyps"] if x["id"]=="H-HALYK-FUTURECAPITAL-KZMS"); assert "слабая" in h["status"] and any("цинковый завод" in x for x in h["evidence_against"]) and "не показана" in h["status"]
    # Крамдс закрыт, а не возвращён государству
    assert all(c["mechanism"]!="вернулось государству" for c in C if c["asset"]=="kramds")
    assert [p["pass"] for p in L("research_progress")["passes"]][:6]==[1,2,3,4,5,6]
    assert not __import__("re").search(r"Scharlooweg|Azerbaev Street|Zenkova Street",json.dumps(C,ensure_ascii=False))


def test_step75_audit_part1():
    R=json.load(open(pathlib.Path(__file__).resolve().parents[1]/"state"/"round75.json",encoding="utf-8")); st={h["id"]:h["status"] for h in L("hypothesis_register")}
    by=lambda k,d: next(c[4] for c in R["claims"] if c[3]==k and c[0]==d)
    # погашение кредита Казкоммерцбанка: источник денег назван самим отчётом
    assert "BNP Paribas / KBC" in by("CHAP10K05","2005-07-01") and "BNP Paribas" in st["H-NELSON-HSBK"]
    # срок платежа за госпакет не сужается квартальными итогами
    assert "ноября 2001 — января 2002" not in st["H-MMG-CASH"] and "срок не установлен" in st["H-MMG-CASH"]
    # собственная отчётность компании второго владельца не называет
    assert "его владельцем не называет" in st["H-KSS-HALYK"]
    assert "маловероятно" in st["H-AI"] and "Almaty Merchant Bank" in st["H-CONSORTIUM-NET"]
    assert not __import__("re").search("3086/10|линии № 250",json.dumps(R,ensure_ascii=False))
    assert not [c for c in R["claims"] if "$450 млн" in c[4] and "рогноз" not in c[4]]


def test_step75_audit_part2():
    R=json.load(open(pathlib.Path(__file__).resolve().parents[1]/"state"/"round75.json",encoding="utf-8")); C=R["claims"]
    # покупатели пакетов Samsung названы отчётами продавца; владельцы покупателей — нет
    a=next(c for c in C if c[2]=="Cuprum Holding B.V." and c[0]=="2001-10-22"); b=next(c for c in C if c[2]=="Perry Partners" and c[0]=="2004-08-16")
    assert "94,734" in a[4] and "не раскрыты" in a[4] and "на 2001 год не переносить" in a[4] and "не раскрыты" in b[4]
    assert abs(37.493+62.507-100)<1e-9 and abs(94734000/736730-128.6)<0.05
    # чистый прирост портфеля — не предел выдачи; утверждение займа — не выдача
    assert "Одними балансовыми кредитами" not in json.dumps(C,ensure_ascii=False)
    rows=[r for t in R["tables"] for r in t["rows"]]
    assert not [r for r in rows if str(r["amount"]).startswith("не более 757")]
    assert all("не показана" in r["operation"] for r in rows if "Фьючер" in r["recipient"] and "KASE109874" in r["source"])
    assert not [r for r in rows if r["edge_status"]=="установлено" and "план" in r["date"]]
    # у каждого значения противоречия — свой источник, если документов несколько
    k=next(x for x in R["conflicts"] if x["field"].startswith("показатели Комирбанка")); assert len(set(k["sources"]))==2


def test_step76_seventh_pass():
    import archive_round76 as r
    a=r.applied; S={s["id"]:s for s in L("source_dependency")["sources"]}; st={h["id"]:h["status"] for h in L("hypothesis_register")}
    R=json.load(open(pathlib.Path(r.__file__).parent/"state"/"round76.json",encoding="utf-8"))
    assert len(a["sources"])>=100 and a["claims"]>=160 and all(u["sources"] for u in R["hyp_updates"])
    assert not [k for k in a["sources"] if "web.archive.org" in S[k]["url"]]
    # сверка капитала по МСФО: год к году, тыс. ₸
    k={1998:4297204,1999:5260338,2000:6889122,2001:6903023,2002:14187119,2003:21238258}
    assert k[1998]+472823+850466-396854+36699==k[1999] and k[1999]-223471+2169039-571-316213==k[2000]
    assert k[2000]+1415+31062-18576==k[2001]
    assert k[2001]+2000000+3391614-16364+1042-394459+431100+1871163==k[2002]
    assert abs(k[2002]+319322-1696-354936-371012-817+7460278-k[2003])<=1
    # расчёт без 7-й эмиссии не доказывает её необходимости
    g=st["H-CAPITAL-GAP-2002"]; assert g.startswith("ослаблена") and "0,0565" in g and "решением самого банка" in g
    # негосударственные акционеры 1994–1995 годов документированы, имена и доли — нет
    h=st["H-HALYK-1994-NONSTATE"]; assert "не установлены" in h and "не показана" in h
    # поступление в бюджет — не дата платежа; довод против сохранён
    m=st["H-MMG-CASH"]; assert "не выделен" in m and "досрочно перечислена" in m and "срок не установлен" in m
    # заём «Фьючер Кэпитал»: вывод, а не факт
    f=st["H-HALYK-FUTURECAPITAL-KZMS"]; assert "вывод; договора нет" in f and "не показана" in f and "не исключён" in f
    # владельцы 2005 года не переносятся на даты сделок
    assert "на даты сделок не раскрыты" in st["C6"]
    for x in R["conflicts"]: assert len(x["values"])==len(x["sources"])>=2


def test_step76_audit():
    R=json.load(open(pathlib.Path(__file__).resolve().parents[1]/"state"/"round76.json",encoding="utf-8")); C=R["claims"]; T=R["tables"]
    st={h["id"]:h["status"] for h in L("hypothesis_register")}; text=json.dumps(R,ensure_ascii=False)
    assert "дата по агенту" not in text and "Поле даты события" not in text and "HAL04EHIST" not in text
    # реестр «Казахмыса» датирован биржей 01.01.2004; доли сходятся с числом акций после погашения
    r=next(c for c in C if c[3]=="KASE156272"); assert r[0]=="2004-01-01"
    assert round(5437773/21119461*100,2)==25.75 and round(1072461/21119461*100,2)==5.08
    # поправка о лимитах вступила в силу за несколько дней до размещения, а не за месяц
    n=next(c for c in C if c[3]=="NKCB11" and "№ 320" in c[4]); assert "27.09.2002" in n[4] and "за месяц" not in n[4]
    # фонд — первичный покупатель по отчёту банка, но прохождение всего пакета через биржу не доказано
    s=st["H-NPF-SELF-HOLD"]; assert "прямо называет фонд" in s and "не доказано" in s
    # программа 1995 года считает выкуп целесообразным, а не требует его
    assert "целесообразн" in st["H-HALYK-1994-NONSTATE"] and "требует выкупить" not in st["H-HALYK-1994-NONSTATE"]
    # широкая строка бюджета — не довод против: приватизация и иные доходы посчитаны раздельно
    assert "не противоречит" in st["H-MMG-CASH"]
    # номинал списанных акций — не уплаченная цена; источник денег брокера не подтверждён
    row=next(x for x in T[0]["rows"] if x["amount"].startswith("884 076 000")); assert "цена выкупа неизвестна" in row["amount"] and row["source_of_funds"]=="неизвестно"
    assert "не подтверждены" in T[0]["rows"][0]["source_of_funds"] and all(x["operation"] for x in T[3]["rows"])


def test_step77_owner_documents():
    import archive_round77 as r
    S={s["id"]:s for s in L("source_dependency")["sources"]}; st={h["id"]:h["status"] for h in L("hypothesis_register")}
    R=json.load(open(pathlib.Path(r.__file__).parent/"state"/"round77.json",encoding="utf-8")); C=R["claims"]
    # прежние поисковые выдержки заменены прочитанными текстами; происхождение файла указано
    for k in ("KAK23","SAI23","IMF96","IMF97","KZT01AUC","EUR03RU"): assert S[k]["read_as"]=="текст оригинала",k
    # 49% у «других банков» — слова одного свидетеля; имён и цены нет
    h=st["H-HALYK-1994-NONSTATE"]; assert "одного свидетеля" in h and "документом доля не подтверждена" in h and "не показана" in h
    m=st["H-HALYK-KKB-MERGER-TRACK"]; assert m.startswith("открыта") and "не доказано" in m
    # слова о полученной сумме не превращены в доказательство платежа
    c=next(x for x in C if "Мы получили ту сумму" in x[4]); assert "платёж ими не подтверждается" in c[4]
    # предположение автора статьи о связях победителя не выдано за факт
    e=next(x for x in C if x[3]=="EUR03RU"); assert "фактом здесь не считается" in e[4] and e[5]=="PRESSR"
    # день торгов: вторник, а не суббота
    import datetime as d
    assert d.date(2001,11,20).weekday()==1 and d.date(2001,11,17).weekday()==5
    assert round(8/172*100,1)==4.7
    # таблица 19 МВФ: впервые предложены 1 268 из 1 781, а 756 — впервые предложенные и проданные; описка текста не повторена
    k=next(x for x in C if "1 268" in x[4]); assert 1268+389+124==1781 and 756+312==1068 and "расходится" in k[4]
    # раскрытие собственников по воспоминаниям — указатель для поиска, а не доказательство
    assert any("а не доказательство" in x[4] and x[3]=="SAI23" for x in C)


def test_step78_related_borrowers():
    R=json.load(open(pathlib.Path(__file__).resolve().parents[1]/"state"/"round78.json",encoding="utf-8")); st={h["id"]:h["status"] for h in L("hypothesis_register")}
    # риск = доля капитала × капитал, млн ₸
    assert round(0.153*10702.516)==1637 and round(0.093*21121.620)==1964
    # отсутствие раскрытия не доказывает отсутствия кредита
    assert "отсутствие раскрытия кредита не исключает" in st["H-ALMEX-2002-TARA-ROLLUP"]
    # заёмщик не назван: обе версии остаются открытыми
    for k in ("H-K3-RELATED-SUBSIDIARY","H-K3-RELATED-COMMONDIR"): assert st[k].startswith("открыта") and "не назван" in st[k]
    # проверка сумм скорее против версии о дочерних компаниях: половина разницы портфелей уже больше 15,3% капитала
    assert 84454522-80965522==3489000 and round(3489000/2/10702516*100,1)==16.3 and "скорее против" in st["H-K3-RELATED-SUBSIDIARY"]
    # займы «сторонам с общими директорами» почти равны займам КазМунайГазу
    assert 4622491-1841014==2781477 and any("2 781 477" in c[4] for c in R["claims"])
    # риск на одного заёмщика не может превышать совокупный: противоречие сохранено
    assert any("25,37%" in v for x in R["conflicts"] for v in x["values"])
    assert [r for t in R["tables"] for r in t["rows"] if r["operation"]=="кредит на покупку акций" and r["edge_status"]=="неизвестно"]


def test_step79_pledged_shares():
    R=json.load(open(pathlib.Path(__file__).resolve().parents[1]/"state"/"round79.json",encoding="utf-8")); st={h["id"]:h["status"] for h in L("hypothesis_register")}
    # пять заёмщиков и пять компаний за депозитарием — совпадение числа, а не тождество: 5 × 5% < 28%
    assert 5*5<28 and any("не тождество" in c[4] for c in R["claims"])
    h=st["H-ISSUE5-BLOCK-2002"]; assert h.startswith("ослаблена") and "имена не названы" in h
    # оплата эмиссии этими кредитами документом не показана
    r=next(x for x in R["tables"][0]["rows"] if "оплата акций" in x["operation"]); assert r["edge_status"]=="неизвестно"
    assert "(вывод; в статье 2001 года переговоры не упомянуты)" in st["H-HALYK-KKB-MERGER-TRACK"] and round(212/2120*100,6)==10 and any('212 млн' in v for x in R['conflicts'] for v in x['values'])
    # взнос опирается на объявление продавца, а не на ноябрьское сообщение Reuters
    assert 'KASE95380' in R['conflicts'][1]['sources'] and not any('KASE98711' in c[4] for c in R['claims'])


def test_step80_june_tender():
    R=json.load(open(pathlib.Path(__file__).resolve().parents[1]/"state"/"round80.json",encoding="utf-8")); st={h["id"]:h["status"] for h in L("hypothesis_register")}
    # $17 млн отвечает 138 ₸ за акцию, а не 120 ₸
    assert round(18075334*138/146.45/1e6,1)==17.0 and round(18075334*120/146.45/1e6,1)==14.8
    # слух об инициаторе назван неподтверждённым, статус гипотезы из-за него не меняется
    assert any("Не доказательство" in c[4] and "неподтвержденным" in c[4] for c in R["claims"]) and not next(u for u in R["hyp_updates"] if u["id"]=="H-TEMIR-ASTANA-BLOCK").get("status")
    assert st["H-ALMATYKUS-GROUP"].startswith("открыта") and "не показано" in st["H-CONSORTIUM-NET"]
    assert all(r["edge_status"]=="неизвестно" for r in R["tables"][0]["rows"] if "взноса" in r["operation"])
    # главный довод против: состав «Казахстанского инвестора» сократился к ноябрю
    assert "состав менялся" in R["new_hyps"][0]["evidence_against"][0] and {"Казкоммерцбанк"}<={r["holder"] for r in R["tables"][0]["rows"]}


def test_step81_origin_of_almex_money():
    R=json.load(open(pathlib.Path(__file__).resolve().parents[1]/"state"/"round81.json",encoding="utf-8")); st={h["id"]:h["status"] for h in L("hypothesis_register")}
    # доля в банке учтена по чистым активам: 41,60% от 14 187 119
    assert abs(5901842-0.416*14187119)<1
    # чем дороже вторичные акции, тем меньше бумажный прирост; 17 857 117 акций вне эмиссии
    for price,paper in((0,4600),(100,2814),(340,-1472)): assert round(5901.842-1302.062-17.857117*price)==paper
    # прирост исчезает примерно при 258 ₸; при всех обязательствах группы остаток при 100 ₸ исчезает
    assert round((5901.842-1302.062)/17.857117)==258 and 1302.062+1785.712-263.697-3464.426<0
    assert 275867-(286580-150000)-round(0.4362*319322)==-1
    assert "верно" not in st["H-TSKHAI-FUNDED-ALMEX"] and "это одна небольшая фирма" in st["H-TSKHAI-FUNDED-ALMEX"]
    # версия о группе Цхая не подтверждена и не объявлена опровергнутой
    assert st["H-TSKHAI-FUNDED-ALMEX"].startswith("не подтверждена, не опровергнута")
    assert all("слабая" in st[i] for i in("H-KUAT-JUNE2001-TSKHAI","H-DOSTAR-GOSSNAB"))
    # цены покупок не раскрыты: строки остаются сценарием
    rows=[r for t in R["tables"] for r in t["rows"] if "12 457 117" in str(r["operation"])]; assert rows and all(r["edge_status"]=="сценарий" for r in rows)


def test_step82_first_capital_open():
    st={h["id"]:h["status"] for h in L("hypothesis_register")}
    R=json.load(open(pathlib.Path(__file__).resolve().parents[1]/"state"/"round82.json",encoding="utf-8"))
    # первые деньги не документированы: ни одна строка до 1997 года не названа установленной
    early=[r for r in R["tables"][0]["rows"] if str(r["date"])<"1997"]; assert [r["edge_status"] for r in early]==["сценарий","неизвестно","неизвестно","неизвестно"] and "предположение" in early[0]["operation"]
    assert "слабая" in st["H-LATE-GROWTH"] and "H-FAMILY-OFFICE-CAPITAL" not in st
    # швейцарское дело прекращено: оговорка стоит в каждой записи по этому решению
    sw=[c[4] for c in R["claims"] if c[3]=="BSTG11132"]; assert len(sw)==4 and all("Дело прекращено" in n and "вывода суда о нарушении нет" in n for n in sw)
    # уставный капитал КаР-Тела ничтожен: обмен «доля за доступ» не доказан
    assert "решение не говорит" in st["H-ACCESS-FOR-EQUITY"] and 0.4*750000==300000
    # позиция истцов не выдана за вывод трибунала
    assert [c[5] for c in R["claims"] if "founded by President" in c[4]]==["PARTY"]


def test_step83_networks_and_baylanys():
    st={h["id"]:h["status"] for h in L("hypothesis_register")}
    R=json.load(open(pathlib.Path(__file__).resolve().parents[1]/"state"/"round83.json",encoding="utf-8"))
    # обмен 5 к 1: пакет государства в «Байланысе» даёт те же 3,5%, что и постановление № 591
    gov=993615-779057-177848; assert gov%5==0 and round(gov/5/208352*100,1)==3.5
    assert (994623+1012)%5==0 and (994623+1012)+gov==1032345
    # покупатели пакета КМГ и цена
    assert 1450*714936//1000==1036657 and round(1725453/(714936+2*237516),2)==1.45
    assert "подтверждено примечанием" in st["H-KTC-SPLIT"] and "только Родник" not in st["H-KTC-SPLIT"]
    # приобретение «Байланыса» и владение «Родником» не выданы за установленные
    rows=[r for t in R["tables"] for r in t["rows"] if "≈96" in r["operation"]]; assert rows and all(r["edge_status"]=="неизвестно" for r in rows)
    assert "не показано" in st["H-RODNIK-ALMEX-CIRCLE"] and "неизвестны" in st["H-BAYLANYS-PRIVATE-PRE2001"]
    # рост закупок у ASTEL не приписан М. Абдрахманову; владение ASTEL не перенесено раньше 31.12.2006
    assert "ослаблена" in st["H-ASTEL-KTC-TURNOVER"]
    own=[c for c in R["claims"] if "47,5% ASTEL" in c[4]]; assert len(own)==1 and own[0][0]=="2006-12-31" and "назад не переносить" in own[0][4]
    # медсанчасть «Байланыс» не смешана с павлодарским ОАО
    assert all("медсанчасть" in c[4] for c in R["claims"] if "МСЧ" in c[4])


def test_step84_overview():
    st={h["id"]:h["status"] for h in L("hypothesis_register")}; o=L("hypothesis_overview")
    it={x["id"]:x for t in o["themes"] for x in t["items"]}
    assert set(it)==set(st) and sum(o["counts"].values())==len(st)
    # ни одна гипотеза не осталась «в очереди» с момента регистрации
    assert not [i for i,s in st.items() if "проверка в очереди" in s]
    # вердикт не сильнее статуса: опровергнутые и слабые не показаны установленными
    for i,x in it.items():
        if "опровергнута" in st[i][:20]: assert x["verdict"]=="Н",i
        if "ослаблена" in st[i][:12]: assert x["verdict"] in "СН",i
        if st[i].startswith("открыта"): assert x["verdict"]!="У",i
    # записи денежной цепочки существуют; ни в одной строке источник денег не выдан за установленный
    C={c["id"]:c for c in L("historical_claims")}
    assert all(k in C for r in o["chain"] for k in r["claims"]) and len(o["chain"])==14
    assert round(4077431+7202837)==11280268 and 11280268-11280255==13 and 70533075-13100611-57432451==13
    assert "29.10.1999" in C["H1417"]["note"] and "начинается 29.01.2002" not in C["H1417"]["note"]


def test_step85_deals_2004():
    C=L("historical_claims"); st={h["id"]:h["status"] for h in L("hypothesis_register")}; tx=" ".join(c["note"] or "" for c in C)
    # собственники пакета и цена серии 21.09.2004
    assert 6780000+4500255==11280255 and round((6780000*790.64+4500255*760.92)/11280255,2)==778.78
    assert 68860770+43941780==10*11280255
    assert "Fleming" in tx and "NEOWICE" in tx
    # июньский блок = госпакет 2001 года + акции АТФБанка 7-й эмиссии; «семь пакетов на семь сделок» аудит не подтвердил
    assert 18075334+6979380==25054714
    r=json.loads((pathlib.Path(__file__).parents[1]/"state/round85.json").read_text(encoding="utf-8"))
    assert "не подтверждено" in {u["id"]:u for u in r["hyp_updates"]}["H-ALMEX-2004-JUNE-BLOCK"]["basis_add"]
    assert "ровно семь слагаемых, как и сделок" not in tx and "предположительно Fleming" in json.dumps(L("source_use_tables"),ensure_ascii=False)
    # довод о числах не выдан за имена; закон ограничивал размер покупки, а не заёмные деньги
    assert "не запрещала платить заёмными" in tx
    # расчёт не выдан за документ: стороны и оплата остаются открытыми
    assert st["H-ALMEX-2004-RESALE-FUNDING"].startswith("открыта") and "не доказана" in st["H-ALMEX-2004-RESALE-FUNDING"]
    assert st["H-ALMEX-2004-BUYERS-FLEMING-NEOWICE"].startswith("открыта") and st["H-HALYK-2004-BLOCK-RETURN"].startswith("открыта")
    assert "ИСПРАВЛЕНО" in {c["id"]:c for c in C}["H472"]["note"]


def test_step86_wikileaks():
    w=L("wikileaks_evidence"); C={c["id"]:c for c in L("historical_claims")}; st={h["id"]:h["status"] for h in L("hypothesis_register")}
    docs={d["key"]:d for d in w["documents"]}; S={s["id"]:s for s in L("source_dependency")["sources"]}
    # депеша — свидетельство, а не первичный документ и не раскрытие владения
    for c in C.values():
        if c["source"].startswith(("WL","GIF")) and c["source"] in docs:
            assert S[c["source"]]["doc_class"]=="свидетельство участника" and c["evidence"] in "CD" and c["stake_pct"] is None and c["claim_type"]!="факт",c["id"]
    for e in w["evidence"]: assert e["claim"] in C and (e["quote"] or S[e["source"]]["read_as"]!="текст оригинала" or e["source"]=="WL09AS147"),e["claim"]
    # архив не назвал плательщика ни по одной из девяти покупок
    assert len(w["nine_deals"])==9 and all(x["says"].startswith("Ничего") for x in w["nine_deals"])
    # обвинение стоит рядом с ответами: отказ финполиции и слова стороны А. Тику
    src={c["source"] for c in C.values()}
    assert {"GIF5529087","PRAVO100319","PE_TIKU_REPLY","VITOLPE18"}<=src
    assert all("обвинение" in (c["note"] or "").lower() or "противник" in (c["note"] or "").lower() for c in C.values() if c["source"]=="GIF5529087")
    # заём 2007 года моложе пакета у MERIX (01.01.2007) и не выдан за оплату
    assert "ослаблена датой" in st["H-MERIX-HANDOXX-LOAN"] and C["H2405"]["event_date"]=="2007-01-01"
    assert 1.59<110e6/68860770<1.61
    # собеседник, которого депеша просит не раскрывать, не назван
    tx=json.dumps(w,ensure_ascii=False)+" ".join(c["note"] or "" for c in C.values())
    assert "Jonagan" not in tx and "Джонаган" not in tx


def test_step87_aliyev_kulibayev_components():
    d=L("alliance_components"); C={c["id"]:c for c in L("historical_claims")}; st={h["id"]:h["status"] for h in L("hypothesis_register")}; K={c["id"]:c for c in d["components"]}
    # пять частей отдельно; документа об общем владении или финансировании нет — подтверждать их нельзя
    assert list(K)==["K1","K2","K3","K4","K5"] and K["K3"]["earliest"]==K["K4"]["earliest"]=="не установлено"
    assert not any(c["verdict"].startswith(("подтвержд","установ")) for c in d["components"])
    assert st[d["hypothesis"]].startswith("открыта") and "K3 и K4 — документов нет" in st[d["hypothesis"]]
    # дата события и дата документа различаются, конфликт не позднее 1998/1999 года
    assert min(x["date"] for x in d["conflict"])=="1998-07" and all(x["doc"]>=x["date"][:4] for x in d["conflict"])
    for e in d["evidence"]: assert e["claim"] in C and e["limits"],e["claim"]
    # заём Казкоммерцбанка 1999 года — утверждение книги, а не факт; альтернатива с займами 2000 года названа
    k=[c for c in C.values() if c["source"]=="KLEPTO01" and c["event_date"]=="1999-12-10"]
    assert len(k)==1 and k[0]["claim_type"]!="факт" and "H2212" in k[0]["note"] and k[0]["stake_pct"] is None and k[0]["evidence"]=="C"
    assert not st["H-AI-KKB-CREDIT-1999"].startswith(("подтвержд","установ")) and "без договора" in st["H-AI-KKB-CREDIT-1999"]
    rows=[r for t in L("source_use_tables") for r in t["rows"] if "KLEPTO01" in r["source"]]
    assert rows and all(r["edge_status"] in ("сценарий","неизвестно") for r in rows)
    assert abs(1387283180/11695659000-0.12)<0.005
    # номера банковского счёта и паспорта из газеты в открытые данные не попадают
    tx=json.dumps([C,d],ensure_ascii=False); assert "35877" not in tx and "0000001" not in tx


def test_step88_lender_check():
    C=L("historical_claims"); st={h["id"]:h["status"] for h in L("hypothesis_register")}
    num=lambda s:int(s.replace(" ",""))
    t=[x for x in L("source_use_tables") if x["title"].startswith("Ссуды Казкоммерцбанка")][0]; v=[num(r["amount"]) for r in t["rows"]]
    # спад в квартале тендера 1999 года, рост в квартале признанных банком кредитов
    assert v[1]-v[0]==-6280331000 and v[3]-v[2]==16772522000
    assert abs(1387283180/13374826000-0.104)<0.0005 and 1387283180>0.1*13374826000
    # после аудита: данные банка заём не подтверждают и не опровергают; крупнейший заёмщик и молчание пересказов доводами не служат
    k=st["H-AI-KKB-CREDIT-1999"]; assert k.startswith("слабая") and "не подтверждают и не опровергают" in k and "крупнейш" not in k
    assert st["H-MMG-1999-HALYK-CREDIT"].startswith("ослаблена") and "не исключ" in st["H-MMG-1999-HALYK-CREDIT"]
    assert not any(c["claim_type"]=="факт по документу" and "оплачен" in (c["note"] or "") and "Казкоммерцбанк" in (c["note"] or "") and c["source"]=="KLEPTO01" for c in C)


def test_step89_oil_traders():
    import datetime as dt
    C=[c for c in L("historical_claims") if "H-OIL-TRADERS-2001" in (c["note"] or "")]; h={x["id"]:x for x in L("hypothesis_register")}["H-OIL-TRADERS-2001"]
    acra=[c for c in C if c["source"]=="ACRA200000885K"]; assert len(acra)==1 and acra[0]["event_date"]=="2000-02-02"
    # фирма учреждена позже тендера 1999 года, поэтому плательщиком в день сделки быть не могла
    assert (dt.date(2000,2,2)-dt.date(1999,12,10)).days==54 and round(3280000/63)==52063
    # существование фирмы не выдаётся за платёж: ни одно утверждение о покупке акций не записано фактом
    assert h["status"].startswith("слабая") and "ни одного платежа" in h["status"] and "«Алтын-Алмы»" in h["text"]
    # полная тёзка на Багамах: отождествление офшорной фирмы не выдаётся за доказанное
    assert any(c["source"]=="ICIJEAOBAH" for c in C)
    assert all(c["claim_type"]!="факт по документу" for c in C if c["source"] in ("ISAEV010413","LENTAPED"))
    # номера банковских счетов из статьи в реестр не попадают: ни упоминания, ни длинных цифровых строк
    import re
    assert not [c["id"] for c in C if re.search(r"номер\w* сч[её]т|\d{8,}",re.sub(r"узел ICIJ \d+","",c["note"] or ""))]


def test_step90_payment_traces():
    C=L("historical_claims"); st={x["id"]:x["status"] for x in L("hypothesis_register")}
    nb=[c for c in C if c["source"]=="NBKAR01" and "37,0" in (c["note"] or "")]; assert len(nb)==1 and "Плательщик" in nb[0]["note"]
    # цена минус гарантийный взнос в тенге даёт почти ту же сумму в долларах; это расчёт, а не доказательство
    assert round((6090.55-518)/150.60,1)==37.0 and round((6090.55-518)/148.55,1)==37.5 and "расчёт" in nb[0]["note"]
    # поступление денег не выдаётся за установленного плательщика
    m=st["H-MMG-CASH"]; assert m.startswith("открыта") and "$37,0 млн" in m and "конечный плательщик не установлен" in m
    # заём «Химфарма» — след, а не вывод: цель не названа, связь с акциями не показана
    h=[c for c in C if c["source"]=="KASE161485"]; assert len(h)==1 and "Цель займа не названа" in h[0]["note"] and "до объявления аукциона" in h[0]["note"]
    # продажи активов «КазМунайГаза», найденные этим проходом, прошли позже обеих покупок 2004 года
    k=[c for c in C if c["source"]=="KASE165025"]; assert k and all(c["event_date"]>"2004-09-27" for c in k)
    # четвёртая эмиссия: одни права государства (1 к 5) — 4,82 млн; прежняя разбивка «4,7 млн чужих прав» была невозможна
    assert 24107000//5==4821400 and 5311324-602400<4821400 and "целиком чужие" in next(c["note"] for c in C if c["source"]=="KN86021" and "4,82" in (c["note"] or ""))


def test_step91_panorama():
    C=L("historical_claims"); st={x["id"]:x["status"] for x in L("hypothesis_register")}
    G=lambda k: [c for c in C if c["source"]==k]
    # совпадение имени не выдаётся за доказанное тождество, руководитель — за собственника
    d=[c for c in G("PANOR97_22") if "Джоламан" in (c["note"] or "")]; assert len(d)==1 and "не доказано" in d[0]["note"] and "Должность — не доля" in d[0]["note"]
    assert st["H-DELTA"].startswith("открыта") and "тождество не доказано" in st["H-DELTA"] and "не названы" in st["H-DELTA"]
    # доверительное управление не записано покупкой
    a=[c for c in G("PANOR99_25") if "52,9%" in (c["note"] or "")]; assert a and any("Управление — не собственность" in c["note"] for c in a)
    # скидка на нефть — расчёт, без получателя разницы
    assert round((112-59)/112*100)==47 and round((176-134)/176*100)==24 and any("Покупатели не названы" in c["note"] for c in G("PANOR00_08"))
    # единичное имя покупателя 1998 года оставлено противоречием
    assert any("Новая инвестиционная компания" in str(x.get("values")) or "Новая инвестиционная компания" in str(x) for x in L("source_conflicts"))
    # М. Абуов в дни тендера 1998 года возглавлял «Алмэкс», а не работал в банке; без этого вывод о «Дельте» искажён
    assert "возглавлял «Алмэкс»" in st["H-DELTA"] and "H2433" in d[0]["note"]
    # самая большая скидка в ноябре 1999 года была не у «Мангистаумунайгаза»
    assert round((176-120)/176*100)==32 and any("Сазанкулак" in c["note"] and "больше, чем у ММГ" in c["note"] for c in G("PANOR00_08"))


def test_step92_guarantees_and_reviews():
    C=L("historical_claims"); st={x["id"]:x["status"] for x in L("hypothesis_register")}
    G=lambda k: " ".join(c["note"] or "" for c in C if c["source"]==k)
    # отменённая гарантия не записана полученными деньгами, поручение — оплатой
    assert "не полученные деньги" in G("R940186") and "платёжек нет" in G("P940855")
    assert "ослаблена" in st["H-GUARANTEED-CREDIT-1990S"] and st["H-GUARANTEED-CREDIT-1990S"].startswith("открыта")
    # верна сумма акта, а не сообщения агентства; обе сохранены
    x=[x for x in L("source_conflicts") if "FBIS_940826" in str(x)]; assert x and "489,3" in str(x) and "498,3" in str(x)
    # поздняя доля в отеле не переносится на 1990-е, слух остаётся слухом
    assert "на 1993–2004 годы её переносить нельзя" in G("FORB19RAH") and any("слух" in (c["note"] or "").lower() and "Дельта" in c["note"] for c in C if c["source"]=="NOMADKR02")
    # обвинение без решения суда не выдано за установленное
    assert "отрицал" in G("FBIS_940913") and -(-41_000_000//800_000)==52
    # вывод ограничен известными покупателями: банки 1994 года (H2150) не названы
    h=st["H-GUARANTEED-CREDIT-1990S"]; assert "известных покупателей" in h and "списки неполные" in h and "H2150" in G("R940186")
    # торговый долг «Казконтракта» не стоит в таблице кредитов под гарантии; медь задержали, а не вывезли
    assert all(x.get("source")!="U984184" for t in json.loads((R/"code/history/state/round92.json").read_text(encoding="utf-8"))["tables"] for x in t["rows"])
    assert "пытались вывезти" in G("FBIS_941122")


def test_step93_strategic_target():
    import json, pathlib, hashlib
    d=L("strategic_target"); st={x["id"]:x["status"] for x in L("hypothesis_register")}; C={c["id"]:c for c in L("historical_claims")}
    # условия опровержения записаны до поиска и с тех пор не менялись
    p=pathlib.Path(__file__).parents[1]/"state"/"strategic_prereg.json"
    assert hashlib.sha256(p.read_bytes()).hexdigest()==PREREG93
    # гипотеза не выдана за факт, возможность не выдана за намерение
    assert "не подтверждена" in st["H-HALYK-STRATEGIC-TARGET"] and st["H-HALYK-STRATEGIC-PRIORITY"].startswith("слабая")
    assert {m["id"] for m in d["models"]}=={"M0","M1","M2","M3","M4","M5","M6"} and "не результат" in next(m for m in d["models"] if m["id"]=="M4")["verdict"]
    # ранние покупатели не приписаны Т. Кулибаеву
    assert all(x["kulibayev_link"]=="не показана" for x in d["deals"] if x["date"]<"2001-12")
    # правки аудита: снятые доводы не вернулись, должность не выдана за владение, вывод не сильнее данных
    assert "не подтверждена и не опровергнута" in next(m for m in d["models"] if m["id"]=="M2")["verdict"] and "H541" not in {x["ref"] for x in d["matrix"]}
    assert "ни одна не называет обе должности сразу" in d["findings"][1] and "110 ₸" in d["findings"][5] and "≈53%" in d["findings"][2]
    assert {n["id"] for n in d["nodes"] if n["critical"]=="необходимо"}=={"DILUTE","NBK337"}
    # расчёты: цена к балансу и упущенная доля
    pb={(x["date"],x["buyer"]):x["pb_nsbu"] for x in d["deals"]}
    assert pb[("2002-12-11","«Алмэкс»")]==0.61 and pb[("2001-11-20","консорциум Мангистаумунайгаза")]==2.25 and pb[("2001-12","«Алмэкс»")] is None
    assert (d["dilution"][0]["before_pct"],d["dilution"][0]["after_pct"])==(41.68,29.23)
    # граф без циклов и без висячих узлов
    N={n["id"] for n in d["nodes"]}; E=[(e["from"],e["to"]) for e in d["edges"]]; assert all(a in N and b in N for a,b in E) and N=={x for e in E for x in e}
    left=set(N); 
    while left:
        free={n for n in left if not any(b==n and a in left for a,b in E)}; assert free, "цикл"; left-=free
    # исправленный капитал АТФБанка
    assert "≈1,92 млрд ₸" in C["H527"]["note"] and "≈1,92 млрд ₸" in C["H523"]["note"] and round(303.98/0.158/1000,2)==1.92


PREREG93="aee5f39d9612aadff0ddffb9b6df23311111234e73b6ecb884c95782a7e721f4"


def test_step94_joint_share():
    d=L("joint_share"); r={x["date"]:x for x in d["register"]}; st={x["id"]:x["status"] for x in L("hypothesis_register")}
    # доли пересчитываются из числа акций
    assert (r["2000-01-25"]["all"],r["2000-12-31"]["all"],r["2002-01-01"]["all"],r["2002-06-26"]["all"])==(41.68,28.8,39.18,62.18)
    # до седьмой эмиссии большинство дают только все три фирмы, после — «Алмэкс» с любой из двух
    assert r["2002-06-26"]["majority"]==["delta+asia+almex"] and set(r["2003-01-01"]["majority"])=={"delta+almex","asia+almex","delta+asia+almex"}
    # сложение долей не выдано за доказанный общий контроль
    assert st["H-GROUP-MAJORITY-2002"].startswith("открыта") and "документом не показан" in st["H-GROUP-MAJORITY-2002"]
    assert not any(x["firm"]=="asia" and x["strength"].startswith("документ") for x in d["links"])


def test_step95_network():
    import hashlib, network as NW
    d=L("network"); E={e["id"]:e for e in d["edges"]}; N={n["id"]:n["name"] for n in d["nodes"]}; st={x["id"]:x["status"] for x in L("hypothesis_register")}
    # условия опровержения записаны до поиска и не менялись
    assert hashlib.sha256((R/"code/history/state/network_prereg.json").read_bytes()).hexdigest()=="5003bb39221a3c385936947744fbd7270cbeaaff41a18b472d0cc2f573d3fa02"
    # адрес, работа и предположение не выданы за владение, управление или документ
    assert all(e["strength"]=="косвенное" for e in E.values() if e["type"]=="общий адрес")
    assert all(e["strength"]=="предположение" for e in E.values() if e["type"]=="предполагаемая координация")
    # связь, раскрытая в 2004 году, не перенесена назад
    at=lambda t: {(N[E[x["id"]]["from"]],N[E[x["id"]]["to"]],E[x["id"]]["type"]) for x in d["snapshots"][t]}
    assert ("«Алмэкс»","«Дельта»","официальная аффилированность") in at("2004-09-27") and not any(k[2]=="официальная аффилированность" for t in d["dates"] if t<"2004-09" for k in at(t))
    assert ("«Алмэкс»","«Дельта»","общий адрес") in at("2003-04-01") and ("«Алмэкс»","«Дельта»","общий адрес") not in at("2002-01-01")
    # граф восстанавливается на любую дату, и позднее раскрытие видно
    assert NW.state_at(d,"1999-12-31") and not any(e["to"]=="halyk" and e["from"]=="almex" and e["type"]=="владение" for e in NW.state_at(d,"2001-06-30"))
    assert not next(x for x in d["snapshots"]["2002-01-01"] if E[x["id"]]["type"]=="владение" and E[x["id"]]["from"]=="almex")["known"]
    # владельца «Азия-Инвест» и имён пяти компаний нет: предположения не попали в доказанные связи
    assert not any(e["to"]=="asia" and e["type"] in ("владение","конечное владение") for e in E.values())
    assert all(st[h].startswith("открыта") for h in ("H-ASIA-INVEST-UBO","H-MANAGERIAL-NETWORK","H-UNKNOWN-FIVE-2000","H-ALMEX-ROLLUP-2002","H-EARLY-NETWORK"))
    # арифметика
    assert 12_453_646+155_579-11_680-140_428==12_457_117==17_857_117-5_400_000 and 5_205_696+5_700_774+1_547_176==12_453_646
    assert 36_150_666-18_075_334==18_075_334-2 and 9_037_661+6>0.25*36_150_666>9_037_661+5
    assert next(m for m in d["moves"] if m["date"]=="2000-01-25" and m["holder"]=="«Дельта»")["pct"]==24.99
    # замечания аудита: известен только год раскрытия — раньше конца года связь не считается раскрытой
    assert not next(x for x in d["snapshots"]["2002-01-01"] if E[x["id"]]["type"]=="общий адрес")["known"]
    # возможный переход акций не нарисован как координация; соперничающая версия и слабость ранней связи видны
    assert not any(e["from"]=="five" and e["to"]=="almex" for e in E.values()) and "для Казкоммерцбанка" in d["answer"] and "30% «Алмэкса»" in d["answer"]
    assert "лучше других" not in next(m for m in d["models"] if m["model"]=="M4")["verdict"]
    # «Агыс», «Карат 24», Dakot и АТФБанк — внутри бывшего госпакета; без них строки на 01.01.2002 дают весь выпуск
    inner=("«Агыс»","«Карат 24»","Dakot","АТФБанк")
    assert sum(m["shares"] for m in d["moves"] if m["date"]=="2002-01-01" and m["holder"] not in inner)==54_225_999
    C={c["id"]:c for c in L("historical_claims")}
    assert "один адрес с банком (" not in C["H1153"]["note"].split("Исправлено")[0] and "участника консорциума 1999 года" in C["H3032"]["note"]
    assert "КомирБанк" in C["H3005"]["note"]
    # выбор модели не сделан
    assert {m["model"] for m in d["models"]}=={"M1","M2","M3","M4","M5"} and "не доказан и не опровергнут" in d["answer"].lower()


def test_step96_asia_invest_owner():
    C=[c for c in L("historical_claims") if c["source"] in json.loads((R/"code/history/state/round96.json").read_text(encoding="utf-8"))["sources"]]
    st={x["id"]:x["status"] for x in L("hypothesis_register")}
    # поздний владелец не перенесён назад: на 1999–2004 годы владельца нет, вопрос открыт
    assert st["H-ASIA-INVEST-UBO"].startswith("открыта: владелец на 12.1999–09.2004 не назван") and st["H-AI-ABUOV-1999"].startswith("открыта")
    own=[c for c in C if "50%" in (c["seller"] or "") or "100%" in (c["seller"] or "")]
    assert own and all(c["event_date"]>="2007" for c in own)
    # обе компании-участницы созданы после продажи акций банка
    assert any("08.04.2005" in c["note"] and "30.01.2007" in c["note"] for c in C)
    # тождество двух фирм не выдано за доказанное; соперничающая версия сохранена
    assert "не доказана" in st["H-AI-IDENTITY"] and st["H-AI-ACCESS-1999"].startswith("открыта")
    # руководитель 1999 года не назван владельцем
    s=next(c for c in C if "Семенова" in c["note"]); assert "Руководитель — не владелец" in s["note"]
    # арифметика: капитал и цена пакета
    assert 725*1000==725_000 and round(1_387_283_180/725_000)==1913
    # налоговые и банковские номера не попали в реестр
    text=json.dumps(C,ensure_ascii=False); assert "6009001" not in text and "0230-" not in text and "82585" not in text


def test_step97_kramds():
    import hashlib, kramds as K
    d=K.data(L("historical_claims"),L("hypothesis_register")); st=d["statuses"]
    # условия опровержения записаны до результатов и не менялись
    assert hashlib.sha256((R/"code/history/state/kramds_prereg.json").read_bytes()).hexdigest()=="aecec14659841aca7f50abcd1d3063940f903e6cd1b2dd42a451fe7407a7d711"
    # обвинения не выданы за установленные факты
    assert st["H-KRAMDS-PREFERENTIAL-LENDING"].startswith("не доказана") and st["H-KRAMDS-CAPITAL-REDISTRIBUTION"].startswith("не доказана")
    assert st["H-KRAMDS-PRIVATIZATION-FINANCING"].startswith("не подтверждена") and "необъективность не доказана" in st["H-REGULATORY-ASYMMETRY"]
    # ни один заёмщик банка не назван: появление имени потребует пересмотра ответа
    own=[x for x in d["registers"]["loans"] if x["group"]=="кредит КРАМДС-банка"]; assert own and all("не назван" in x["borrower"] or x["borrower"] in ("работники банка","все оставшиеся должники") for x in own)
    # чужие кредиты и гарантии отделены от кредитов банка
    assert all(x["group"]!="кредит КРАМДС-банка" for x in d["registers"]["loans"] if "Туранбанк" in x["lender"] or "«Триал»" in x["borrower"])
    # потеря банка, выгода заёмщика и стоимость актива — разные строки
    kinds={x["what"]:x["kind"] for x in d["money"]}; assert kinds["Убыточные кредиты, 10.1996"]=="потеря" and kinds["Кредиты работникам под акции банка"]=="выгода" and kinds["Здания, построенные банком"]=="стоимость актива" and "нельзя" in kinds["Часть кредита «Актурбо», взятая на бюджет"]
    # правки аудита: счёт заводов, взыскание, очередь выплат, доли плохих кредитов
    from collections import Counter
    pl=Counter(x["mark"] for x in d["registers"]["plants"]); assert sum(pl.values())==37 and pl["документа нет"]==24 and pl["долги остались на старом обществе"]==1 and pl["взял госбанк"]==2
    assert round(3627.2-51.4-2049.2,1)==1526.6 and "1,4%" not in K.infographic(d) and any(x["document"].startswith("Инструкция Нацбанка № 122") for x in d["registers"]["norms"])
    assert not any(x["enterprise"]=="Кустанайхимволокно" and "выделен по" in x["holding"] for x in d["registers"]["assets"])
    assert "Деньги корпорации" in [v["title"] for v in d["graph"]["views"]] and not any("jc" in (e["from"],e["to"]) for e in d["graph"]["views"][0]["edges"])
    # расчёты
    assert round(6332.5*.676)==4281 and round(1600/.6)==2667 and round(1696.6/1810.9*100,1)==93.7 and round(1760/136.04)==13 and round(1760/70.12)==25
    assert [round(100*(1-K.real_burden(x))) for x in (1160.3,60.4,28.6)]==[8,62,78] and round(K.saved_interest(76,93,0,1))==71 and round(K.saved_interest(76,45,0,1))==34
    # звено без документа не заполнено догадкой
    assert all(l["source_key"] is None or l["source_key"] in d["sources"] for ch in d["chains"] for l in ch["links"]) and any(l["mark"]=="не показано" for ch in d["chains"] for l in ch["links"])
    # «Кустанайасбест»: Реабилитационный банк — с 14.02.1996, а не с мая 1995 года
    V={v["title"]:v for v in d["graph"]["views"]}; e=[x for x in V["Заводы"]["edges"] if x["from"]=="rb" and x["to"]=="kua"]; assert e[0]["from_date"]=="1996-02-14" and not K.visible(e[0],1995)
    # срок известен с одного края — связь видна только в этот год
    assert K.visible(dict(from_date="1996",to_date=""),1996) and not K.visible(dict(from_date="1996",to_date=""),1997)
    # Ермаковский завод в КРАМДС не входил
    assert not any(x["from"]=="nak" and x["to"]=="erm" for x in V["Заводы"]["edges"])
    # рядовые работники не названы
    text=json.dumps(d,ensure_ascii=False)+json.dumps([c for c in L("historical_claims") if int(c["id"][1:])>3166],ensure_ascii=False)
    assert not any(n in text for n in ("Бикебаев","Кожанбаев","Карлаш"))


def test_step98_open_tasks():
    d=json.loads((R/"code/history/state/pass28.json").read_text(encoding="utf-8")); H={h["id"]:h for h in L("hypothesis_register")}; C=L("historical_claims"); new=[c for c in C if 3427<int(c["id"][1:])<=3427+108]
    assert len(new)==108
    # баланс 2004 года подписан как условный и сходится
    assert round(4093.4+2550.5+5862.6,1)==12506.5 and round(12506.5-8784.8,1)==3721.7
    assert "не доказано" in next(t for t in d["tables"] if t["title"].startswith("Деньги 2004"))["note"]
    # пакет 2006 года сходится до одной акции, но сделку из этого не выводим
    assert 765884043-187000000+45530771==624414814 and 49257814-(9468878-152844)==39941780 and 43941780-39941780==4000000
    assert H["H-ALMEX-2007-VISOR-REST"]["status"].startswith("открыта, слабая")
    # предел залога собственных акций меньше цены эмиссии
    assert round(54226000*.1*120/1e6)==651 and 651<2169
    # поздняя доля семьи не выдана за владение 1990-х годов
    s=H["H-ALTYN-BUILDING-TBN"]["status"]; assert s.startswith("открыта") and "2023" in s and "середина пуста" in s
    # зять президента без имени никому не приписан
    sal=[c for c in new if "Salamat" in c["note"]]; assert sal and all("Кулибаеву нельзя" in c["note"] or "Кулибаев" not in c["note"] for c in sal)
    # «не исключён» не превращён в «вероятен»; источник июньского платежа не назван
    assert "не найден" in H["H-ALMEX-2004-JUNE-BLOCK"]["status"] and all(len(r)==4 for r in d["tables"][0]["rows"])
    # уточнения дописаны к прежним записям, а не заменили их
    N={c["id"]:c["note"] for c in C}; assert all("Уточнение шага 98" in N[i] for i in ("H2783","H2711","H2716","H2537","H2538")) and "решение о дивидендах не принималось ни разу" in N["H2783"]
    # удалённые файлы, прочитанные по выдержке, так и помечены
    assert all("выдержк" in c["note"] for c in new if c["source"].startswith("N3_KSS"))


def test_step99_open_tasks_second_pass():
    d=json.loads((R/"code/history/state/pass29.json").read_text(encoding="utf-8")); H={h["id"]:h for h in L("hypothesis_register")}; C=L("historical_claims"); new=[c for c in C if 3535<int(c["id"][1:])<=3535+92]
    assert len(new)==92
    # баланс акций сходится до одной штуки
    assert 899016660-736122100-68860770-25762180-1633610==66638000==43941780+22696220
    assert 64651272-24852434==39798838==39941780+9901-152844+1 and 43941780-24852434==19089346 and 19089346-2235037-1==16854308
    # граница условная; половины остатка она не достигает
    s=H["H-ALMEX-2007-VISOR-REST"]["status"]; assert s.startswith("открыта, слабая") and "не доказан" in s and "Если под расписками" in s and 16854308*2<43941780
    assert all("187" in c["note"] for c in new if "16 854 308" in c["note"] and "[D2]" in c["note"])
    # остатки на счетах не выданы ни за оплату, ни за неоплату
    assert "нельзя" in next(t for t in d["tables"] if t["title"].startswith("Средства на счетах"))["note"]
    # возможность дать кредит не выдана за кредит
    assert "прямого следа такого кредита нет" in H["H-ALMEX-2004-JUNE-BLOCK"]["status"] and "а не кредит" in next(t for t in d["tables"] if t["title"].startswith("Предел кредита"))["note"]
    # люди концерна не усиливают гипотезы о деньгах
    assert "без изменений" in H["H-FUND-PEOPLE-CAPITAL"]["status"].split("шаг 99")[1]
    N={c["id"]:c["note"] for c in C}; assert all("точнение шага 99" in N[i] for i in ("H3484","H3485","H3490","H1115","H2694","H2285","H2579","H832","H443"))
    # «Золотое яблоко» не выдано за концерн, рассказы о фонде — за факт
    ga=[c for c in new if c["source"] in ("Q4b_BAPT90","Q4b_BAPT91J")]; assert len(ga)==2 and all("не доказана" in c["note"] for c in ga)
    assert all("[D4]" in c["note"] for c in new if c["source"]=="Q4b_HRON")
    # слова стороны спора и слова самой фирмы помечены
    assert all("ейтрально" not in c["note"] for c in new)
    v=next(c for c in new if c["source"]=="Q3_TUR13D07")["note"]; assert "Собственные слова фирмы" in v and "не переносится" in v


def test_step100_open_tasks_third_pass():
    d=json.loads((R/"code/history/state/pass30.json").read_text(encoding="utf-8")); H={h["id"]:h for h in L("hypothesis_register")}; C=L("historical_claims"); N={c["id"]:c["note"] or "" for c in C}; new=[c for c in C if 3627<int(c["id"][1:])<=3627+71]
    assert len(new)==71
    # предельные цены: пакет помещается в прямые сделки только ниже рынка
    assert round(5047.7e6/39941780)==126 and round(9740.7e6/68860770)==141 and round(10898.5e6/68860770)==158 and round(10898.5e6/43941780)==248 and 248<555
    assert round(39941780*511.92/1e6)==20447 and 11571.9-6940.8>4631 and 9690761-4339523==5351238
    # авансы и прочий долг «Мангистаумунайгаза» даны вместе
    assert 10154329-8904047==1250282 and 42135949+108687-2465==42242171 and "42,2" in H["H-MMG-CASH"]["status"].split("шаг 100")[1]
    # уход доли 37% не отнесён ни к 2001, ни к 2002 году
    s=H["H-CAP-CONTROL"]["status"].split("шаг 100")[1]; assert "неизвестно" in s and "2007 году" in s and "вероятнее" not in s
    assert "неизвестно" in N["H3679"] and "истцов" in N["H3666"]
    # дата собрания исправлена, прежняя сохранена как дата сообщения
    c=next(c for c in C if c["id"]=="H1691"); assert c["event_date"]=="1999-08-29" and "29.09.1999 — день сообщения" in c["note"]
    assert not any("избранном 29.09.1999" in v or "ММГ 29.09.1999" in v for v in N.values())
    # одноимённые «Алтын Алма» не слиты
    assert "не доказана" in next(t for t in d["tables"] if "Алтын Алма" in t["title"])["note"]
    # закрытый сайт не служит источником новых записей
    S=json.loads((R/"code/history/state/round100.json").read_text(encoding="utf-8"))["sources"]; assert not any(x in v[5] for v in S.values() for x in ("petromindo","energyintel","tempo.co","case.law"))
    # «Сеймар» 1994 и 2001 годов не слит в одно лицо, лицензия не выдана за прибыль
    assert "не проверено" in N["H3690"] and "не квота" in N["H3690"] and "85,90%" in N["H2226"] and "Соперник ККБ" not in N["H3058"]
    assert "С. К. Нуркадилов" not in json.dumps(new,ensure_ascii=False) and "1993 года (№ 27)" in N["H3630"]
    # снятый аудитом вывод о 2002 годе не остался в очереди
    q=next(t for t in L("research_queue") if t["id"]=="T248"); assert "январь–ноябрь 2002" not in q["result"] and "неизвестно" in q["result"]


def test_step101_open_tasks_fourth_pass():
    d=json.loads((R/"code/history/state/pass31.json").read_text(encoding="utf-8")); H={h["id"]:h for h in L("hypothesis_register")}; C=L("historical_claims"); N={c["id"]:c["note"] or "" for c in C}
    assert len([c for c in C if 3698<int(c["id"][1:])<=3698+30])==30
    # рост долга отсчитан от низкой точки, похожие подъёмы были раньше
    assert 43344705-24871154==18473551 and 43344705-40863975==2480730 and 37414899+39040198==76455097
    rows=next(t for t in d["tables"] if "по кварталам" in t["title"])["rows"]; f=lambda s: float(s.replace(",","."))
    assert all(abs(f(r[3])-f(r[2])-f(r[4]))<0.11 for r in rows) and all(f(r[2])<f(r[1]) for r in rows)
    s=H["H-MMG-CASH"]["status"].split("шаг 101")[1]; assert "не указывает" in s and "не исключает" in s and "не установлено" in s
    # долг владельцу целиком не помещался в баланс осени 1999 года
    assert 45956257-31417413==14538844<23543081 and 12512876-6017209==6495667 and "+6 496" in N["H1283"]
    assert 53068518+29395496+4623095==87087109 and round(1910383/87087109*100,1)==2.2
    # даты ухода 37%: твёрдая поздняя граница и осторожный вывод
    assert "5 декабря 2003" in N["H3679"] and "вероятнее всего" in N["H3679"] and "неизвестно" in N["H3679"] and "уже рассталась" not in N["H3679"]
    assert "устарела, а" not in N["H3686"] and "не решено" in N["H3686"]
    # о металлах в перечне и о сумме КНБ не сказано больше, чем в источнике
    x=next(v for v in N.values() if "только через открытые товарные биржи" in v); assert "не видно" in x and "неизвестно" in x
    assert "4 197" in N["H3691"] and "неправдоподоб" not in N["H3691"] and "МКАБ" in N["H3694"]


def test_step102_open_tasks_fifth_pass():
    H={h["id"]:h for h in L("hypothesis_register")}; C=L("historical_claims"); N={c["id"]:c["note"] or "" for c in C}
    assert len([c for c in C if 3728<int(c["id"][1:])<=3728+29])==29
    # пресс-релиз 1999 года называет Алматинский коммерческий банк; ошибка H1095 не возвращается
    assert "«Алматинского коммерческого банка»" in N["H1095"] and "ошибочно стоял" in N["H1095"]
    assert "1999 года называет участником «Алматинский торгово-финансовый" not in N["H2746"] and "английский текст сообщения комитета — АТФБанк" not in N["H2971"]
    s=H["H-AKB-1999"]["status"]; assert s.startswith("частично подтверждена") and "независимость не показана" in s and "Против" in s
    for f in ("ownership_snapshots","historical_bank_shareholders","bank_industry_network","source_use_tables"):
        t=(R/f"data/history/{f}.json").read_text(encoding="utf-8"); assert "Asia Invest, Комирбанк" not in t and "партнёры — Комирбанк, АТФ" not in t,f
    # металлы были в биржевом перечне, но начало срока не выдаётся за точное
    assert "№ 304" in N["H3727"] and "прямо не видно, но вероятно" in N["H3727"] and "исключила именно эта поправка" in N["H3718"]
    x=next(v for v in N.values() if "Постановление № 89 от 25 января 1995" in v); assert "скорее всего, добавили 18 марта" in x
    x=next(v for v in N.values() if "велел" in v and "№ 1499" in v and "одного указа" in v); assert "не найдено" in x
    # доли завода: собственность и управление не смешаны, суммы сходятся
    assert round(26.507+18.25,3)==44.757 and round(1.024+29.496+10.799,3)==41.319
    x=next(v for v in N.values() if "1 августа 1998 года акциями Атырауского" in v); assert "а не доля собственности" in x and "101,8" in x
    # должность Т. Кулибаева не превращена в участие
    assert not any("мог иметь отношение" in v for k,v in N.items() if int(k[1:])>3728)


def test_step103_open_tasks_sixth_pass():
    H={h["id"]:h for h in L("hypothesis_register")}; C=L("historical_claims"); N={c["id"]:c["note"] or "" for c in C}
    assert len([c for c in C if 3757<int(c["id"][1:])<=3757+29])==29
    # проценты за год равны 13% от остатка на КОНЕЦ года, поэтому дату долга они не показывают
    assert round(23754272*.13)==3088055 and round(24395496*.13)==3171414 and round(23543081*.13)==3060601
    x=next(v for v in N.values() if "проценты посчитали назад" in v); assert "отсюда не видно" in x and "долг, возникший в декабре, дал бы ту же сумму" in x
    s=H["H-MMG-CASH"]["status"]; assert "не видно: проценты считали с остатка на конец года" in s and "для 2001 года таких данных нет" in s and "Платёж за акции банка не найден" in s
    assert "2002 год маловероятен" in N["H3710"] and "не установлено" in N["H3710"]
    # авансы связаны с кругом владельца только на конец 2003 года
    x=next(v for v in N.values() if "44 941 263" in v and "36 474 264" in v and "8 330 329" in v); assert 36474264+8330329+76629==44881222==44941263-60041 and "на 2001 год переносить нельзя" in x
    # госпакет «Канта»: процент газеты не сходится с её же числами
    assert round(88462/900000*100,2)==9.83 and round((890171-88462)/900000*100,2)==89.08
    assert "сам справочник не прочитан" in N["H2948"] and "решения суда мы не видели" in N["H2589"]
    q={t["id"]:t for t in L("research_queue")} if (R/"data/history/research_queue.json").exists() else None
    assert q is None or q["T085"]["status"]=="выполнена"


def test_step104_open_tasks_seventh_pass():
    H={h["id"]:h for h in L("hypothesis_register")}; C=L("historical_claims"); N={c["id"]:c["note"] or "" for c in C}
    assert len([c for c in C if 3786<int(c["id"][1:])<=3786+18])==18
    # фраза о торговом доме в Германии — утверждение авторов, а не биография
    x=next(v for v in N.values() if "первые уроки бизнеса" in v and "Т. Кулибаев — в Германии" in v); assert x.startswith("[D5]") and "повтор не считается вторым источником" in x and "а не установленная должность" in x
    # рассказ о первом миллионе не превращён в источник капитала банка
    x=next(v for v in N.values() if "первый миллион долларов" in v and "Утемуратов" in v and "цинк" in v); assert "статья не говорит" in x and "путь в капитал банка не показан" in x
    assert "ни один источник не говорит" in H["H-ATF"]["status"] and "не показано" in H["H-MMG-CASH"]["status"]
    # приказ № 48 — выдержка; кандидаты не выданы за созданные компании
    x=next(v for v in N.values() if "№ 48 от 27 сентября 1993" in v); assert x.startswith("[D4]") and "сам приказ не прочитан" in x and "подготовить предложения" in x
    # расчёты владельца с компанией
    assert 40200290+280639481+2826723+719182+22466900==346852576
    assert "ни участия, ни неучастия" in N["H1423"]


def test_step105_open_tasks_eighth_pass():
    H={h["id"]:h for h in L("hypothesis_register")}; C=L("historical_claims"); N={c["id"]:c["note"] or "" for c in C}
    assert len([c for c in C if 3804<int(c["id"][1:])<=3804+21])==21
    # пять выпусков акций АТФБанка сходятся с капиталом, а равенство дивидендам не выдано за оплату
    assert abs(110+165+374+207.35-856.35)<1e-9 and abs(137.5+236.5-374)<1e-9 and abs(275+581.35-856.35)<1e-9
    assert "совпадение сумм этого не доказывает" in N["H2945"] and "вчетверо больше дивидендов за 1997 год. Если" not in N["H2945"]
    # доля неназванных учредителей — условный остаток
    x=next(v for v in N.values() if "Расчёт при двух условиях" in v); assert "а не найденная доля" in x
    # справка Т. Кулибаева не превращена ни в подтверждение, ни в опровержение
    x=next(v for v in N.values() if "О работе в торговом доме в Германии справка не говорит" in v); assert "не подтверждает и не опровергает" in x
    # кадровый переход не выдан за влияние на тендер
    x=next(v for v in N.values() if "рекомендуемый состав комиссии по тендеру на акции третьей эмиссии" in v); assert "а не доказательство влияния на тендер" in x
    assert "895" in N["H2888"] and "складывать их нельзя" in " ".join(N.values())
    assert "не показывают" in H["H-EARLY-NETWORK"]["status"]


def test_step106_open_tasks_ninth_pass():
    H={h["id"]:h for h in L("hypothesis_register")}; C=L("historical_claims"); N={c["id"]:c["note"] or "" for c in C}
    assert len([c for c in C if 3825<int(c["id"][1:])<=3825+14])==14
    # доли: второй пакет 10% рядом с «Дельтой» не помещается
    g=14000010+10107000; assert g+3012000+2999990==30119000 and round(g/30119000*100,2)==80.04
    # сумма за пакет «Дельты» по отчёту о движении денег
    assert round((947966-299999-47970)/3012,1)==199.2
    x=next(v for v in N.values() if "отнёс это к поступлению денег" in v); assert "а не независимое подтверждение" in x and "заёмными" in x
    # майский план 1998 года — план, а не сделка
    assert round(27410000/44410000*100,1)==61.7
    x=next(v for v in N.values() if "продать весь выпуск одним лотом" in v); assert "План, а не сделка" in x and "ускоренная капитализация" in x
    # № 1247 не отменяло тендер, расхождения между № 559 и № 644 нет
    assert "не отменён и остался в тексте" in N["H1091"] and "расхождения между документами нет" in N["H376"]
    x=next(c for c in L("source_conflicts") if c["field"]=="Кто купил 10% Народного банка на тендере 1998 года"); assert x["resolution"].startswith("не разрешено") and "догадка" in x["resolution"]
    assert "неизвестны" in H["H-DELTA"]["status"]


def test_step107_open_tasks_tenth_pass():
    H={h["id"]:h for h in L("hypothesis_register")}; C=L("historical_claims"); N={c["id"]:c["note"] or "" for c in C}
    assert len([c for c in C if 3839<int(c["id"][1:])<=3839+27])==27
    # цена пакета в учёте банка за III квартал 1998 года; запись в капитале — не платёж
    assert round(1311.9-1010.7+298.8,1)==600.0
    x=next(v for v in N.values() if "уже отразил третий выпуск в капитале" in v); assert "не доказывает, что деньги уже пришли" in x
    # пределы ссуды одному заёмщику: возможность, а не ссуда
    assert 0.25*1015.5<600<0.25*3700<0.25*7000 and 0.10*3700<600
    x=next(v for v in N.values() if "укладывалась в предел для Казкоммерцбанка" in v); assert "Возможность дать ссуду — не ссуда" in x
    # «Дельта» на 100 акций больше десяти процентов
    assert 3012000-30119000//10==100
    # проценты и дивиденды сравниваются за одинаковый срок
    assert round(600*0.22/(3012000*18/1e6),1)==2.4
    # связанные стороны в отчёте — вклады государственных организаций
    assert 6105667+16432==6122099 and 5198600+1155721==6354321
    assert "она ничего не говорит" in N["H1112"] and "вероятно, в строку включали только их" in N["H646"]
    # исправленные записи
    assert "23.03.1998 (по поправке № 158" in N["H350"] and "приостановило продажу его акций" in N["H373"]
    assert "приостановили (№ 1588)" in N["H362"] and "опубликована 28.07.1998" in N["H3088"]
    assert sum("приостановили (№ 1588)" in v for v in N.values())==1
    x=next(c for c in L("source_conflicts") if c["field"].startswith("Кому в 1998 году собирались продать")); assert "не разрешено" in x["resolution"] and "один автор" in x["resolution"]
    assert "Плательщик" in H["H-DELTA"]["status"] or "не найдено" in H["H-DELTA"]["status"]


def test_step108_open_tasks_eleventh_pass():
    import build as BL
    H={h["id"]:h for h in L("hypothesis_register")}; C=L("historical_claims"); N={c["id"]:c["note"] or "" for c in C}
    assert len([c for c in C if 3866<int(c["id"][1:])<=3866+22])==22
    # «решение суда» — только у документов о решениях судов
    assert all(c["source"] in BL.COURT_SOURCES for c in C if c["claim_type"]=="решение суда")
    assert next(c for c in C if c["id"]=="H347")["claim_type"]=="факт по документу" and "отдельным условием транша" in N["H347"]
    # пределы на одного заёмщика и цены двух покупок
    delta=5311324*141/1e6; cons=6031666*230/1e6
    assert round(delta,1)==748.9 and round(cons,1)==1387.3
    assert 0.10*4961.6<0.10*5755.8<delta<0.25*4961.6<cons<0.25*10732.6
    assert delta<1279.0<cons<1419.2 and 0.25*(1492.3+691.0)<delta and 0.25*1447.1<delta
    x=next(v for v in N.values() if "не укладывалась в обычный предел самого Народного банка" in v); assert "не доказывает ни ссуды, ни её отсутствия" in x
    # залог собственных акций: не больше 10% после четвёртой эмиссии
    assert (30119000+6031666)//10==3615066<5311324
    # единая цена четвёртой эмиссии
    assert 6031666*141==850464906
    # поправка к закону о банках: опубликована 28 июля, действует с 8 августа
    import datetime as _dt
    assert _dt.date(1998,7,28)+_dt.timedelta(days=11)==_dt.date(1998,8,8)
    assert "28 июля 1998 года" in N["H3854"] and "21 июля" not in N["H3854"] and "21.07.1998" not in N["H3088"]
    # вкладчики владели частью банка до июля 1998 года
    assert round(2999990/17000000*100,1)==17.6
    assert "не найдено" in H["H-DELTA"]["status"] and "не установлено" in H["H-AI"]["status"]


def test_step109_open_tasks_twelfth_pass():
    import datetime as _dt
    H={h["id"]:h for h in L("hypothesis_register")}; C=L("historical_claims"); N={c["id"]:c["note"] or "" for c in C}
    new=[c for c in C if 3888<int(c["id"][1:])<=3888+22]; assert len(new)==22
    # общее правило не выдаётся за именную льготу, причина освобождения не додумана
    x=next(c["note"] for c in new if "№ 914" in c["note"] and "20%" in c["note"]); assert "Причина исключения в тексте не названа" in x
    assert (_dt.date(1994,2,21)-_dt.date(1993,12,13)).days==70 and any("70 дней" in c["note"] for c in new)
    # какой абзац отменил указ № 1792, не установлено
    y=next(c["note"] for c in new if "№ 1792" in c["note"].split("Ограничение")[0]); assert "не установлено" in y
    assert "это и есть запрет льгот" not in N["H3732"] and "Списка компаний в нём нет" in N["H3734"] and "не прочитаны" not in N["H3734"]
    # две разные фразы двух отчётов не смешаны
    a=next(c for c in new if "политическом покровительстве" in c["note"]); b=next(c for c in new if "считали непрозрачной" in c["note"])
    assert a["source"]!=b["source"] and "не к победителю" not in b["note"] and "чужого мнения" in b["note"]
    assert round(5.6+2.6+20.0,1)==28.2 and round(35/280*100,1)==12.5
    # воспоминание 2026 года не внесено
    assert not [c for c in new if "SAWIKIN" in c["source"]]
    assert "не подтверждена" in H["H-HALYK-STRATEGIC-TARGET"]["status"]

def test_step110_overview_from_above():
    st={h["id"]:h["status"] for h in L("hypothesis_register")}; o=L("hypothesis_overview"); C={c["id"]:c for c in L("historical_claims")}; P=o["places"]
    # у каждой гипотезы одно место; части не висят на частях; главных вопросов немного
    assert set(P)==set(st) and o["place_counts"]=={k:sum(p["place"]==k for p in P.values()) for k in ("main","with","closed","side")} and 10<=o["place_counts"]["main"]<=15
    assert all(P[p["under"]]["place"]!="with" for p in P.values() if p["place"]=="with")
    # порядок чтения не сливает гипотезы: в реестре новых слияний нет
    assert "merged_into" not in next(h for h in L("hypothesis_register") if h["id"]=="H-MMG-CASH")
    assert len(o["answers"])==8 and all(x["claims"] and x["refute"] and set(x["claims"])<=set(C) for x in o["answers"]) and "findings" not in o and len(o["archive"])==32
    # первый документ с именем Т. Кулибаева в «Алмэксе» — 26.05.2003; раньше только пресса, сторона спора или документ о фирме
    first=[x for x in o["timeline"] if "первый с именем" in x["level"]]; assert len(first)==1 and first[0]["date"]=="26.05.2003" and C["H400"]["event_date"]=="2003-05-26" and "Кулибаев" in C["H400"]["buyer"]
    # выпуск конца 2000 года в таблице есть, покупатели не выдуманы; число акций 2002 года точное
    y=next(x for x in o["chain"] if x["date"].startswith("11–12.2000")); assert "не названы" in y["buyer"] and 30877737-13020620-5400000==12457117 and "12 457 117" in json.dumps(o["chain"],ensure_ascii=False)
    assert round(15.6+13.2,1)==28.8 and "28,8%" in json.dumps(o["answers"],ensure_ascii=False)
    # расчёты, предположения и слова сторон не помечены как факт по документу
    assert not [i for i,c in C.items() if re.match(r"^(?:\[[^\]]*\]\s*)*(РАСЧЁТ|Расчёт|ГИПОТЕЗ)",c["note"] or "") and c["claim_type"]=="факт по документу"]
    assert C["H2410"]["claim_type"]=="расчёт" and C["H456"]["claim_type"]=="предположение" and C["H2272"]["claim_type"]==C["H2434"]["claim_type"]=="утверждение стороны"
    # залог бумаг США: связь с акциями не выдана за установленную
    assert st["H-HALYK-UST-PLEDGE-2004"].startswith("открыта") and "не показана" in st["H-HALYK-UST-PLEDGE-2004"]


def test_step111_key_records_match_originals():
    C={c["id"]:c for c in L("historical_claims")}; o=L("hypothesis_overview"); S={s["id"]:s for s in L("source_dependency")["sources"]}
    # 93% в сентябре 2004 года получаются только при покупке пакетов «Дельты» и «Азия-Инвест»; прежнее «к „Алмэксу“ не перешли» было ошибкой
    assert round((57432451+4077431+7202837)/(87161072-13100611)*100,1)==92.8 and "не перешли" not in C["H434"]["note"] and "93%" in C["H434"]["note"]
    assert 12453646+155579-140428-11680==25477737-13020620==12457117
    # держатели и покупатель не перевёрнуты
    assert C["H2412"]["seller"] is None and "АЛМЭКС" in C["H2412"]["buyer"] and C["H1232"]["seller"] is None and "Азия Инвест" in C["H1232"]["buyer"]
    # о бюджете — намерение, а не платёж; первый документ банка с именем — на 01.03.2004; недоступный оригинал не выдан за сверенный
    assert "будет направлена" in C["H378"]["note"] and C["H378"]["source"]=="KN86025"
    assert C["H2435"]["event_date"]=="2004-03-01" and "Кулибаев 50%" in C["H2435"]["buyer"] and "H2435" in next(x for x in o["answers"] if x["q"].startswith("Где Т. Кулибаев"))["claims"]
    assert C["H400"]["check"]=="подтверждено другим документом" and "не открывается" in C["H400"]["note"] and "404" in S["KZIS03P"]["locator"]
    # один файл под разными ключами — не независимые свидетельства
    assert not build.independent("HSBK04MD","HAL04M") and not build.independent("HSBK04C","HAL04E") and build.independent("HAL04B","HAL04E")


def test_step112_second_check_of_key_records():
    C={c["id"]:c for c in L("historical_claims")}; o=L("hypothesis_overview")
    # пять счетов биржи — участники обеих серий, а не покупатели пакета
    assert "не более чем двум покупателям" in C["H456"]["note"] and "пяти счетам" not in C["H456"]["note"] and "не больше двух" in next(x for x in o["chain"] if x["date"]=="21.09.2004")["buyer"]
    # фрагменты из поиска не выдаются за сверенный оригинал
    assert all(C[h]["check"]=="не подтверждено при сверке" for h in ("H408","H429","H436","H2258","H477"))
    assert "полный извлечённый текст" not in json.dumps(L("source_dependency"),ensure_ascii=False)
    # доля государства в 1999 году и доля «Алмэкса» в таблице проспекта 2006 года
    assert "около 80%" in C["H533"]["note"] and round(736122100/899016660*100,2)==81.88 and round(13020620/(61453848+13020620)*100,1)==17.5
    assert not build.independent("ICSID08","ICSID08R") and not build.independent("ALMXFS04B","ALMXFS04")
    # выпуск ноября 2000 года не записан как покупка «Алмэкса»
    assert "лмэкс" not in C["H1113"]["buyer"].lower() and C["H456"]["seller"] is None
def test_step114_independent_histories():
    """Истории других групп: правки прежних записей видны, родство и должность не выданы за общий бизнес."""
    C = {c["id"]: c for c in L("historical_claims")}; X = json.loads((R/"code/graph/input/expansion.json").read_text(encoding="utf-8")); F = json.loads((R/"code/history/state/fixes114.json").read_text(encoding="utf-8"))
    for f in F:
        k = C[f["claim_id"]]["corrections"]; assert any(x["why"] == f["why"] for x in k), f["claim_id"]
        later = [x for x in k if x["field"] == "note" and x["old"] and x["why"] != f["why"] and x["old"] in f["new"]]   # фразу уточнила более поздняя записанная правка
        now = f["new"]
        for x in later: now = now.replace(x["old"], x["new"], 1)
        assert f["why"] and (f["field"] != "note" or now in C[f["claim_id"]]["note"]), f["claim_id"]
    assert C["H606"]["event_date"].startswith("2013-02") and C["H205"]["mechanism"] == "покупка доли"
    for x in X["crossings"]: assert x["caution"] and not re.search("родств|должност|знаком", x["kind"]), x["with"]
    assert len(X["timelines"]) >= 25 and all(r["date"] and r["basis"] for t in X["timelines"] for r in t["rows"])
    refs = set(re.findall(r"\bH\d{3,4}\b", json.dumps(X, ensure_ascii=False))); assert refs <= set(C), refs - set(C)
    blob = json.dumps([c for c in C.values() if c["asset"] == "capital"], ensure_ascii=False) + json.dumps(X, ensure_ascii=False)
    import hashlib; held = "12f8373040d492afcca8fdf4e47291dc5296001c731b5984148620a1cce6a292"   # фамилия с неподтверждённым тождеством: сверяем отпечаток, само имя не публикуем
    assert not any(hashlib.sha256(w[:8].encode()).hexdigest() == held for w in set(re.findall(r"[а-яё]{8,}", blob.lower())))
    assert not re.search(r"S114[A-K]_|\bG_[A-K]\b", json.dumps(X, ensure_ascii=False))


def test_step116_second_round():
    """Второй круг: проценты держателей и слова сторон не выданы за контроль, прежние истории не потеряны."""
    C = {c["id"]: c for c in L("historical_claims")}; X = json.loads((R/"code/graph/input/expansion.json").read_text(encoding="utf-8"))
    for f in json.loads((R/"code/history/state/fixes116.json").read_text(encoding="utf-8")): assert any(x["why"] == f["why"] for x in C[f["claim_id"]]["corrections"]), f["claim_id"]
    S = [t["subject"] for t in X["timelines"]]; assert len(S) == len(set(S)) and len(S) >= 34, S
    r = json.loads((R/"code/history/state/round116.json").read_text(encoding="utf-8")); used = {c[3] for c in r["claims"]}
    assert set(r["sources"]) <= used and all("Ограничение:" in c[4] for c in r["claims"])
    assert not re.search(r"S116[A-P]_|\bG_[A-P]\b", json.dumps(X, ensure_ascii=False))


def test_step117_third_round():
    """Третий круг: проценты держателей и слова сторон не выданы за контроль, прежние истории не потеряны."""
    C = {c["id"]: c for c in L("historical_claims")}; X = json.loads((R/"code/graph/input/expansion.json").read_text(encoding="utf-8"))
    for f in json.loads((R/"code/history/state/fixes117.json").read_text(encoding="utf-8")): assert any(x["why"] == f["why"] for x in C[f["claim_id"]]["corrections"]), f["claim_id"]
    S = [t["subject"] for t in X["timelines"]]; assert len(S) == len(set(S)) and len(S) >= 80, S
    r = json.loads((R/"code/history/state/round117.json").read_text(encoding="utf-8")); used = {c[3] for c in r["claims"]}
    assert set(r["sources"]) <= used and all("Ограничение:" in c[4] for c in r["claims"])
    assert not re.search(r"S117[Q-U]_|\bG_[Q-U]\b", json.dumps(X, ensure_ascii=False))


def test_step118_sources_refused_by_mistake():
    """Возврат к источникам: правки прежних источников и противоречий записаны с причиной, статусы без документа не менялись."""
    C = {c["id"]: c for c in L("historical_claims")}; S = {s["id"]: s for s in L("source_dependency")["sources"]}
    r = json.loads((R/"code/history/state/round118.json").read_text(encoding="utf-8")); fx = json.loads((R/"code/history/state/fixes118.json").read_text(encoding="utf-8"))
    for f in fx: assert any(x["why"] == f["why"] for x in C[f["claim_id"]]["corrections"]), f["claim_id"]
    for e in r["source_edits"]:
        assert S[e["id"]][{"publisher": "publisher"}.get(e["field"], e["field"])] in (e["new"], *[y["new"] for y in S[e["id"]]["corrections"] if y["step"] > 118 and y["field"] == e["field"]]) and any(x["old"] == e["old"] and x["why"] for x in S[e["id"]]["corrections"]), e
    assert set(r["sources"]) <= {c[3] for c in r["claims"]} | {f["new"] for f in fx if f["field"] == "source"} and all("Ограничение:" in c[4] for c in r["claims"])
    assert C["H4063"]["source"] == "S117V_OC_MER" and C["H4063"]["published"] == S["S117V_OC_MER"]["published"]
    assert "Прежняя формулировка" in (R/"data/history/almex_origin_map.json").read_text(encoding="utf-8")
    X = json.loads((R/"code/graph/input/expansion.json").read_text(encoding="utf-8")); assert not re.search(r"S11[78][V-Z]_|\bG_[V-Z]\b", json.dumps(X, ensure_ascii=False))
    assert len([t["subject"] for t in X["timelines"]]) == len({t["subject"] for t in X["timelines"]})


def test_step119_new_sections_and_selective_enforcement():
    """Непрочитанная «Панорама», распродажи и выступление 2001 года: правки с причиной, у каждого дела указан исход, угроза не выдана за доказанную цель."""
    C = {c["id"]: c for c in L("historical_claims")}; S = {s["id"]: s for s in L("source_dependency")["sources"]}
    r = json.loads((R/"code/history/state/round119.json").read_text(encoding="utf-8")); fx = json.loads((R/"code/history/state/fixes119.json").read_text(encoding="utf-8"))
    for f in fx: assert any(x["why"] == f["why"] for x in C[f["claim_id"]]["corrections"]), f["claim_id"]
    for e in r["source_edits"]: assert any(x["old"] == e["old"] and x["new"] == e["new"] and x["why"] for x in S[e["id"]]["corrections"]), e
    assert set(r["sources"]) <= {c[3] for c in r["claims"]} | {f["new"] for f in fx if f["field"] == "source"} and all("Ограничение:" in c[4] for c in r["claims"])
    X = json.loads((R/"code/graph/input/expansion.json").read_text(encoding="utf-8")); assert not re.search(r"S119[A-Z]+_|\bG_[A-Z]\b", json.dumps(X, ensure_ascii=False))
    assert len([t["subject"] for t in X["timelines"]]) == len({t["subject"] for t in X["timelines"]})
    d = L("selective_enforcement"); assert len(d["participants"]) == 25 and all(c["outcome"] for c in d["cases"])
    assert not any("цель" in x["claim"].lower() and x["verdict"] == "показано" for x in d["ladder"])   # мотив не подтверждён документом
    assert all(m["for"] and m["against"] for m in d["models"]) and "нейтральн" in " ".join(d["method"])


def test_step120_industries_are_told_from_the_enterprise():
    """Промышленные империи: правки с причиной, обещанное не выдано за уплаченное, новые истории без рабочих кодов."""
    C = {c["id"]: c for c in L("historical_claims")}; S = {s["id"]: s for s in L("source_dependency")["sources"]}
    r = json.loads((R/"code/history/state/round120.json").read_text(encoding="utf-8")); fx = json.loads((R/"code/history/state/fixes120.json").read_text(encoding="utf-8"))
    for f in fx: assert any(x["why"] == f["why"] for x in C[f["claim_id"]]["corrections"]), f["claim_id"]
    for e in r["source_edits"]: assert any(x["old"] == e["old"] and x["new"] == e["new"] and x["why"] for x in S[e["id"]]["corrections"]), e
    assert set(r["sources"]) <= {c[3] for c in r["claims"]} | {f["new"] for f in fx if f["field"] == "source"} and all("Ограничение:" in c[4] for c in r["claims"])
    X = json.loads((R/"code/graph/input/expansion.json").read_text(encoding="utf-8")); assert not re.search(r"S120[A-Z]+_|\bG_[A-Z]\b", json.dumps(X, ensure_ascii=False)) and len(X["timelines"]) == len({t["subject"] for t in X["timelines"]})
    m = json.loads((R/"code/graph/input/center_sectors.json").read_text(encoding="utf-8")); ids = [i for v in m.values() for i in v]; assert len(m) == 7 and set(ids) <= set(C) and len(ids) == len(set(ids))


def test_step121_little_studied_owners():
    """Малоизученные владельцы: правки с причиной, обещанное не выдано за уплаченное, новые истории без рабочих кодов."""
    C = {c["id"]: c for c in L("historical_claims")}; S = {s["id"]: s for s in L("source_dependency")["sources"]}
    r = json.loads((R/"code/history/state/round121.json").read_text(encoding="utf-8")); fx = json.loads((R/"code/history/state/fixes121.json").read_text(encoding="utf-8"))
    for f in fx: assert any(x["why"] == f["why"] for x in C[f["claim_id"]]["corrections"]), f["claim_id"]
    for e in r["source_edits"]: assert any(x["old"] == e["old"] and x["new"] == e["new"] and x["why"] for x in S[e["id"]]["corrections"]), e
    assert set(r["sources"]) <= {c[3] for c in r["claims"]} | {f["new"] for f in fx if f["field"] == "source"} and all("Ограничение:" in c[4] for c in r["claims"])
    X = json.loads((R/"code/graph/input/expansion.json").read_text(encoding="utf-8")); assert not re.search(r"S121[A-Z]+_|\bG_[A-Z]\b", json.dumps(X, ensure_ascii=False)) and len(X["timelines"]) == len({t["subject"] for t in X["timelines"]})


def test_step122_least_covered_sectors():
    """Наименее изученные отрасли: правки с причиной, обещанное не выдано за уплаченное, новые истории без рабочих кодов."""
    C = {c["id"]: c for c in L("historical_claims")}; S = {s["id"]: s for s in L("source_dependency")["sources"]}
    r = json.loads((R/"code/history/state/round122.json").read_text(encoding="utf-8")); fx = json.loads((R/"code/history/state/fixes122.json").read_text(encoding="utf-8"))
    for f in fx: assert any(x["why"] == f["why"] for x in C[f["claim_id"]]["corrections"]), f["claim_id"]
    for e in r["source_edits"]: assert any(x["old"] == e["old"] and x["new"] == e["new"] and x["why"] for x in S[e["id"]]["corrections"]), e
    assert set(r["sources"]) <= {c[3] for c in r["claims"]} | {f["new"] for f in fx if f["field"] == "source"} and all("Ограничение:" in c[4] for c in r["claims"])
    X = json.loads((R/"code/graph/input/expansion.json").read_text(encoding="utf-8")); assert not re.search(r"S122[A-Z]+_|\bG_[A-Z]\b", json.dumps(X, ensure_ascii=False)) and len(X["timelines"]) == len({t["subject"] for t in X["timelines"]})


def test_step123_thin_sectors_and_hidden_owners():
    """Восьмой круг: правки с причиной, обещанное не выдано за уплаченное, новые истории без рабочих кодов."""
    C = {c["id"]: c for c in L("historical_claims")}; S = {s["id"]: s for s in L("source_dependency")["sources"]}
    r = json.loads((R/"code/history/state/round123.json").read_text(encoding="utf-8")); fx = json.loads((R/"code/history/state/fixes123.json").read_text(encoding="utf-8"))
    for f in fx: assert any(x["why"] == f["why"] for x in C[f["claim_id"]]["corrections"]), f["claim_id"]
    for e in r["source_edits"]: assert any(x["old"] == e["old"] and x["new"] == e["new"] and x["why"] for x in S[e["id"]]["corrections"]), e
    assert set(r["sources"]) <= {c[3] for c in r["claims"]} | {f["new"] for f in fx if f["field"] == "source"} and all("Ограничение:" in c[4] for c in r["claims"])
    X = json.loads((R/"code/graph/input/expansion.json").read_text(encoding="utf-8")); assert not re.search(r"S123[A-Z]+_|\bG_[A-Z]\b", json.dumps(X, ensure_ascii=False)) and len(X["timelines"]) == len({t["subject"] for t in X["timelines"]})


def test_step124_little_studied_buyers():
    """Девятый круг: правки с причиной, обещанное не выдано за уплаченное, новые истории без рабочих кодов."""
    C = {c["id"]: c for c in L("historical_claims")}; S = {s["id"]: s for s in L("source_dependency")["sources"]}
    r = json.loads((R/"code/history/state/round124.json").read_text(encoding="utf-8")); fx = json.loads((R/"code/history/state/fixes124.json").read_text(encoding="utf-8"))
    for f in fx: assert any(x["why"] == f["why"] for x in C[f["claim_id"]]["corrections"]), f["claim_id"]
    for e in r["source_edits"]: assert any(x["old"] == e["old"] and x["new"] == e["new"] and x["why"] for x in S[e["id"]]["corrections"]), e
    assert set(r["sources"]) <= {c[3] for c in r["claims"]} | {f["new"] for f in fx if f["field"] == "source"} and all("Ограничение:" in c[4] for c in r["claims"])
    X = json.loads((R/"code/graph/input/expansion.json").read_text(encoding="utf-8")); assert not re.search(r"S124[A-Z]+_|\bG_[A-Z]\b", json.dumps(X, ensure_ascii=False)) and len(X["timelines"]) == len({t["subject"] for t in X["timelines"]})
