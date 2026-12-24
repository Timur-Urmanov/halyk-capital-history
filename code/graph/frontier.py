"""Фронтир исследования: по каждому субъекту графа — насколько он изучен, насколько важен и чего о нём не хватает.

Чистые функции: данные приходят аргументами, файлы читает только load(), пишет только main().
Место в списке = значимость × (1 − изученность). Число связей само по себе место не поднимает.
Поправки на контур Народного банка нет: рядом даны список без поправки и список с квотой: из одного контура не больше k направлений.
Запуск: python3 -I frontier.py КОРЕНЬ_РЕПОЗИТОРИЯ ПАПКА_ВЫХОДА [screen.json]
"""
import collections, json, math, pathlib, re, sys

WEAK = {"address", "coincidence", "suspected"}                         # не свидетельство отношения
OWN = {"own", "beneficial", "control", "found", "acquire"}             # «кто показан владельцем»; номинальный держатель сюда не входит
HOLD = {"own", "beneficial", "acquire"}
DEAL = {"sale", "acquire", "privatization", "issue"}
MONEY = {"loan", "deposit", "payment", "invest", "issue", "sale", "privatization"}
ECON = OWN | MONEY | {"nominee", "pledge", "guarantee", "jv", "succession"}
PEOPLE = {"person", "family"}; STATE = {"state", "foreign_state", "ifi"}
FIRMS = {"company", "foreign_company", "bank", "holding", "fund", "asset", "association"}
NOT_DIRECTION = STATE | {"school"}                                      # не направления: органы, международные банки, школы
VAGUE = {None, "", "прочее", "инвестиции", "государство"}               # не отрасль
RATE = {1994: 35.5, 1995: 61.0, 1996: 67.3, 1997: 75.4, 1998: 78.3, 1999: 119.5, 2000: 142.1, 2001: 146.7, 2002: 153.3, 2003: 149.6, 2004: 136.0, 2005: 132.9, 2006: 126.1, 2007: 122.6, 2008: 120.3, 2009: 147.5, 2010: 147.4, 2011: 146.6, 2012: 149.1, 2013: 152.1, 2014: 179.2}
STUDY = {"breadth": .20, "primary": .10, "owner": .20, "before": .15, "money": .15, "sides": .10, "history": .10}
IMPORTANCE = {"assets": .30, "amount": .20, "early": .20, "sectors": .15, "turnover": .15}
WORDS = {"assets": "крупные активы", "amount": "сумма сделок", "early": "ранние годы", "sectors": "несколько отраслей", "turnover": "смены владельца"}

def year(s): return int(s[:4]) if s and s[:4].isdigit() else None
def month(s): return None if year(s) is None else year(s) * 12 + (int(s[5:7]) - 1 if len(s) >= 7 else 6)
def when(e): return e.get("transaction_date") or e.get("date_from") or ""
def years(e):
    y = e.get("shown_years")
    return set(y) if y else {year(when(e))} - {None}
def number(i): return (int(i[1:]) if i[1:].isdigit() else 0, i)
def flow(e): return (e["target_id"], e["source_id"]) if e["relation_type"] in ("sale", "privatization", "issue") else (e["source_id"], e["target_id"])
def usd(e):
    """Сумма в млн долларов; общая сумма нескольких участников берётся как размер сделки, а не как чья-то часть."""
    a, c = (e["amount"], e.get("currency")) if e.get("amount") is not None else (e.get("group_amount"), e.get("group_currency"))
    if a is None or not c: return None
    k = 1 if "млн" in c else 1e-6; y = year(when(e))
    if c.startswith("USD"): return a * k
    if c.startswith("KZT") and y in RATE: return a * k / (138.2 if when(e)[:7] == "1999-12" else RATE[y])
    return None

def source_index(rows):
    """Источник → (первоисточник, первичный ли). Зависимые источники и один адрес — одно свидетельство."""
    by = {r["id"]: r for r in rows}; out = {}
    for i in by:
        s, seen = i, set()
        while s in by and by[s].get("depends_on") and s not in seen: seen.add(s); d = by[s]["depends_on"][0]; s = d["on"] if isinstance(d, dict) else d
        out[i] = ((by.get(s, {}).get("url") or "").split("#")[0] or s, by[i].get("doc_class") == "первичный документ")
    return out

