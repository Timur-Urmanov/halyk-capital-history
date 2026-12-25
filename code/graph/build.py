"""Собирает data/graph/* и docs/graph/index.html. Запуск: python3 build.py (после build.py в code/history)."""
import collections, csv, json, pathlib, sys
import analyze as Z, frontier as FR, ingest as I, metrics as T, model as M, schema as S, shift as SH
R = pathlib.Path(__file__).resolve().parents[2]; O = R / "data" / "graph"; H = pathlib.Path(__file__).resolve().parent
def inp(n, d): p = H / "input" / n; return json.loads(p.read_text(encoding="utf-8")) if p.exists() else d
def out(n, x): O.mkdir(parents=True, exist_ok=True); (O / n).write_text(json.dumps(x, ensure_ascii=False, indent=1, sort_keys=False) + "\n", encoding="utf-8")
def table(n, rows, cols):
    with (O / n).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(cols)
        for r in rows: w.writerow([";".join(map(str, v)) if isinstance(v := r.get(c), list) else "" if v is None else v for c in cols])

def quality(g, raw, ent):
    by = collections.defaultdict(lambda: collections.Counter())
    for x in raw:
        b = by[x["table"]]; b["рёбер"] += 1; b["без даты"] += not (x["transaction_date"] or x["date_from"]); b["без источника"] += not x["evidence_ids"]
        if x["relation"] in M.EVENTS: b["сделок"] += 1; b["сделок без суммы"] += x["amount"] is None
        if x["relation"] in S.OWNERSHIP: b["владений"] += 1; b["владений без доли"] += x["ownership_pct"] is None
    e = g["edges"]; c = collections.Counter(t for x in e for t in {x["independent_sources"]})
    return dict(tables={k: dict(v) for k, v in sorted(by.items())}, dropped=g["stats"]["dropped"], unresolved=g["stats"]["unresolved"], tiers=dict(sorted(collections.Counter(x["tier"] for x in e).items())), modality=dict(collections.Counter(x["modality"] for x in e).most_common()),
                relations={S.RELATIONS[k][0]: v for k, v in collections.Counter(x["relation_type"] for x in e).most_common()}, one_source=c[1], two_or_more_sources=sum(v for k, v in c.items() if k > 1), undated=sum(not x["date_from"] for x in e), collisions=dict(collections.Counter(x["status"] for x in ent.raw.get("collisions", []))))

