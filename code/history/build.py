"""Собирает исторический реестр, банки и финансовые потоки. Запуск: python code/history/build.py"""
import json, pathlib, re, sys
from collections import Counter
from functools import lru_cache
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from data import *
import finance as FN, banks3 as B3, halyk_state as HS, foreign_sources as FS, aviso as AV, deval as DV, mgmt as MG, sugar as SG, metal as MT, restruct as RS, halyk_graph as HG, coupon as CP, origins as OR, dormant as DM, archive_round49, archive_round50, archive_round51, archive_round52, archive_round53, archive_round54, archive_round55, archive_round56, archive_round57, archive_round58, archive_round59, archive_round60, archive_round61, archive_round62, archive_round63, archive_round64, archive_round65, archive_round66, archive_round67, archive_round68, archive_round69, archive_round70, archive_round71, archive_round72, archive_round73, archive_round74, archive_round75, archive_round76, archive_round77, archive_round78, archive_round79, archive_round80, archive_round81, archive_round82, archive_round83, archive_round84, archive_round85, archive_round86, archive_round87, archive_round88, archive_round89, archive_round90, archive_round91, archive_round92, archive_round93, strategic as SG93, archive_round94, joint_share as JS94, archive_round95, archive_round96, archive_round97, archive_round98, archive_round99, archive_round100, archive_round101, archive_round102, archive_round103, archive_round104, archive_round105, archive_round106, archive_round107, archive_round108, archive_round109, archive_round110, archive_round111, archive_round112, archive_round114, archive_round115, archive_round116, archive_round117, archive_round118, archive_round119, archive_round120, archive_round121, archive_round122, archive_round123, archive_round124, enforcement as EF, network as NW95, wikileaks as WL, alliance as AL, research_state as RSN
SRC.update(FN.NEW_SRC); DEP.extend(FN.NEW_DEP); UP.update(FN.NEW_UP); ASSETS.update(FN.NEW_ASSETS)
SRC.update(B3.SRC3); DEP.extend(B3.DEP3); UP.update(B3.UP3); ASSETS.update(B3.NEW_ASSETS3); FN.VER.update(B3.VER3)
SOURCE_LOG = RSN.apply_source_edits(SRC)
FN.SNAP.extend(B3.SNAP3); FN.BANKS.extend(B3.BANKS3); FN.CAREER.extend(B3.CAREER3)
for _h, _f in B3.FIX3.items(): FN.FIX.setdefault(_h, {}).update(_f)
R = pathlib.Path(__file__).resolve().parents[2]; D = R/"data/history"
V = lambda n: json.loads((R/f"data/elite/{n}.json").read_text(encoding="utf-8"))
YR = lambda s: int(m.group()) if s and (m := re.search(r"(19|20)\d\d", s)) else None
def save(n, d): (D/f"{n}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1)+"\n", encoding="utf-8")
@lru_cache(maxsize=None)
def roots(s):
    out, q = set(), [s]
    while q:
        x = q.pop()
        for a, b, _ in DEP:
            if a == x and b not in out: out.add(b); q.append(b)
    return frozenset(out)
def independent(a, b): return a != b and a not in roots(b) and b not in roots(a) and not (roots(a) & roots(b))
PREC = {0: "не датировано", 4: "год", 7: "месяц", 10: "день"}
# «решение суда» ставится только документам о решениях судов; постановления, программы и отчёты — «факт по документу»
COURT_SOURCES = {"PECK04", "USGS98", "NUK", "USC", "EWHC13", "EWHC10", "EWCA12", "EWHC13B", "DOJPR10", "EWHC23E", "USOPN20", "USCR774", "USFJ25"}
NOT_COURT_TYPE = {"DOJF15": FN.PARTY}  # ходатайство стороны, а не решение
# Расчёты и предположения не выдаются за документ: пометка ставится по первому слову записи
CALC, GUESS = "расчёт", "предположение"
KIND = re.compile(r"^(?:\[[^\]]*\]\s*)*(РАСЧЁТ|Расчёт|ГИПОТЕЗ)")
def claims():
    out = []
    for i, t in enumerate(C+FN.NEW_C+B3.NEW_C3, 1):
        a, d, m, x, y, s, p, v, src, n = t[:10]; h = f"H{i:03d}"
        c = dict(id=h, asset=a, event_date=d or None, mechanism=m, seller=x or None, buyer=y, stake_pct=s, price_usd_m=p, pledged_usd_m=v, budget_usd_m=None, assumed_debt_usd_m=None, source=src, note=n or None, claim_type=t[10] if len(t) > 10 else FN.FACT)
        if c["claim_type"] == FN.RULE and src not in COURT_SOURCES: c["claim_type"] = NOT_COURT_TYPE.get(src, FN.FACT)
        if c["claim_type"] == FN.FACT and (w := KIND.match(n or "")): c["claim_type"] = GUESS if w[1] == "ГИПОТЕЗ" else CALC
        for k, val in FN.FIX.get(h, {}).items(): c[k] = val if val != "" or k == "buyer" else None
        for x in getattr(FN, "EDITS", {}).get(h, ()):  # правка с сохранением прежней формулировки и причины
            old = x["old"] if x["field"] == "note" else c.get(x["field"])
            if x["field"] == "note":
                assert (x["old"] or "") in (c["note"] or ""), (h, x["old"])
                c["note"] = c["note"].replace(x["old"], x["new"], 1) if x["old"] else ((c["note"] or "").rstrip(". ") + ". " + x["new"]).lstrip(". ")
            elif x["field"] in ("price", "price_usd_m", "stake_pct"):
                x["field"] = "price_usd_m" if x["field"].startswith("price") else x["field"]; old = c[x["field"]]; c[x["field"]] = float(re.match(r"[\d.]+", str(x["new"]))[0]) if x["new"] not in (None, "") else None   # пусто: число в источнике не подтверждено
            else: c[x["field"]] = c[x["field"]].replace(x["old"], x["new"], 1) if x["old"] and x["old"] in (c[x["field"]] or "") else x["new"]
            c.setdefault("corrections", []).append(dict(field=x["field"], old=old, new=x["new"], why=x["why"]))
        src = c["source"]   # правка могла заменить перепечатку оригиналом
        c["date_precision"] = PREC[len(c["event_date"] or "")]; c["published"] = SRC[src][2]; c["doc_class"] = SRC[src][3]; c["read_as"] = SRC[src][4]; c["evidence"] = B3.CLS(src)
        st, via = FN.VER.get(h, ("прочитано в оригинале" if SRC[src][4] == ORIG else "не перепроверено", src)); c["check"] = st; c["check_source"] = via
        c["is_ownership"] = c["mechanism"] in (STK, CTL, FN.MERGE, BACK); out.append(c)
    return out
def conflicts(Q):
    out = []
    for a in ASSETS:
        q = [c for c in Q if c["asset"] == a and c["event_date"] and c["mechanism"] in (STK, CTL, AWD, BAL)]
        for i, x in enumerate(q):
            for y in q[i+1:]:
                if x["source"] == y["source"] or abs(int(x["event_date"][:4])-int(y["event_date"][:4])) > 1: continue
                same = x["buyer"].split(",")[0].split(":")[0].split(" ")[0] == y["buyer"].split(",")[0].split(":")[0].split(" ")[0]
                for f, n in (("stake_pct", "доля"), ("price_usd_m", "цена"), ("pledged_usd_m", "обещанные вложения")):
                    if x[f] and y[f] and x[f] != y[f] and (same or a in ("mmg", "aktobe", "kazchrome")): out.append(dict(asset=a, field=n, claims=[x["id"], y["id"]], values=[x[f], y[f]], sources=[x["source"], y["source"]]))
    for a, f, i, j in (("shnos", "покупатель", "OECD98", "PKZ04"), ("mmg", "владелец", "USGS97", "EURM98"), ("uzen", "состоялась ли продажа", "CCG99", "USGS97"), ("gold", "владелец", "PECK04", "WB02")):
        x, y = (next(c for c in Q if c["asset"] == a and c["source"] == s) for s in (i, j)); out.append(dict(asset=a, field=f, claims=[x["id"], y["id"]], values=[f"{x['buyer']} ({x['mechanism']})", f"{y['buyer']} ({y['mechanism']})"], sources=[i, j]))
    for x in out: x["status"], x["resolution"] = FN.RESOLVE.get((x["asset"], x["field"]), ("не разрешено", "Обе версии сохранены"))
    for a, f, v, s, st, n in FN.CONF: out.append(dict(asset=a, field=f, claims=[], values=v, sources=s, status=st, resolution=n or "Обе версии сохранены"))
    for a, f, v, s, st, k in B3.CONF3: out.append(dict(asset=a, field=f, claims=[], values=v, sources=s, status=st, resolution="Обе версии сохранены", kind=k))
    for x in out:
        if (x["asset"], x["field"]) in B3.RES3: x["status"], x["resolution"] = B3.RES3[(x["asset"], x["field"])]
        x.setdefault("kind", B3.KIND.get(x["field"], "механизм"))
        x["original_wording"] = [f"{s}: {v}" for s, v in zip(x["sources"], x["values"])]
    for i, x in enumerate(out, 1): x["id"] = f"X{i:02d}"
    return out
def _indep(src):
    # independent(a, b) означает непересечение {a}∪roots(a) и {b}∪roots(b); поэтому достаточно копить объединение, а не сравнивать попарно
    cl = {t: roots(t) | {t} for t in src}
    for s in src:
        g, used = [s], set(cl[s])
        for t in src:
            if used.isdisjoint(cl[t]): g.append(t); used |= cl[t]
        yield g
def snapshots():
    return [dict(id=f"S{i:02d}", asset=a, date=d, holders=[dict(holder=h, share=v[0], kind=v[1]) for h, v in hs.items()], total_known=round(sum(v[0] for v in hs.values()), 2), source=s, note=n or None) for i, (a, d, hs, s, n) in enumerate(FN.SNAP, 1)]
def registry(Q, SN):
    out = []
    for a, (n, s) in ASSETS.items():
        q = [c for c in Q if c["asset"] == a]; src = sorted({c["source"] for c in q} | {x["source"] for x in SN if x["asset"] == a}); ind = max((len(g) for g in _indep(src)), default=0)
        f = FIRST.get(a); out.append(dict(id=a, name=n, sector=s, original_owner=G, claims=[c["id"] for c in q], snapshots=[x["id"] for x in SN if x["asset"] == a], sources=src, independent_sources=ind, first_holder_kind=f[0] if f else None, first_holder_later_in_ranking=f[1] if f else None, first_holder_kept=f[2] if f else None, later_owner_in_ranking=LATER[a][0] if a in LATER else None, later_owner_sources=LATER[a][1] if a in LATER else None,
            periods=[dict(holder=h, kind=k, start=b, last_confirmed=e, mode=t) for x, h, k, b, e, t in P if x == a]))
    return out
def flows():
    return [dict(id=i, payer=a, payee=b, amount=m, currency=c, event_date=d or None, kind=k, purpose=p or None, terms=t or None, collateral=z or None, assets=s.split(), repayment=r or None, mechanism=mm, source=src, published=SRC[src][2], doc_class=SRC[src][3], read_as=SRC[src][4], claim_type=ct) for i, a, b, m, c, d, k, p, t, z, s, r, mm, src, ct in FN.FLOWS]
def flow_graph(F):
    nodes = sorted({f["payer"] for f in F} | {f["payee"] for f in F}); ix = {n: f"N{i:02d}" for i, n in enumerate(nodes, 1)}
    return dict(note="Отдельная модель: только задокументированные операции с деньгами и обязательствами. Связи владения и знакомства сюда не входят.", nodes=[dict(id=ix[n], label=n, state=n in (G, "бюджет") or n.startswith(("Нацбанк", "Центральный банк", "государственный"))) for n in nodes],
        edges=[dict(id=f["id"], source=ix[f["payer"]], target=ix[f["payee"]], kind=f["kind"], amount=f["amount"], currency=f["currency"], event_date=f["event_date"], mechanism=f["mechanism"], assets=f["assets"], doc=f["source"]) for f in F], mechanisms=[FN.M1, FN.M2, FN.M3, FN.M4, FN.M5, FN.M6, FN.M7, FN.M8],
        mechanism_found={m: [f["id"] for f in F if f["mechanism"] == m] for m in (FN.M1, FN.M2, FN.M3, FN.M4, FN.M5, FN.M6, FN.M7, FN.M8)})
def banks(Q, SN):
    return dict(banks=[{**b, "sources": b["sources"].split(), "claims": [c["id"] for c in Q if c["asset"] == b["id"]], "snapshots": [x["id"] for x in SN if x["asset"] == b["id"]], "flows": [f[0] for f in FN.FLOWS if b["id"] in f[10].split()]} for b in FN.BANKS],
        bank_count=[dict(year=y, banks=n, basis=w, source=s) for y, n, w, s in FN.COUNT], licences_cancelled=[dict(year=y, cancelled=n, source=s) for y, n, s in FN.CANCEL])
def hypotheses():
    H = {h: dict(id=h, text=t, supports=[], contradicts=[]) for h, t in FN.HYP}
    for i, (t, s, a, b) in enumerate(FN.OBS, 1):
        for h in a.split(): H[h]["supports"].append(f"O{i:02d}")
        for h in b.split(): H[h]["contradicts"].append(f"O{i:02d}")
    return dict(verdict="Победитель не выбран: наблюдений мало, и они отобраны по доступности документов.", hypotheses=list(H.values()), observations=[dict(id=f"O{i:02d}", text=t, sources=s.split(), supports=a.split(), contradicts=b.split()) for i, (t, s, a, b) in enumerate(FN.OBS, 1)])
def summary(Q, A, X, F):
    f = [r for r in A if r["first_holder_kind"]]; k = Counter(r["first_holder_kind"] for r in f); l = Counter(r["first_holder_later_in_ranking"] for r in f); e = [r for r in f if r["first_holder_kept"] in ("да", "нет", "частично")]
    v = V("privatisation_events"); obj = sorted({r["object"] for r in v}); own = {V7[o] for o in obj if o in V7}; old = Q[:len(C)]
    priced = sorted({c["asset"] for c in Q if c["price_usd_m"]}); pr7 = {V7[r["object"]] for r in v if r["object"] in V7 and r.get("price_usd_m")}
    mm = [r for r in A if any(c["mechanism"] in (MAN, CON) and c["seller"] == G for c in Q if c["asset"] == r["id"])]
    return dict(assets=len(A), claims=len(Q), first_pass_claims=len(old), sources=len(SRC), conflicts=len(X), conflicts_by_status=dict(Counter(x["status"] for x in X)), claims_undated=sum(c["event_date"] is None for c in Q), claims_by_reading=dict(Counter(c["read_as"] for c in Q)), first_pass_check=dict(Counter(c["check"] for c in old)), assets_two_independent=sum(r["independent_sources"] >= 2 for r in A),
        first_holder_assets=len(f), first_holder_kind=dict(k), first_holder_later_in_ranking=dict(l), kept=dict(Counter(r["first_holder_kept"] for r in e)), kept_known=len(e), later_in_ranking=sum(bool(r["later_owner_in_ranking"]) for r in A), later_not_first=sum(bool(r["later_owner_in_ranking"]) and r["first_holder_later_in_ranking"] != "да" for r in A),
        started_with_management=len(mm), manager_became_buyer=sorted(r["id"] for r in mm if any(c["mechanism"] in (STK, CTL) and c["buyer"].split(",")[0].split(":")[0] == m["buyer"].split(",")[0].split(":")[0] for m in Q if m["asset"] == r["id"] and m["mechanism"] in (MAN, CON) for c in Q if c["asset"] == r["id"] and c["check"] != FN.NOT)),
        flows=len(F), flows_with_amount=sum(f["amount"] is not None for f in F), flows_by_kind=dict(Counter(f["kind"] for f in F)), flows_by_mechanism=dict(Counter(f["mechanism"] for f in F)), banks=len(FN.BANKS),
        priced_assets=priced, v7_objects=len(obj), v7_overlap=len(own), new_assets=sorted(set(ASSETS)-own), v7_not_covered=[o for o in obj if o not in V7], priced_new_to_v7=sorted(set(priced)-pr7))
def bank3(Q):
    sh = [dict(bank=b, date=d, holder=h, share=v, form=f, category=B3.CATEGORY[f], source=s, evidence=B3.CLS(s), note=n or None) for b, d, h, v, f, s, n in B3.SH]
    cf = [dict(id=i, lender=a, borrower=b, amount=m, currency=c, event_date=d, purpose=p, collateral=z or None, asset=s, repayment=r or None, money_type=t, source=src, evidence=B3.CLS(src), evidence_note=e or None) for i, a, b, m, c, d, p, z, s, r, t, src, e in B3.CF]
    col = [dict(id=i, asset=a, holder=h, form=f, category=B3.CATEGORY[f], what=w, date=d, fate=r or None, source=s, evidence=B3.CLS(s)) for i, a, h, f, w, d, r, s in B3.COLL]
    ch = [dict(id=i, actor=a, steps=[dict(when=w, what=t, money=m, source=s, evidence=B3.CLS(s)) for w, t, m, s in st], conclusion=c) for i, a, st, c in B3.CHAINS]
    forms = [B3.DIR, B3.NOM, B3.TRU, B3.PLG, B3.VOT, B3.REL, B3.FOR, B3.UNC, B3.BEN]
    nodes = sorted({x["holder"] for x in col} | {x["asset"] for x in col} | {x["lender"] for x in cf} | {x["borrower"] for x in cf})
    net = dict(note="Формы контроля не приравниваются друг к другу. Суммы — только задокументированные.", control_forms=forms, edges=[dict(source=x["holder"], target=x["asset"], layer="контроль", form=x["form"], date=x["date"], doc=x["source"]) for x in col] + [dict(source=x["lender"], target=x["borrower"], layer="деньги", form=x["money_type"], amount=x["amount"], currency=x["currency"], date=x["event_date"], doc=x["source"]) for x in cf] + [dict(source=x["holder"], target=x["bank"], layer="акционер", form=x["form"], share=x["share"], date=x["date"], doc=x["source"]) for x in sh], nodes=nodes)
    bta = [dict(date=d, item=i, value=v, unit=u, kind=k, source=s) for d, i, v, u, k, s in B3.BAL_BTA]
    hal = [dict(date=d, item=i, value=v, unit=u, kind=k, source=s) for d, i, v, u, k, s in B3.BAL_HAL] + [dict(date=d, item="кредиты связанным сторонам", value=v/1000, unit="млрд ₸", kind="факт: " + n, source=s) for d, v, s, n in B3.RPL] + [dict(date=d, item="средства связанных сторон в банке", value=v/1000, unit="млрд ₸", kind="факт: " + n, source=s) for d, v, s, n in B3.RPD]
    return sh, cf, col, ch, net, bta, hal
def main():
    Q = claims(); SN = snapshots(); A = registry(Q, SN); X = conflicts(Q); F = flows()
    for p in D.glob("*.json"): p.unlink()
    out = (("historical_asset_registry", A), ("historical_claims", Q), ("ownership_snapshots", SN), ("source_conflicts", X), ("financing_claims", F), ("financial_flows", flow_graph(F)), ("historical_bank_registry", banks(Q, SN)),
        ("legal_entities", dict(entities=[dict(id=i, name=n, registered=r, controlled_by=c, source=s) for i, (n, r, c, s) in FN.ENT.items()], not_merged=[dict(a=a, b=b, why="похожие названия, разные лица") for a, b in FN.SAME_NAME])),
        ("careers_historical", [dict(person=p, start=a, end=b, role=r, sector=k, source=s) for p, a, b, r, k, s in FN.CAREER]), ("trans_world_dossier", [dict(date=d, statement=t, type=k, source=s) for d, t, k, s in FN.TWG]),
        ("information_asymmetry", [dict(case=a, finding=b, category=c, source=d, not_shown=e or None) for a, b, c, d, e in FN.INFO]), ("accumulation_hypotheses", hypotheses()),
        ("source_dependency", dict(sources=[dict(id=i, title=t, publisher=p, published=d, doc_class=c, read_as=r, url=u, locator=l, depends_on=sorted(roots(i)), **(dict(corrections=SOURCE_LOG[i]) if i in SOURCE_LOG else {})) for i, (t, p, d, c, r, u, l) in SRC.items()], upstream=UP, links=[dict(source=a, depends_on=b, basis=w) for a, b, w in DEP])),
        ("capital_origins_historical", [dict(who=a, finding=b, event_date=c, source=d, strength=e, missing=f) for a, b, c, d, e, f in CAP]), ("archive_gaps", dict(not_accessible=[dict(document=a, url=b or None, reason=c, expected=d, next_step=e) for a, b, c, d, e in GAPS], missing_primary=[dict(document=a, where=b, would_show=c) for a, b, c in FN.GAPS2+B3.GAPS3])), ("summary", summary(Q, A, X, F)))
    sh, cf, col, ch, net, bta, hal = bank3(Q)
    out += (("historical_bank_shareholders", sh), ("historical_credit_flows", dict(note="Займ Нацбанка $60 млн и выкуп долгов Реабилитационным банком $62 млн — одна операция: на заём выкупили плохие ссуды; не суммируются.", flows=cf, balance_turanalem=bta, balance_halyk=hal, reinvestment_chains=ch)), ("collateral_registry", col), ("bank_industry_network", net), ("evidence_grades", dict(grades=B3.WHY, sources={i: B3.CLS(i) for i in SRC})))
    out += (("halyk_state_relations", HS.output(SRC)), ("capital_flow_graph", HS.capital_flow_graph()), ("counterfactuals", HS.counterfactuals()),
        ("bank_mechanism_matrix", dict(mechanisms=HS.MECH, banks=[dict(bank=b, cells=dict(zip(HS.MECH, v))) for b, v in HS.MATRIX.items()], verdict=HS.VERDICT)),
        ("foreign_source_families", FS.output(SRC)), ("halyk_ownership_graph", HG.output()), ("coupon_privatization", CP.output()), ("almex_origin_map", OR.output()), ("aviso_hypothesis", AV.output(Q, sh)), ("deval_hypothesis", DV.output()), ("mgmt_rotation", MG.output()), ("sugar_case", SG.output()), ("metal_rr", MT.output()), ("restruct_hypothesis", RS.output()), ("dormant_hypotheses", DM.output()),
        ("hypothesis_register", [dict(id=h[0], text=h[1], status=h[2], module="origins") for h in OR.HYP] + [dict(id=h[0], text=h[1], status=RSN.COUPON_STATUS.get(h[0], "см. купонный слой"), module="coupon") for h in CP.HYP]
            + [dict(id=x["id"], text=x["text"], status=x.get("status", "открыта"), module=m) for m, x in (("aviso", AV.HYP), ("deval", DV.HYP), ("mgmt", MG.HYP), ("sugar", SG.HYP), ("restruct", RS.HYP))] + [dict(id=x["id"], text=x["text"], status=x["status"], module="dormant") for x in DM.HYPOTHESES]),
        ("eurasian_bank_track", dict(steps=[dict(date=d, what=w, source=s, claim_type=t) for d, w, s, t in HS.EUB_TRACK], offshore_holders=[dict(name=n, jurisdiction=j, status=st) for n, j, st in HS.OFFSHORE], world_bank_table_date=None)))
    reg = RSN.mark_merged(dict(out)["hypothesis_register"])
    for n, d in out: save(n, d)
    for n, d in (("hypothesis_revision_matrix", RSN.matrix(reg, hypotheses()["hypotheses"])), ("hypothesis_overview", RSN.overview(reg)), ("research_queue", RSN.queue()), ("research_progress", RSN.progress()), ("source_use_tables", RSN.tables()), ("unverified_leads", RSN.leads()), ("wikileaks_evidence", WL.data(dict(out)["historical_claims"], reg)), ("selective_enforcement", EF.data(dict(out)["historical_claims"], reg)), ("strategic_target", SG93.data(dict(out)["historical_claims"], reg, dict(out)["source_dependency"]["sources"])), ("joint_share", JS94.data(dict(out)["historical_claims"], reg)), ("network", NW95.data(dict(out)["historical_claims"], reg, dict(out)["source_dependency"]["sources"])), ("alliance_components", AL.data(dict(out)["historical_claims"], reg, dict(out)["source_dependency"]["sources"]))): save(n, d)
    return summary(Q, A, X, F)
if __name__ == "__main__": print(json.dumps(main(), ensure_ascii=False, indent=1))