def contours(nodes, edges, clusters):
    """Группы Leiden; остальные узлы присоединяются по экономическим связям, затем по прочим.
    Экономическая компонента из трёх и более узлов вне групп остаётся отдельным контуром, даже если с центром её связывают только должности."""
    of = {m: c["id"] for c in clusters for m in c["members"] if m in nodes}; name = {c["id"]: c.get("name") or c["id"] for c in clusters}
    def parts(es, keep):
        p = {n: n for n in keep}
        def f(x):
            while p[x] != x: p[x] = p[p[x]]; x = p[x]
            return x
        for e in es:
            a, b = e["source_id"], e["target_id"]
            if a in p and b in p: a, b = sorted((f(a), f(b))); p[b] = a
        out = collections.defaultdict(list)
        for n in sorted(keep): out[f(n)].append(n)
        return out
    econ = [e for e in edges if e["relation_type"] in ECON]; rest = [e for e in edges if e["relation_type"] not in {"address", "coincidence"}]; attached = {}
    for r, m in parts(econ, set(nodes)).items():
        if len(m) >= 3 and not any(x in of for x in m):
            for x in m: of[x] = "S:" + r
    for es, how in ((econ, "по экономической связи"), (rest, "по должности, родству или иной неэкономической связи")):
        while True:
            vote = collections.defaultdict(collections.Counter)
            for e in es:
                for a, b in ((e["source_id"], e["target_id"]), (e["target_id"], e["source_id"])):
                    if a not in of and b in of: vote[a][of[b]] += 1
            if not vote: break
            for a in sorted(vote): of[a] = min(vote[a], key=lambda k: (-vote[a][k], k)); attached[a] = how
    for r, m in parts(rest, set(nodes) - set(of)).items():
        for x in m: of[x] = "S:" + r
    for i in sorted({c for c in of.values() if c not in name}): name[i] = " · ".join(nodes[x]["label"] for x in sorted(x for x in of if of[x] == i)[:3])
    return of, name, attached

def deals(edges):
    """Связи одной сделки собираются вместе по общему событию и году."""
    p = {}
    def f(x):
        while p.setdefault(x, x) != x: x = p[x]
        return x
    es = [e for e in edges if e["relation_type"] in DEAL]
    for e in es:
        buyer = e["source_id"] if e["relation_type"] == "acquire" else e["target_id"]   # один текст может описывать несколько разных торгов: там связи сводятся только по одному покупателю
        ev = [("ev", k, year(when(e)), buyer if k.startswith("text:") else "") for k in e.get("event_ids") or []] or [("id", e["id"], None, "")]
        for k in ev: a, b = sorted((f(("e", e["id"])), f(k)), key=str); p[b] = a
    g = collections.defaultdict(list)
    for e in es: g[f(("e", e["id"]))].append(e)
    out = []
    for xs in g.values():
        d = dict(buyers=set(), sellers=set(), objects=set(), claims=set(), edges=sorted(e["id"] for e in xs), tier=min(e["tier"] for e in xs), date=min((when(e) for e in xs if when(e)), key=lambda s: (-len(s), s), default=""), roots=set(), pct=max((e["ownership_pct"] for e in xs if e.get("ownership_pct") is not None), default=None))
        for e in xs:
            s, t, r = e["source_id"], e["target_id"], e["relation_type"]
            if r == "acquire": d["buyers"].add(s); d["objects"].add(t)
            elif r == "issue": d["sellers"].add(s); d["objects"].add(s); d["buyers"].add(t)
            else: d["sellers"].add(s); d["buyers"].add(t)
            d["claims"] |= set(e.get("claim_ids") or []); d["roots"] |= set(e.get("evidence_ids") or [])
        d["sellers"] -= d["buyers"]; m = [u for u in map(usd, xs) if u]; d["usd"] = max(m, default=None); d["priced"] = any(e.get("amount") is not None or e.get("group_amount") is not None for e in xs); out.append(d)
    return sorted(out, key=lambda d: (d["date"], d["edges"]))

def owners(n, up, nodes, depth=6):
    """Ближайшие показанные владельцы: человек, семья, государство. Дальше первого шага — только доли от 10% или без указанной доли."""
    seen, layer, out = {n}, [(n, None)], []
    for step in range(1, depth + 1):
        nxt = []
        for x, common in layer:
            for e in up.get(x, ()):
                s = e["source_id"]; p = e.get("ownership_pct"); y = years(e) if common is None else years(e) & common   # цепочка показана только на годы, общие для всех её звеньев
                if step > 1 and p is not None and p < 10: continue
                if nodes[s]["type"] in PEOPLE | {"state", "foreign_state"}: out.append(dict(id=s, name=nodes[s]["label"], kind="государство" if nodes[s]["type"] in STATE else "человек", step=step, years=sorted(y), pct=p))
                if s not in seen: seen.add(s); nxt.append((s, y))
        if any(o["kind"] == "человек" for o in out): break
        layer = nxt
    return out