def main():
    ent = M.Entities(); raw = I.structured() + M.text_edges() + M.successions(ent); g = M.build(ent, raw); known = Z.studied(g); name = {n["id"]: n["label"] for n in g["nodes"]}
    for n in g["nodes"]: n["records"] = known[n["id"]]
    met, struct = Z.all_metrics(g["edges"]); st = Z.stability(g, known); cl = Z.clusters(g); tl = Z.timeline(g); order = Z.time_order(g)
    for k in cl["clusters"]: k["name"] = " · ".join(name[v] for v in k["members"][:3])
    notes = inp("anomaly_notes.json", {}); an = Z.anomalies(g, st, known) + Z.more_anomalies(g, cl)
    for a in an: a.update(notes.get(a["key"], {}))
    gone = inp("anomaly_dismissed.json", {})
    for a in an:
        why = gone.get(a["rule"], {}).get(a["key"].split(":")[1])
        if why and "ordinary" not in a: a["dismissed"] = why
    prim = {p: {v: [dict(id=i, **r) for i, r in sorted(t.items())] for v, t in d.items()} for p, d in met.items()}
    out("entities.json", dict(entities=g["nodes"], collisions=ent.raw.get("collisions", []), successions=ent.raw.get("successions", []), composite=ent.raw.get("composite", []), not_actor=sorted(ent.drop)))
    out("multigraph.json", dict(schema=dict(relations={k: dict(name=v[0], family=v[1], direction=v[2], symmetric=k in S.SYMMETRIC) for k, v in S.RELATIONS.items()}, tiers=S.TIERS, projections=Z.P["projections"]), edges=g["edges"]))
    table("edges.csv", g["edges"], "id source_id target_id relation_type date_from date_to transaction_date amount currency ownership_pct evidence_ids evidence_type modality confidence tier independent_sources claim_ids hypothesis_id".split())
    table("nodes.csv", g["nodes"], "id name type sector country records original_names".split())
    top = {p: {v: sorted(t, key=lambda r: (-r["betweenness"], r["id"]))[:50] for v, t in d.items()} for p, d in prim.items()}   # полные таблицы — в centrality.csv
    out("centrality.json", dict(top50_by_betweenness=top, structure=struct, by_kind=Z.by_kind(g))); rows = [dict(projection=p, version=v, name=name[r["id"]], **r) for p, d in prim.items() for v, t in d.items() for r in t if v != "D" or p == "full"]
    table("centrality.csv", rows, "projection version id name in_degree out_degree degree betweenness harmonic pagerank core articulation component".split())
    out("stability.json", st); out("clusters.json", cl); out("timeline.json", tl); out("time_order.json", order); out("sectors.json", dict(connectivity=Z.sectors(g), concentration=Z.concentration(g)))
    pt = Z.patterns(g); out("patterns.json", pt); out("anomalies.json", an); out("chains.json", inp("chains.json", [])); out("hypotheses.json", inp("hypotheses.json", [])); out("search_queue.json", inp("queue.json", [])); q = quality(g, raw, ent); out("quality.json", q)
    s = dict(step=123, raw=g["stats"]["raw"], edges=len(g["edges"]), nodes=len(g["nodes"]), tiers=q["tiers"], clusters=len(cl["clusters"]), stable_clusters=sum(c["stable"] for c in cl["clusters"]), patterns={k: pt[k] for k in ("all", "state", "banks", "by_period", "foreign_buyers", "foreign_exits")}, holding={k: v for k, v in pt["holding"].items() if k != "rows"}, stable_subjects=[r["id"] for r in st["rows"] if r["stable"]], anomalies=dict(collections.Counter(a["rule"] for a in an)), time_order={k: order[k] for k in ("observed", "same_month", "forward", "reverse", "expected", "p_value", "subjects")}, structure_economic_C={k: v for k, v in struct["economic"]["C"].items() if k in ("nodes", "edges", "weak_components", "largest_share", "articulation_points", "bridges")}); out("summary.json", s)
    import center as CE; sp = inp("center_sectors.json", {}); ce = CE.compute(g["edges"], g["nodes"], sp); later = [(k, CE.compute(g["edges"], g["nodes"], inp(f"center_sectors_{k}.json", {})), inp(f"center_prereg_{k}.json", {})) for k in range(122, s["step"] + 1) if (H / f"input/center_sectors_{k}.json").exists()]
    out("center.json", dict(ce, later={str(k): x for k, x, _ in later})); p_ = R / "reports/graph"; p_.mkdir(parents=True, exist_ok=True); (p_ / "18_CENTER.md").write_text(CE.text(ce, name, inp("center_prereg_120.json", {}), later), encoding="utf-8")
    import collection as CO; co = CO.main(); out("collection.json", co); (p_ / "19_COLLECTION.md").write_text(CO.text(co, name, inp("collection_prereg_121.json", {}), [x for x in (inp(f"collection_step{k}.json", None) for k in range(120, s["step"])) if x]), encoding="utf-8")
    out("shift.json", SH.compare(inp("baseline_113.json", {}), {p: v["C"] for p, v in prim.items() if "C" in v}, cl["clusters"], struct, len(g["nodes"]), len(g["edges"])))
    fr = FR.frontier(**FR.load(R), screen=inp("frontier_screen.json", {})); hand = inp("frontier_manual.json", {})
    for i, d in enumerate(fr["directions"]):
        d.update({k: v for k, v in hand.get(d["node"], {}).items()})
        if d.get("rank", 999) > 200: d.pop("profile", None)
    out("frontier.json", fr)
    import report; report.names(); page(g, cl, tl, st, an, s, report.html(report.summary(s, st))); return s

