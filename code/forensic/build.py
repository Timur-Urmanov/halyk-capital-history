"""Финансовая ревизия: отдельный слой над реестром. Проверяет вход, связывает гипотезы с записями и графом, пишет data/forensic, reports/forensic, docs/forensic.

Слой не меняет ни реестр, ни граф установленных фактов, ни статусы исторических гипотез: связь идёт только отсюда туда."""
import collections, json, pathlib, re
H = pathlib.Path(__file__).resolve().parent; R = H.parents[1]; I = H / "input"; O = R / "data" / "forensic"
J = lambda p: json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
inp = lambda n: J(I / f"{n}.json")
RATE = dict(facts="Надёжность фактов", consistency="Сходится ли счёт", anomaly="Насколько необычно", proof="Доказан ли механизм", need="Нужно ли расследование")
LEVELS = ("экономическая аномалия", "индикатор возможного нарушения", "есть часть признаков", "установлено судом")
CONTOURS = dict(assets="Имущество", cash="Деньги", liabilities="Долги и убытки")

def claims_in(x):
    if isinstance(x, dict): return {c for k, v in x.items() for c in (v if k in ("claims", "historical_claims") and isinstance(v, list) else claims_in(v))}
    return {c for v in x for c in claims_in(v)} if isinstance(x, list) else set()
def load(): return {n: inp(n) for n in ("cases", "hypotheses", "rejected", "flows", "reconstructions", "anomalies", "losses", "macro", "banks", "norms", "legal", "synthesis", "triage", "arguments", "sources", "audit")}
def link(d):
    """Связь с записями, гипотезами, узлами и рёбрами графа; неизвестная ссылка — ошибка сборки."""
    cl = {c["id"]: c for c in J(R / "data/history/historical_claims.json")}; hy = {h["id"] for h in J(R / "data/history/hypothesis_register.json")} | {h["id"] for h in J(R / "data/graph/hypotheses.json")}
    ent = J(R / "data/graph/entities.json")["entities"]; by = {}
    for e in ent:
        for n in [e["label"], e["name"], *e["original_names"]]: by.setdefault(n.lower(), e["id"])
    edges = collections.defaultdict(list)
    for e in J(R / "data/graph/multigraph.json")["edges"]:
        for c in e["claim_ids"]: edges[c].append(e["id"])
    for name, x in d.items():
        bad = sorted(c for c in claims_in(x) if re.fullmatch(r"H\d+", c) and c not in cl); assert not bad, (name, bad)
    out = []
    for h in d["hypotheses"]:
        assert h["case"] in d["cases"], h["id"]; assert not set(h["historical"]) - hy, (h["id"], set(h["historical"]) - hy)
        assert set(h["ratings"]) == set(RATE) and all(1 <= v <= 5 for v in h["ratings"].values()), h["id"]
        ids = {n: by.get(n.lower()) for n in h["nodes"]}; miss = [n for n, i in ids.items() if not i]; cs = sorted(claims_in(h) | set(h["claims"]), key=lambda c: int(re.sub(r"\D", "", c) or 0))
        src = sorted({cl[c]["source"] for c in cs if c in cl})
        out.append(dict(id=h["id"], case=h["case"], historical=h["historical"], claims=cs, sources=src, nodes=sorted({i for i in ids.values() if i}), nodes_not_in_graph=miss, edges=sorted({e for c in cs for e in edges[c]})))
    return out
def matrix(d):
    """Доводы «за» и «против» рядом; считаются независимые опоры, а не число доводов."""
    rows = []
    for h in d["hypotheses"]:
        q = lambda side: {k: sum(a["quality"] == k and not a.get("dependent_on") for a in h[side]) for k in ("сильный", "средний", "слабый")}
        rows.append(dict(id=h["id"], case=h["case"], title=h["title"], for_independent=q("for"), against_independent=q("against"), repeats=sum(bool(a.get("dependent_on")) for s in ("for", "against") for a in h[s]), no_evidence=len(h["no_evidence"]), steps_shown=sum(s["shown"] == "документ" for s in h["steps"]), steps=len(h["steps"]), **{"rate_" + k: v for k, v in h["ratings"].items()}))
    return rows
def main():
    d = load(); lk = link(d); mx = matrix(d); O.mkdir(parents=True, exist_ok=True)
    alt = [dict(id=h["id"], case=h["case"], title=h["title"], scenarios=h["scenarios"], distinguish=h["distinguish"]) for h in d["hypotheses"]]
    level = collections.Counter(x["level"] for x in d["legal"]); assert set(level) <= set(LEVELS), level
    s = dict(hypotheses=len(mx), rejected=len(d["rejected"]), cases=len(d["cases"]), triage_total=len(d["triage"]), triage_taken=sum(t["take"] for t in d["triage"]), anomalies=len(d["anomalies"]), losses=len(d["losses"]), banks=len(d["banks"]["banks"]), banks_control=sum(b["group"] == "контроль" for b in d["banks"]["banks"]),
             norms=len(d["norms"]), legal=len(d["legal"]), legal_levels=dict(level), proof={str(k): sum(m["rate_proof"] == k for m in mx) for k in range(1, 6)}, proven=[m["id"] for m in mx if m["rate_proof"] >= 4], reconstructions=len(d["reconstructions"]), unlinked=sum(len(v["unlinked"]) for v in d["flows"].values()))
    for n, x in {**{k: d[k] for k in d}, "links": lk, "for_against_matrix": mx, "alternatives": alt, "summary": s}.items(): (O / f"{n}.json").write_text(json.dumps(x, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    import report; report.main(d, lk, mx, s); return s
if __name__ == "__main__": print(json.dumps(main(), ensure_ascii=False, indent=1))