def stem(n):
    l = n["label"]
    if n["type"] == "person":
        w = max(re.split(r"[\s.]+", l), key=len); return w[:-1].lower() if len(w) >= 6 else l.lower()
    q = re.findall(r"«([^«»]{4,})", l); l = q[-1] if q else re.sub(r"\s*\(.*", "", l); l = re.sub(r"^(ТОО|ОАО|ЗАО|АО|АК|НАК|НК|СП|ПК|Банк|ИПФ)\s+", "", l); return l.lower().split(",")[0] if len(l) >= 5 else n["label"].lower()

def documents(n, prof):
    """Какие первичные документы вероятны — по типу, отрасли, стране и времени."""
    t, s, c, early = n["type"], n.get("sector"), n.get("country"), (prof["years"] or [9999])[0] < 2000; d = []
    if t in PEOPLE: d += ["учредительные документы и реестры акционеров фирм, названных в записях", "постановления о назначениях и отставках (база «Әділет»)", "раскрытия эмитентов KASE о членах совета директоров с биографиями"]
    if t == "foreign_company" or (c and c != "KZ"):
        d.append({"NL": "выписка и годовые счета Торговой палаты Нидерландов", "GB": "реестр компаний Великобритании: годовые отчёты и списки участников", "US": "отчёты в SEC EDGAR", "CA": "отчёты SEDAR за 1996–2005 годы", "RU": "ЕГРЮЛ и раскрытия российского эмитента", "KR": "отчётность в DART (Корея)", "ID": "отчёты Индонезийской биржи", "TR": "раскрытия Стамбульской биржи", "CH": "торговый реестр кантона", "VG": "решения судов БВО и Лондона: сам реестр владельцев закрыт", "LU": "торговый реестр Люксембурга", "AT": "реестр фирм Австрии", "CY": "реестр компаний Кипра", "DE": "торговый реестр Германии"}.get(c, "реестр компаний страны регистрации"))
    if s == "банк" or t == "bank": d += ["отчётность банка со списком акционеров от 5% (KASE)", "постановления Национального банка о лицензиях и крупных участниках", "проспекты выпусков акций 1994–2005 годов"]
    if s == "металлы и добыча": d += ["проспект эмиссии и список аффилированных лиц (KASE)", "договор управления и постановление о продаже госпакета", "обзоры USGS по Казахстану за 1994–2000 годы"]
    if s == "нефть и газ": d += ["контракт на недропользование и постановление о его утверждении", "годовые отчёты иностранного партнёра", "проспект облигаций"]
    if s == "связь": d += ["лицензии и постановления о долях «Казахтелекома»", "отчётность «Казахтелекома» о связанных сторонах", "решения арбитражей по операторам связи"]
    if s == "энергетика": d += ["договор о продаже станции или концессии 1996–1997 годов", "отчёты AES, Access Industries и других инвесторов"]
    if s in ("пищевая", "торговля"): d += ["постановления о закупках, госзаказе и кредитах под гарантии 1992–1996 годов", "реестр внешнеторговых фирм со спецразрешениями"]
    if s == "страхование и пенсии": d += ["отчётность страховщика или пенсионного фонда со списком акционеров", "решения регулятора о крупных участниках"]
    if s == "строительство": d += ["реестр госзакупок и договоры", "отчётность эмитента облигаций"]
    if early and t in FIRMS and c in (None, "KZ"): d.append("дело о приватизации или учреждении: Комитет госимущества, Национальный архив")
    if t == "association": d.append("устав и решения съездов; дело о разделе имущества")
    if not d: d.append("справка о регистрации с перечнем учредителей (Министерство юстиции)")
    return list(dict.fromkeys(d))[:5]