def page(g, cl, tl, st, an, s, text):
    kinds = dict(person="человек", family="семья", bank="банк", company="фирма", holding="холдинг", fund="фонд", foreign_company="иностранная фирма", asset="объект", association="объединение", state="государство", foreign_state="иностранное государство", ifi="международная организация", group="группа", school="учебное заведение", unknown_party="неустановленное лицо")
    deg = collections.Counter(v for e in M.version(g["edges"], "C") for v in (e["source_id"], e["target_id"])); used = {k for e in g["edges"] for k in e["evidence_ids"]}; hyp = {h["id"]: h["text"][:220] for h in json.loads((R/"data/history/hypothesis_register.json").read_text(encoding="utf-8")) if isinstance(h, dict) and "id" in h and "text" in h}
    D = dict(summary=text, nodes=[dict(id=n["id"], name=n["label"], type=n["type"], kind=kinds.get(n["type"], ""), sector=n.get("sector"), deg=deg[n["id"]], also=[a for a in dict.fromkeys([n["name"], *n["original_names"]]) if a != n["label"]][:8]) for n in g["nodes"]], relations={k: v for k, v in S.RELATIONS.items()}, events=sorted(M.EVENTS), symmetric=sorted(S.SYMMETRIC), economic=sorted(S.ECONOMIC), money=sorted(S.MONEY),
             edges=[[e["source_id"], e["target_id"], e["relation_type"], e["date_from"], e["date_to"], e["ownership_pct"], e["amount"], e["currency"], e["tier"], e["evidence_ids"], e["claim_ids"][:12], e["hypothesis_id"][:6], (e["note"] or "")[:200], e["modality"], *([e["shown_years"]] if "elite_edges" in e["tables"] else [])] for e in g["edges"]], usd={i: u for i, e in enumerate(g["edges"]) if (u := Z.usd(e))}, sources={k: [I.SRC[k]["title"][:140], I.SRC[k].get("url") or ""] for k in sorted(used) if k in I.SRC},
             modality=dict(fact="факт по источнику", reported="сообщение", party="слова заинтересованной стороны", calc="расчёт", hypothesis="предположение"), hyp=hyp, clusters=[{k: c[k] for k in ("id", "name", "size", "members", "inner_edges", "cut_edges", "stable", "mean")} for c in cl["clusters"]], cluster_links=[[x["a"], x["b"], x["count"]] for x in cl["links"]], timeline=tl["years"], periods=tl["periods"], stability=st["rows"],
             anomalies=[a for a in an if a.get("ordinary")], chains=inp("chains.json", []), hypotheses=inp("hypotheses.json", []), gaps=inp("queue.json", []), years=[t["year"] for t in tl["years"]], default=max((n["id"] for n in g["nodes"] if n["type"] == "bank"), key=lambda i: deg[i]), lead=inp("texts.json", {}).get("lead", f"{s['nodes']} субъектов и {s['edges']} связей из всех таблиц и записей исследования."))
    f = json.loads((O / "frontier.json").read_text(encoding="utf-8")); pc = lambda x: "—" if x is None else f"{x * 100:.0f}%"
    D["histories"] = inp("expansion.json", None)
    D["thin"] = dict(directions=[dict(node=d["node"], label=d["label"], rank=d["rank"], unknown=[x if isinstance(x, str) else str(x) for x in (d.get("unknown") or [])], docs=d.get("docs") if isinstance(d.get("docs"), str) else "; ".join(map(str, d.get("docs") or [])), status=d["status"]) for d in sorted(f["directions"], key=lambda d: d.get("rank") or 999) if (d.get("rank") or 999) <= 40],
                     bias=[dict(name=b["name"], documents=b["documents"], primary=b["primary"], years=f"{b['years'][0]}–{b['years'][1]}" if b["years"] and b["years"][0] else "—", deals=b["deals"], priced=pc(b["deals_with_price"])) for b in sorted(f["bias"], key=lambda b: -b["documents"]) if b["documents"] >= 5])
    p = R / "docs" / "graph"; p.mkdir(parents=True, exist_ok=True); (p / "index.html").write_text((H / "page.html").read_text(encoding="utf-8").replace("/*DATA*/null", json.dumps(D, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")), encoding="utf-8")

if __name__ == "__main__": print(json.dumps(main(), ensure_ascii=False, indent=1))
