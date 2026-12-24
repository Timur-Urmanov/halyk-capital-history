"""Проверки опубликованного графа: полнота полей, запреты, время, версии, отсутствие подмены смысла."""
import csv, json, pathlib, re
import pytest
import ingest as I, model as M, schema as S
R = pathlib.Path(__file__).resolve().parents[3]; D = R / "data" / "graph"
if not (D / "multigraph.json").exists(): pytest.skip("граф ещё не собран", allow_module_level=True)
L = lambda n: json.loads((D / n).read_text(encoding="utf-8")); G = L("multigraph.json")["edges"]; ENT = L("entities.json"); N = {n["id"]: n for n in ENT["entities"]}
FIELDS = "source_id target_id relation_type date_from date_to transaction_date amount currency ownership_pct evidence_ids evidence_type confidence hypothesis_id".split()

def test_every_edge_has_the_required_fields_and_known_ends():
    for e in G:
        assert set(FIELDS) <= set(e) and e["source_id"] in N and e["target_id"] in N and e["source_id"] != e["target_id"] and e["relation_type"] in S.RELATIONS
        assert all(re.fullmatch(r"(\d{4}(-\d\d(-\d\d)?)?)?", e[k]) for k in ("date_from", "date_to", "transaction_date")), e["id"]
        assert e["ownership_pct"] is None or 0 <= e["ownership_pct"] <= 100, e["id"]
        assert not (e["date_from"] and e["date_to"]) or e["date_to"][:4] >= e["date_from"][:4], e["id"]
def test_every_edge_leads_to_a_document_or_a_source_table(): assert all(e["evidence_ids"] or e["claim_ids"] or e["tables"] for e in G) and all(c in I.CLAIMS for e in G for c in e["claim_ids"])
def test_edge_ids_are_unique(): assert len({e["id"] for e in G}) == len(G)
def test_tiers_follow_the_rule():
    for e in G:
        if e["tier"] == "A": assert e["evidence_type"] == "A" and e["modality"] == "fact"
        if e["modality"] in ("party", "calc", "hypothesis") or e["relation_type"] == "suspected": assert e["tier"] in "CD"
        if e["relation_type"] in ("address", "coincidence"): assert e["tier"] == "D"
def test_loans_kinship_and_addresses_are_never_ownership_or_control(): assert not (S.OWNERSHIP | S.CONTROL) & {"loan", "kin", "address", "coincidence", "joint", "professional", "manage", "guarantee"}
def test_all_names_are_resolved_exactly_once():
    ent = M.Entities(); raw = I.structured() + M.text_edges(); names = {x for e in raw for x in (e["src"], e["dst"])}
    assert not [n for n in names if (n in ent.alias) + (n in ent.drop) + (n in ent.comp) != 1]
def test_no_identity_by_name_only(): assert all(c["reason"].strip() and c["status"] in ("открыто", "не объединены", "объединены") for c in ENT["collisions"])
def test_known_homonyms_stay_apart():
    a = M.Entities().alias
    for x, y in (("Mercury Properties", "Меркурий"), ("Центральный депозитарий", "Народный банк"), ("Казкоммерцбанк", "Народный банк"), ("Азия-Инвест", "Азия-Инвест (никелевый проект)"), ("Мангистаумунайгаз", "Central Asia Petroleum")):
        if x in a and y in a: assert a[x] != a[y], (x, y)
def test_slices_never_use_later_edges():
    first = {e["id"]: e["date_from"][:4] for e in G}; assert all(not M.years(e) or min(M.years(e)) >= int(first[e["id"]]) and (min(M.years(e)) == int(first[e["id"]]) or "elite_edges" in e["tables"]) for e in G); T = L("timeline.json")["years"]
    for t in T: assert t["edges"] == sum(t["year"] in M.years(e) for e in M.version(G, "C") if e["relation_type"] in S.ECONOMIC)
def test_forbidden_names_and_private_data_are_absent():
    t = "".join(p.read_text(encoding="utf-8") for d in (D, R / "reports/graph", R / "docs/graph") for p in d.glob("*.*")); assert not re.search(r"Кириченко|Куркаев|Kiritchenko|Kurkaev|Krukayev|\bPetron\b|\bПетрон\b", t)
    words = [e["note"] or "" for e in G] + [x for n in N.values() for x in [n["name"], *n["original_names"]]]; assert not [w for w in words if re.search(r"\b\d{12}\b", w)]   # суммы в тенге тоже бывают двенадцатизначными, поэтому смотрим только слова
