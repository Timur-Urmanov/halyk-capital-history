"""Финансовая ревизия: слой отделён от фактов, оценки раздельны, расчёты сходятся, обвинений нет."""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); import build as B
D = B.load(); L = lambda n: B.J(B.O / f"{n}.json"); ALL = json.dumps(D, ensure_ascii=False)
def test_links_resolve(): assert len(B.link(D)) == len(D["hypotheses"])
def test_every_hypothesis_is_complete():
    for h in D["hypotheses"]:
        assert h["facts"] and h["steps"] and h["mechanism_text"] and h["distinguish"] and h["conclusion"] and h["disagreement"], h["id"]
        assert all(f["claims"] for f in h["facts"]), h["id"]; assert len(h["scenarios"]) >= 3, h["id"]; assert set(h["ratings"]) == set(B.RATE) == set(h["rating_notes"]), h["id"]
    assert all(len(h["scenarios"]) >= 4 for h in D["hypotheses"] if h["case"] == "F01")
def test_two_sides_present():
    for h in D["hypotheses"]: assert h["for"] and h["against"], h["id"]
def test_proof_needs_documents():
    """Механизм считается показанным, только если документ есть почти на каждом шаге."""
    for h in D["hypotheses"]:
        if h["ratings"]["proof"] >= 4: assert all(s["shown"] == "документ" for s in h["steps"]), h["id"]
def test_missing_document_is_not_an_argument():
    for h in D["hypotheses"]:
        for a in h["against"]: assert not re.match(r"(Документ\w* не найден|Нет документ|Доказательств нет)", a["text"]), (h["id"], a["text"])
def test_missing_prosecution_is_neutral():
    """Нет дела, приговора или решения суда — не довод ни за, ни против, и не слабость версии."""
    w = r"(уголовн\w+ дел\w*|приговор\w*|решени\w+ суда|следстви\w+|\bдел[ао]\b)"; bad = re.compile(rf"{w}[^.]*\b(нет|не было|не найден\w*|не возбужд\w*)\b|\b(нет|не было|не найден\w*)\b[^.]*{w}", re.I)
    for h in D["hypotheses"]:
        for t in [a["text"] for a in h["against"] + h["for"]] + [x for s in h["scenarios"] for x in s["does_not_fit"] + s["fits"]] + list(h["rating_notes"].values()): assert not bad.search(t), (h["id"], t)
def test_contours_are_separate():
    for k, v in D["flows"].items(): assert set(v) >= {"assets", "cash", "liabilities", "unlinked"} and v["unlinked"], k
def test_reconstruction_arithmetic():
    for r in D["reconstructions"]:
        for w in r["rows"]: assert w["low"] is None or w["high"] is None or w["low"] <= w["high"], (r["case"], w)
def test_no_presumed_wrongdoing_in_fact_graph():
    ids = {h["id"] for h in D["hypotheses"]}; g = json.loads((B.R / "data/graph/multigraph.json").read_text())
    assert not [e for e in g["edges"] if ids & set(e["hypothesis_id"])]
def test_historical_statuses_untouched():
    t = json.dumps(json.loads((B.R / "data/history/hypothesis_register.json").read_text()), ensure_ascii=False); assert not [h["id"] for h in D["hypotheses"] if h["id"] in t]
def test_law_is_not_retroactive():
    for n in D["norms"]: assert n["in_force_from"], n
    for x in D["legal"]: assert x["level"] in B.LEVELS and x["missing"] and x["excludes"], x["case"]
def test_no_accusations_or_internal_codes():
    for w in ("украл", "мошенник", "преступник", "похитил"): assert w not in ALL.lower(), w
    pub = json.dumps({k: D[k] for k in ("hypotheses", "synthesis", "rejected")}, ensure_ascii=False); assert not re.search(r"\bF[ABCDEF]/|\bагент\s+F[A-F]\b|S115F", pub)
def test_generated_matches_inputs():
    assert L("summary")["hypotheses"] == len(D["hypotheses"]) and len(L("for_against_matrix")) == len(D["hypotheses"]) and L("flows") == D["flows"]