def profiles(nodes, edges, sources, claims, searches, registry, ds, register=(), state_owned=()):
    inc = collections.defaultdict(list); up = collections.defaultdict(list); inflow = collections.defaultdict(list); buys = collections.defaultdict(list); part = collections.defaultdict(list)
    for e in edges:
        for v in {e["source_id"], e["target_id"]}: inc[v].append(e)
        if e["relation_type"] in OWN: up[e["target_id"]].append(e)
        if e["relation_type"] in MONEY and e.get("cash", True): inflow[flow(e)[1]].append(e)
    for i, d in enumerate(ds):   # продавец доли был владельцем до сделки; при новом выпуске акций продавец — сама фирма, это не владение
        for o in d["objects"] - d["sellers"]:
            for s in sorted(d["sellers"]): up[o].append(dict(source_id=s, target_id=o, relation_type="own", ownership_pct=None, shown_years=[year(d["date"])] if year(d["date"]) else [], transaction_date="", date_from=""))
        for v in d["buyers"]: buys[v].append(i)
        for v in d["buyers"] | d["sellers"] | d["objects"]: part[v].append(i)
    big = {i for i, n in nodes.items() if ({n["name"], n["label"]} | set(n.get("original_names") or [])) & registry}
    big |= {o for d in ds if (d["usd"] or 0) >= 10 for o in d["objects"]}; big = {i for i in big if nodes[i]["type"] in FIRMS}
    log = [((s.get("query") or "") + " " + (s.get("reason") or "")).lower() for s in searches]; reg = [(h["id"], (h.get("text") or "").lower(), bool(re.search("открыт|ограничен|ослаблен|частично|не доказан", (h.get("status") or "")[:90])), h.get("merged_into")) for h in register]
    out = {}; thin = {}
    for v in nodes:
        hard = [e for e in inc[v] if e["relation_type"] not in WEAK]; roots = {sources.get(s, (s, False))[0] for e in hard for s in e["evidence_ids"]}
        nb = {(e["target_id"] if e["source_id"] == v else e["source_id"]) for e in hard}; thin[v] = nodes[v]["type"] == "unknown_party" or (nodes[v]["type"] not in STATE and len(nb) <= 2 and len(roots) <= 2)
    for v, n in nodes.items():
        hard = [e for e in inc[v] if e["relation_type"] not in WEAK]; t = n["type"]; src = {s for e in hard for s in e["evidence_ids"]}; cl = {c for e in hard for c in e.get("claim_ids") or []}
        roots = {sources.get(s, (s, False))[0] for s in src}; prim = {sources.get(s, (s, False))[0] for s in src if sources.get(s, (s, False))[1]}
        ys = sorted({y for e in hard for y in years(e)}); nb = {(e["target_id"] if e["source_id"] == v else e["source_id"]) for e in hard}
        own = owners(v, up, nodes) if t in FIRMS | {"group"} else []; own += [dict(id="state_kz", name="Государство (госкомпания)", kind="государство", step=1, years=[], pct=None)] if v in state_owned else []; person = [o for o in own if o["kind"] == "человек"]; dated = [y for o in own for y in o["years"]]
        span = ys[-1] - ys[0] + 1 if ys else 0; cover = {y for e in up.get(v, ()) for y in years(e)}; hist = round(len(cover) / span, 3) if span and t in FIRMS else None
        mine = [ds[i] for i in buys[v]]; first = min((year(d["date"]) for d in mine if year(d["date"])), default=None)
        before = None if first is None else any(y < first for e in hard if e["relation_type"] not in DEAL for y in years(e))
        paid = []
        for d in mine:
            m = month(d["date"])
            if m is None: continue
            got = [e for e in inflow[v] if e["id"] not in d["edges"] and month(when(e)) is not None and 0 <= m - month(when(e)) <= 36]; paid.append(bool(got))
        one = []
        for i in part[v]:
            d = ds[i]
            if v in d["objects"] and v not in d["buyers"] | d["sellers"]: continue
            other = (d["sellers"] if v in d["buyers"] else d["buyers"]) - {v}
            if not other or all(thin[x] for x in other): one.append(i)
        sides = [i for i in part[v] if v in ds[i]["buyers"] | ds[i]["sellers"]]
        middle = sorted(x for x in nb if (nodes[x]["type"] == "unknown_party") or (nodes[x]["type"] in FIRMS and not owners(x, up, nodes, 3) and any(e["source_id"] == x and e["relation_type"] in ECON for e in inc[x]) and any(e["target_id"] == x and e["relation_type"] in ECON for e in inc[x])))
        dangling = sorted({(e["target_id"] if e["source_id"] == v else e["source_id"]) for e in hard if e["tier"] == "A" and thin[e["target_id"] if e["source_id"] == v else e["source_id"]]})
        # значимость: ничего из этого не зависит от числа связей как такового
        held = {e["target_id"] for e in hard if e["source_id"] == v and e["relation_type"] in OWN and (e.get("ownership_pct") is None or e["ownership_pct"] >= 5)} | {o for i in sides for o in ds[i]["objects"]}
        hb = sorted((held | {v}) & big); amt = max([ds[i]["usd"] or 0 for i in part[v]] + [(usd(e) or 0) / 2 for e in hard if e["relation_type"] in ("loan", "invest", "payment", "deposit")], default=0)
        econ_y = [y for e in hard if e["relation_type"] in ECON | {"manage"} for y in years(e) if y >= 1985]; y0 = min(econ_y, default=None)
        sec = sorted({nodes[x].get("sector") for x in held | {v} if nodes[x]["type"] in FIRMS} - VAGUE); turn = len({year(ds[i]["date"]) for i in part[v]} - {None})
        imp = {"assets": 1 - math.exp(-len(hb) / 2), "amount": min(1, math.log10(1 + amt) / math.log10(1001)), "early": 0 if y0 is None or y0 >= 2000 else min(1, (2000 - y0) / 7), "sectors": min(1, max(0, len(sec) - 1) / 3), "turnover": min(1, turn / 4)}
        # изученность: только применимые части, веса пересчитываются
        st = {"breadth": 1 - math.exp(-len(roots) / 4), "primary": len(prim) / len(roots) * min(1, len(roots) / 3) if roots else 0}
        if t in FIRMS: st["owner"] = (1 if any(o["step"] == 1 for o in person) else .7) * (1 if any(o["years"] for o in person) else .7) if person else .4 if own else 0; st["history"] = min(1, hist or 0)
        if t in PEOPLE | {"group"} or first is not None: st["before"] = 0 if first is None and not (y0 and y0 < 2000) else 1 if before else .5 if first is None else 0
        if paid: st["money"] = sum(paid) / len(paid)
        elif t in PEOPLE | {"holding", "group"}: st["money"] = 0
        if sides: st["sides"] = 1 - len(one) / len(sides)
        w = sum(STUDY[k] for k in st); study = sum(STUDY[k] * x for k, x in st.items()) / w; importance = sum(IMPORTANCE[k] * x for k, x in imp.items()); s = stem(n); looked = [i for i, q in enumerate(log) if s in q]; common = len(looked) > 40   # слово вроде «Казахстан»: счёт поисков и гипотез по нему ничего не значит
        out[v] = dict(links=len(nb), claims=sorted(cl, key=number), sources=len(roots), primary_share=round(len(prim) / len(roots), 3) if roots else None, years=[ys[0], ys[-1]] if ys else [], owner=[dict(name=o["name"], kind=o["kind"], step=o["step"], last=o["years"][-1] if o["years"] else None) for o in sorted(own, key=lambda o: (o["kind"] != "человек", o["step"], o["name"]))[:4]], owner_year=max(dated, default=None), ownership_history=hist, first_deal=first, known_before=before, deals=len(sides), deals_with_money_nearby=sum(paid), deals_dated=len(paid), one_sided=one, unknown_middle=middle, dangling=dangling, big=hb, amount=round(amt, 1), first_year=y0, sectors=sec, turnover=turn,
                      searches=None if common else len(looked), hypotheses=sorted({h for e in hard for h in e.get("hypothesis_id") or []} | {i for i, x, o, m in reg if o and not m and not common and len(s) >= 6 and s in x}), study_parts={k: round(x, 3) for k, x in st.items()}, importance_parts={k: round(x, 3) for k, x in imp.items()}, study=round(study, 4), importance=round(importance, 4), value=round(importance * (1 - study), 4))
    return out, thin