def test_every_reviewed_anomaly_has_an_ordinary_explanation(): assert all(a["check"] and a["title"] for a in L("anomalies.json") if a.get("ordinary"))
def test_hypotheses_are_complete_and_new():
    old = {h["id"] for h in json.loads((R / "data/history/hypothesis_register.json").read_text(encoding="utf-8"))}
    for h in L("hypotheses.json"): assert h["id"] not in old and all(h[k] for k in ("title", "text", "basis", "pattern", "mechanism", "alternatives", "supports", "missing", "refute_if", "search")) and "contradicts" in h, h["id"]
def test_chains_keep_four_kinds_of_continuity_apart_and_cite_real_records():
    for c in L("chains.json"):
        assert set(c["continuity"]) == {"ownership", "control", "money", "group"} and c["alternatives"] and c["funding_check"]
        for s in c["steps"]: assert s.get("gap") or s["claims"] and all(k in I.CLAIMS for k in s["claims"]), (c["title"], s["what"])
def test_csv_matches_json(): assert len(list(csv.DictReader((D / "edges.csv").open(encoding="utf-8")))) == len(G)
def test_pagerank_is_reported_only_for_directed_money_and_ownership():
    t = (R / "reports/graph/03_CENTRALITY.md").read_text(encoding="utf-8"); assert "не применяется" in t and "Это не мера богатства" in t

def test_state_bank_rescue_is_not_recorded_as_loans():
    ev = {k: e for e in G for k in e["event_ids"] if k in ("K41", "K42", "K47", "K48", "K52", "K56", "K62")}; assert {k: e["relation_type"] for k, e in ev.items()} == dict(K41="invest", K42="deposit", K47="invest", K48="deposit", K52="payment", K56="invest", K62="deposit")
def test_securities_taken_out_of_a_bank_are_not_a_purchase_of_it(): assert not [e for e in G if "H234" in e["claim_ids"] and e["relation_type"] in ("acquire", "sale") and e["target_id"] == "turan"]
def test_nominee_accounts_are_never_owners(): assert not [e for e in G if e["relation_type"] in ("own", "beneficial", "control") and re.search("Bank of New York|Центральный депозитарий", N[e["source_id"]]["name"])]
def test_no_source_no_top_tier(): assert not [e["id"] for e in G if not e["evidence_ids"] and not e["claim_ids"] and e["tier"] == "A"]
def test_reviewed_notes_point_to_living_anomalies():
    notes = json.loads((R / "code/graph/input/anomaly_notes.json").read_text(encoding="utf-8")); keys = {a["key"] for a in L("anomalies.json")}; assert not set(notes) - keys

def test_a_minority_through_an_affiliate_is_holding_not_control(): assert not [e["id"] for e in G if e["relation_type"] == "control" and e["ownership_pct"] is not None and e["ownership_pct"] < 50 and "historical_bank_shareholders" in e["tables"]]
def test_joint_buyers_are_one_sale_and_buybacks_are_out():
    p = L("patterns.json"); assert not [d for d in p["deals"] if d["buyer"] == d["object"]] and p["all"]["sales"] < p["all"]["deals"]; h = [s for s in p["state"]["local_sales_list"] if s["object"] == "halyk" and s["year"] == 2001]; assert len(h) == 1 and len(h[0]["buyers"]) == 5
def test_summary_numbers_are_filled(): t = (R / "reports/graph/SUMMARY.md").read_text(encoding="utf-8"); assert "{" not in t and "None" not in t

def test_tv_channel_is_not_the_fuel_company():
    """«КТК» — и телеканал, и топливная фирма; акционером банка была фирма (ошибка шага 113)."""
    assert not [e for e in G if "ktk" in (e["source_id"], e["target_id"]) and "kaspi_bank" in (e["source_id"], e["target_id"])]


def test_company_deals_are_not_personal_deals():
    """Сделка банка или публичной компании не записана на её акционера."""
    G = [e for e in json.loads((D / "multigraph.json").read_text(encoding="utf-8"))["edges"] if "elite_deals" in e["tables"]]
    P = {(e["source_id"], e["target_id"]) for e in G}
    assert ("rakishev", "halyk") in P and ("halyk", "kkb") in P and ("t_kulibayev", "kkb") not in P and ("d_kulibayeva", "kkb") not in P
    assert ("t_kulibayev", "karibzhanov") not in P and ("vl_kim", "eurasia_gold") not in P and ("n_subkhanberdin", "turanalem") not in P