def gaps(n, p, nodes):
    t, u = n["type"], []
    if t == "unknown_party": u.append("имя: в источнике сторона не названа")
    if t in FIRMS:
        if not p["owner"]: u.append("кто владел фирмой: ни один человек и ни одно государство владельцем не показаны" if t != "foreign_company" else "конечный владелец иностранной фирмы не назван")
        elif all(o["kind"] == "государство" for o in p["owner"]): u.append("частные владельцы: показано только государство")
        elif p["owner_year"] is None: u.append("на какую дату показан владелец")
        if p["owner"] and p["ownership_history"] is not None and p["ownership_history"] < .5: u.append(f"владельцы за большую часть лет: показаны на {round(100 * p['ownership_history'])}% лет наблюдения")
    if p["first_deal"] and not p["known_before"]: u.append(f"чем занимался до первой показанной покупки ({p['first_deal']} год)")
    if t in PEOPLE and not p["first_deal"]: u.append("как получены первые активы: покупок в записях нет")
    if p["deals_dated"] and p["deals_with_money_nearby"] < p["deals_dated"]: u.append(f"чем заплачено: у {p['deals_dated'] - p['deals_with_money_nearby']} из {p['deals_dated']} покупок рядом не видно поступлений денег")
    if p["one_sided"]: u.append(f"вторая сторона сделок: в {len(p['one_sided'])} из {p['deals']} она не названа или почти не изучена")
    if p["unknown_middle"]: u.append("кто стоит за соседними фирмами: " + ", ".join(nodes[x]["label"] for x in p["unknown_middle"][:4]))
    if p["dangling"]: u.append("что стало с документально показанными связями: " + ", ".join(nodes[x]["label"] for x in p["dangling"][:4]))
    if p["first_year"] is None: u.append("даты: ни одна экономическая связь не датирована")
    elif p["first_year"] >= 2000 and t != "unknown_party": u.append(f"что было до {p['first_year']} года")
    return u

def why(p, nodes):
    q = []
    if p["big"]: q.append("крупные активы: " + ", ".join(nodes[x]["label"] for x in p["big"][:4]))
    if p["amount"] >= 1: q.append(f"крупнейшая сумма ≈${p['amount']:.0f} млн")
    if p["first_year"] and p["first_year"] < 2000: q.append(f"виден с {p['first_year']} года")
    if len(p["sectors"]) > 1: q.append("отрасли: " + ", ".join(p["sectors"]))
    if p["turnover"] > 1: q.append(f"сделки в {p['turnover']} разных годах")
    return "; ".join(q)

def quota(rows, k):
    """Порядок тот же, но из одной группы не больше k направлений, а из отдельной малой компоненты — не больше одного."""
    n = collections.Counter(); out = []
    for r in rows:
        if n[r["contour"]] < (1 if r["contour"].startswith("S:") else k): n[r["contour"]] += 1; out.append(r)
    return out

def bias(of, name, nodes, edges, sources, ds, prof, register):
    """Таблица смещения: сколько и чего прочитано о каждом контуре."""
    open_h = {h["id"] for h in register if re.search("открыт", (h.get("status") or "")[:90]) and not h.get("merged_into")}; E = collections.defaultdict(list); D = collections.defaultdict(list)
    for e in edges:
        if e["relation_type"] not in WEAK:
            for c in {of[e["source_id"]], of[e["target_id"]]}: E[c].append(e)
    for d in ds:
        for c in {of[v] for v in d["buyers"] | d["sellers"] | d["objects"]}: D[c].append(d)
    inflow = collections.defaultdict(list)
    for e in edges:
        if e["relation_type"] in MONEY and e.get("cash", True) and month(when(e)) is not None: inflow[flow(e)[1]].append(e)
    def near(d): m = month(d["date"]); return m is not None and any(0 <= m - month(when(e)) <= 36 and e["id"] not in d["edges"] for b in d["buyers"] for e in inflow[b])
    out = []; members = collections.defaultdict(list)
    for v in sorted(of): members[of[v]].append(v)
    for c in sorted(members):
        es, xs = E[c], D[c]; roots = {}
        for e in es:
            for s in e["evidence_ids"]: r, p = sources.get(s, (s, False)); roots[r] = roots.get(r, False) or p
        ys = [y for e in es for y in years(e)]; h = [prof[v]["ownership_history"] for v in members[c] if prof[v]["ownership_history"] is not None]; share = lambda f: round(sum(map(bool, map(f, xs))) / len(xs), 3) if xs else None
        out.append(dict(contour=c, name=name[c], subjects=len(members[c]), documents=len(roots), primary=sum(roots.values()), secondary=len(roots) - sum(roots.values()), years=[min(ys), max(ys)] if ys else [], confirmed_relations=sum(e["tier"] in "AB" for e in es), unconfirmed_relations=sum(e["tier"] not in "AB" for e in es), open_hypotheses=len({h for v in members[c] for h in prof[v]["hypotheses"]} & open_h), deals=len(xs), deals_with_price=share(lambda d: d["priced"]), deals_with_money_nearby=share(near), ownership_history=round(sum(h) / len(h), 3) if h else None, firms=len(h), firms_without_owner=sum(nodes[v]["type"] in FIRMS and not prof[v]["owner"] for v in members[c])))
    return sorted(out, key=lambda r: (-r["subjects"], r["contour"]))

def frontier(nodes, edges, clusters=(), claims=(), searches=(), sources=(), registry=(), register=(), screen=None, k=4, state_owned=()):
    """Главная функция: списки направлений, таблица смещения, односторонние сделки, фирмы без владельцев."""
    nodes = {n["id"]: n for n in nodes} if not isinstance(nodes, dict) else nodes; edges = sorted((e for e in edges if e["source_id"] in nodes and e["target_id"] in nodes), key=lambda e: e["id"]); sources = source_index(sources); screen = screen or {}; ds = deals(edges); text = {c["id"]: c for c in claims}
    of, name, attached = contours(nodes, edges, clusters); prof, thin = profiles(nodes, edges, sources, claims, searches, set(registry), ds, register, set(state_owned)); rows = []; inc = collections.defaultdict(set)
    for e in edges:
        if e["tier"] in "AB" and e["relation_type"] not in WEAK:
            for v in (e["source_id"], e["target_id"]): inc[v] |= set(e.get("claim_ids") or [])
    for v in sorted(nodes):
        n, p = nodes[v], prof[v]
        if n["type"] in NOT_DIRECTION: continue
        cl = sorted(inc[v], key=number); bad = screen.get(v); u = gaps(n, p, nodes)
        rows.append(dict(node=v, label=n["label"], type=n["type"], contour=of[v], contour_name=name[of[v]], confirmed=cl, confirmed_read_in_original=sum(text.get(c, {}).get("read_as") == "текст оригинала" for c in cl), study=p["study"], unknown=u, importance=p["importance"], importance_why=why(p, nodes), docs=documents(n, p), value=p["value"], hypotheses=p["hypotheses"][:12],
                         status=bad if bad else "закрыто: явных пробелов нет" if not u else f"открыто; искали {p['searches']} раз" if p["searches"] else "открыто; прошлые поиски не посчитаны: имя слишком общее" if p["searches"] is None else "открыто; в журнале поисков имени нет", profile={k: x for k, x in p.items() if k not in ("claims", "study", "importance", "value", "hypotheses", "one_sided")}))
    rows.sort(key=lambda r: (-r["value"], r["node"])); alive = [r for r in rows if r["status"].startswith("открыто")]; q = quota(alive, k)
    for i, r in enumerate(rows): r["rank_all"] = i + 1
    for i, r in enumerate(alive): r["rank"] = i + 1
    for i, r in enumerate(q): r["rank_quota"] = i + 1
    act = lambda v: thin[v]; sided = []
    def named_elsewhere(d, side, other):
        """Неназванная сторона может быть названа в соседней записи о той же покупке: тот же второй участник, тот же объект, разница не больше года."""
        y = year(d["date"]); return any(x is not d and x[side] and x[other] & d[other] and (x["objects"] & d["objects"] or not x["objects"] or not d["objects"]) and y and year(x["date"]) and abs(y - year(x["date"])) <= 1 for x in ds)
    for d in ds:
        s, b = d["sellers"], d["buyers"]; ks, kb = bool(s) and not all(map(act, s)), bool(b) and not all(map(act, b))
        if ks == kb or (not s and named_elsewhere(d, "sellers", "buyers")) or (not b and named_elsewhere(d, "buyers", "sellers")): continue
        who = b if kb else s; pr = max((prof[v]["importance"] for v in d["objects"] | who), default=0); size = min(1, math.log10(1 + (d["usd"] or 0)) / 3); e = year(d["date"]); early = 0 if not e or e >= 2005 else min(1, (2005 - e) / 10); stake = (d["pct"] or 0) / 100; big = bool({x for v in d["objects"] for x in prof[v]["big"]})
        sided.append(dict(date=d["date"], objects=sorted(nodes[v]["label"] for v in d["objects"]), sellers=sorted(nodes[v]["label"] for v in s), buyers=sorted(nodes[v]["label"] for v in b), stake_pct=d["pct"], usd_m=round(d["usd"], 1) if d["usd"] else None, known_side="покупатель" if kb else "продавец", dark_side=("продавец не назван" if not s else "о продавце почти ничего нет") if kb else ("покупатель не назван" if not b else "о покупателе почти ничего нет"), contour=sorted({of[v] for v in d["objects"] | b | s}), claims=sorted(d["claims"], key=number), sources=sorted(d["roots"])[:6], tier=d["tier"], weight=round(.35 * pr + .25 * size + .15 * early + .15 * stake + .1 * big, 4), edges=d["edges"]))
    sided.sort(key=lambda x: (-x["weight"], x["date"], x["edges"])); uniq = {}
    for x in sided:   # пересказы одной сделки в разных записях — одна строка
        hit = uniq.setdefault((tuple(x["objects"]), tuple(x["buyers"]), tuple(x["sellers"]), x["date"][:4]), x)
        if hit is not x: hit["claims"] = sorted(set(hit["claims"]) | set(x["claims"]), key=number); hit["sources"] = sorted(set(hit["sources"]) | set(x["sources"]))[:6]; hit["edges"] = sorted(set(hit["edges"]) | set(x["edges"]))
    sided = list(uniq.values())
    lone = [dict(node=v, label=nodes[v]["label"], contour=of[v], importance=prof[v]["importance"], why=why(prof[v], nodes), claims=prof[v]["claims"][:12], country=nodes[v].get("country"), type=nodes[v]["type"], nominee_or_firm_holders=sorted({nodes[e["source_id"]]["label"] for e in edges if e["target_id"] == v and e["relation_type"] in OWN | {"nominee"}})[:6], status=screen.get(v, "открыто")) for v in sorted(nodes) if nodes[v]["type"] in FIRMS and not prof[v]["owner"]]
    lone.sort(key=lambda x: (-x["importance"], x["node"])); core = {of[v] for v in ("halyk", "almex", "t_kulibayev") if v in of}; tab = bias(of, name, nodes, edges, sources, ds, prof, register); top = lambda xs, m: collections.Counter(r["contour"] for r in xs[:m])
    a60, q60 = {r["node"] for r in alive[:60]}, {r["node"] for r in q[:60]}
    return dict(method=dict(value="значимость × (1 − изученность)", study=STUDY, importance=IMPORTANCE, words=WORDS, quota_per_contour=k, halyk_contours=sorted(core), note="Части, не применимые к субъекту, исключаются, веса пересчитываются. «Деньги рядом» — поступление не раньше чем за три года до покупки; это не доказательство оплаты."),
                comparison=dict(halyk_share_before_review=round(sum(r["contour"] in core for r in rows[:60]) / max(1, len(rows[:60])), 3), contours_before_review=len({r["contour"] for r in rows[:60]}), rejected_on_review=sum(r["node"] in screen for r in rows), top60_without_correction=dict(sorted(top(alive, 60).items())), top60_with_quota=dict(sorted(top(q, 60).items())), halyk_share_without_correction=round(sum(r["contour"] in core for r in alive[:60]) / max(1, len(alive[:60])), 3), halyk_share_with_quota=round(sum(r["contour"] in core for r in q[:60]) / max(1, len(q[:60])), 3), common_in_both=len(a60 & q60), only_without=[r["label"] for r in alive[:60] if r["node"] not in q60], only_with_quota=[r["label"] for r in q[:60] if r["node"] not in a60], contours_without=len(top(alive, 60)), contours_with=len(top(q, 60))),
                directions=rows, bias=tab, one_sided=sided, without_owner=lone, contours={c: dict(name=name[c], members=sum(x == c for x in of.values()), separate=c.startswith("S:")) for c in sorted(name)}, attached=dict(sorted(attached.items())))

def load(root):
    r = pathlib.Path(root) / "data"; L = lambda p: json.loads((r / p).read_text(encoding="utf-8")); src = L("history/source_dependency.json")["sources"] + [dict(id=("elite:" + s["id"]), url=s.get("url"), depends_on=None, doc_class="первичный документ" if s.get("type") == "primary" else "вторичный") for s in L("elite/sources.json")]
    return dict(nodes=L("graph/entities.json")["entities"], edges=L("graph/multigraph.json")["edges"], clusters=L("graph/clusters.json")["clusters"], claims=L("history/historical_claims.json"), searches=json.loads((pathlib.Path(root) / "code/history/state/search_log.json").read_text(encoding="utf-8")), sources=src, registry=[a["name"] for a in L("history/historical_asset_registry.json")], register=L("history/hypothesis_register.json"), state_owned=json.loads((pathlib.Path(root) / "code/graph/prereg.json").read_text(encoding="utf-8")).get("state_owned", []))

def main(root, out, screen=None):
    s = json.loads(pathlib.Path(screen).read_text(encoding="utf-8")) if screen and pathlib.Path(screen).exists() else {}
    f = frontier(**load(root), screen=s); (pathlib.Path(out) / "frontier.json").write_text(json.dumps(f, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"); return f

if __name__ == "__main__": f = main(*sys.argv[1:4]); print(json.dumps(f["comparison"], ensure_ascii=False, indent=1))
