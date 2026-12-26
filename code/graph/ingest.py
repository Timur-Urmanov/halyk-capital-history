"""Сбор рёбер из всех таблиц репозитория в один формат. Исходные таблицы только читаются.

Имена остаются как в источнике; слияние вариантов делает identity.py.
"""
import json, pathlib, re
R = pathlib.Path(__file__).resolve().parents[2] / "data"
L = lambda p: json.loads((R / p).read_text(encoding="utf-8"))
SRC = {s["id"]: s for s in L("history/source_dependency.json")["sources"]}
GRADE = {g["id"]: g["grade"] for g in L("history/evidence_grades.json")["sources"]} if isinstance(L("history/evidence_grades.json")["sources"], list) else {k: (v if isinstance(v, str) else v.get("grade") or v.get("class")) for k, v in L("history/evidence_grades.json")["sources"].items()}
CLAIMS = {c["id"]: c for c in L("history/historical_claims.json")}
ASSET = {a["id"]: a for a in L("history/historical_asset_registry.json")}
READ = {"текст оригинала": "original", "автоматическая выписка": "extract", "выдержка в поиске": "snippet"}
MOD = {"факт по документу": "fact", "решение суда": "fact", "сообщение": "reported", "утверждение стороны": "party", "расчёт": "calc", "предположение": "hypothesis"}
FORM = {"прямое владение": "own", "номинальное держание": "nominee", "контроль через связанное лицо": "control", "доверительное управление": "manage",
        "бенефициарный контроль по заявлению эмитента": "beneficial", "залог": "pledge", "право голоса": "control", "обращение взыскания": "pledge", "форма не установлена": "suspected"}   # «не установлена» — не контроль: слой не строже C
MONEY = {"заём": "loan", "принятый долг": "loan", "обязательство вложить": "invest", "фактические вложения": "invest", "взнос в капитал": "invest",
         "платёж": "payment", "размещение акций": "issue", "выкуп обязательств": "payment", "списание по суду": "payment"}
MONEY.update({"принятый долг": "guarantee"})   # новый владелец принял чужой долг: деньги не показаны
NOCASH = {"обязательство вложить", "списание по суду", "принятый долг"}
# вид каждой строки historical_credit_flows, где это не заём: разобрано по полю purpose вручную после независимой проверки
FLOW = {**dict.fromkeys("K05 K16 K17 K18 K42 K48 K59 K62".split(), "deposit"), **dict.fromkeys("K06 K10 K11 K23 K28 K29 K32 K40 K41 K47 K50 K56".split(), "invest"),
        **dict.fromkeys("K03 K08 K09 K13 K37 K43 K44 K45 K49 K51 K52 K53 K54 K55 K63 K65 K66 K58".split(), "payment")}
FLOW_NOCASH = {"K10", "K54"}   # обязательство вложить; бумаги переданы без оплаты
NOMINEE = re.compile(r"Bank of New York|Центральный депозитарий|депозитарн|номинальн", re.I)
def held(holder, rel): return "nominee" if rel == "own" and NOMINEE.search(str(holder)) else rel
def by_share(rel, x):
    """Форма «через связанное лицо» при доле меньше половины — только держание: из неё не следует, кто кем управляет."""
    return "own" if rel == "control" and x["form"] == "контроль через связанное лицо" and isinstance(x["share"], (int, float)) and x["share"] < 50 else rel
AGENCY = lambda role: "Нацбанк" if "Нацбанк" in str(role) else "Государство"

def when(s):
    """«1994–1997», «2000-11», «31.12.2003» → (начало, конец); неизвестное остаётся пустым."""
    s = str(s or "").strip()
    m = re.fullmatch(r"(\d\d)\.(\d\d)\.(\d{4})", s)
    if m: s = f"{m[3]}-{m[2]}-{m[1]}"
    d = re.findall(r"(?:19|20)\d\d(?:-\d\d(?:-\d\d)?)?", s)
    return (d[0], d[-1]) if d else ("", "")

def edge(out, table, src, dst, rel, *, a="", b="", tx="", amount=None, currency=None, pct=None, sources=(), claims=(), grade=None, read=None, modality="fact", asset=None, event=None, note="", cash=True, shown=None):
    if not src or not dst: return
    if tx and not re.fullmatch(r"\d{4}(-\d\d(-\d\d)?)?", tx):   # «2018–2019» — период без точной даты; «после 2022» и «к 2023» — дата неизвестна
        lo, hi = ("", "") if re.match(r"(после|до|к|не позже|не ранее) ", tx) else when(tx); note = f"дата в источнике: {tx}. {note or ''}"; tx = ""; a, b = lo, hi
    s = [x for x in dict.fromkeys(sources) if x]
    g = grade or min((GRADE.get(x, "D") for x in s), default="D")
    r = read or next((READ.get(SRC[x]["read_as"], "extract") for x in s if x in SRC), "extract")
    out.append(dict(table=table, src=str(src).strip(), dst=str(dst).strip(), relation=rel, date_from=a or "", date_to=b or "", transaction_date=tx or "", amount=amount, currency=currency,
                    ownership_pct=pct, evidence_ids=s, claims=[c for c in claims if c in CLAIMS], grade=g, read=r, modality=modality, asset=asset, event=event, note=str(note or "")[:400], cash=cash and not re.search(r"капитализаци|не денежн|обмен акци|обменял|без оплаты|не деньгами|бумагами дочерн", str(note or ""), re.I), shown=shown))

OBJECT = {"H174": "банк Апогей", "H009": "Kazakhmys PLC", "H228": "Kazakhmys PLC", "H310": "Kazakhmys PLC", "H269": "ENRC"}   # запись стоит у родственного актива, а куплено другое
NOT_A_PURCHASE = {"H234"}   # бумаги ушли ИЗ банка; покупки банка не было
def bank(i): return ASSET[i]["name"] if i in ASSET else i

def structured():
    out = []; E = lambda *a, **k: edge(out, *a, **k)
    # 1. граф владения Народного банка
    for x in L("history/halyk_ownership_graph.json")["edges"]:
        a, _ = when(x["date"]); E("halyk_ownership_graph", x["source"], x["target"], "privatization" if x["source"] == "Государство" else "sale", tx=a, pct=x["pct"], sources=[x["ref"]], modality="fact" if x["known"] else "calc", asset="halyk", event=f"halyk:{a}", note=x["what"])
    # 2. держатели банков и предприятий по датам
    for x in L("history/historical_bank_shareholders.json"):
        a, b = when(x["date"]); E("historical_bank_shareholders", x["holder"], bank(x["bank"]), held(x["holder"], by_share(FORM[x["form"]], x)), a=a, b=b, pct=x["share"] if isinstance(x["share"], (int, float)) else None, sources=[x["source"]], grade=x["evidence"], note=x["note"])
    for x in L("history/ownership_snapshots.json"):
        a, b = when(x["date"])
        for h in x["holders"]: E("ownership_snapshots", h["holder"], bank(x["asset"]), held(h["holder"], "own"), a=a, b=b, pct=h.get("share") if isinstance(h.get("share"), (int, float)) else None, sources=[x["source"]], note=x["note"])
    # 3. деньги и залоги
    for x in L("history/financing_claims.json"):
        a, b = when(x["event_date"]); s, d = (x["payee"], x["payer"]) if x["kind"] == "размещение акций" else (x["payer"], x["payee"])
        E("financing_claims", s, d, MONEY.get(x["kind"], "payment"), a=a, b=b, amount=x["amount"], currency=x["currency"] and x["currency"] + " млн", sources=[x["source"]], modality=MOD.get(x["claim_type"], "reported"), event=x["id"], note=f"{x['kind']}: {x['purpose'] or ''}", cash=x["kind"] not in NOCASH)
    for x in L("history/historical_credit_flows.json")["flows"]:
        a, b = when(x["event_date"]); E("historical_credit_flows", x["lender"], x["borrower"], FLOW.get(x["id"], "loan"), cash=x["id"] not in FLOW_NOCASH, a=a, b=b, amount=x["amount"], currency=x["currency"] and x["currency"] + " млн", sources=[x["source"]], grade=x["evidence"], event=x["id"], asset=x["asset"], modality="calc" if x["id"] == "K29" else "fact", note=f"{x['money_type']}: {x['purpose']}")
    for x in L("history/capital_flow_graph.json")["edges"]:
        E("capital_flow_graph", x["source"], x["target"], "deposit" if x["kind"] == "депозит" else "loan" if "кредит" in x["kind"] else "invest" if x["kind"] == "капитал" or "выпуска" in x["kind"] or "по номиналу" in x["kind"] else "payment", a=str(x["year"]), b=str(x["year"]), amount=x["amount"], currency="KZT млн", claims=x["refs"], sources=[r for r in x["refs"] if r in SRC], grade=GRADE.get(next((r for r in x["refs"] if r in SRC), ""), "D") if any(r in SRC for r in x["refs"]) else "D", modality="calc" if "расчёт" in x["kind"] or "ГИПОТЕЗА" in x["kind"] or "совпадени" in x["kind"] else "fact", asset="halyk", note=x["kind"])
    for x in L("history/collateral_registry.json"):
        a, b = when(x["date"]); f = FORM[x["form"]]; h = x["holder"]
        if f == "pledge": E("collateral_registry", "держатели акций: " + bank(x["asset"]), h, "pledge", a=a, b=b, sources=[x["source"]], grade=x["evidence"], asset=x["asset"], note=x["what"])
        else: E("collateral_registry", h, *(("Kazakhmys PLC", "own") if x["id"] == "Z13" else (bank(x["asset"]), f)), a=a, b=b, sources=[x["source"]], grade=x["evidence"], note=x["what"])
    # 4. купоны и вторая сеть банка
    for x in L("history/coupon_privatization.json")["edges"]:
        k = x["kind"]; rel = "succession" if "правопреем" in k else "privatization" if x["source"] == "Государство" else "found" if "учредитель" in k else "suspected" if "по названию" in k or "в названии" in k else "sale" if "продаж" in k else "affiliate"
        E("coupon_privatization", x["source"], x["target"], rel, sources=[x["ref"]], note=f"{k}. {x['tip']}")
    net = L("history/network.json"); nm = {n["id"]: n["name"] for n in net["nodes"]}
    T = {"владение": "own", "управление": "manage", "представительство": "professional", "предполагаемая координация": "suspected", "конечное владение": "beneficial", "общий адрес": "address", "официальная аффилированность": "affiliate", "профессиональная связь": "professional", "финансирование": "loan"}
    S = {"документ": "fact", "слова участника": "party", "утверждение стороны": "party", "предположение": "hypothesis", "косвенное": "hypothesis", "спорно": "hypothesis"}
    for x in net["edges"]: E("network", nm[x["from"]], nm[x["to"]], T[x["type"]], a=x["valid_from"], b=x["valid_to"] or x["last_seen"], sources=[x["source"]], claims=x["refs"], modality=S[x["strength"]], note=x["limits"])
    for x in L("history/wikileaks_evidence.json")["edges"]:
        t = x["type"]; rel = "loan" if t.startswith("заём") else "sale" if t.startswith(("покупка", "продажа")) else "own" if "%" in t or "совладелец" in t or "мажоритарн" in t else "manage" if "директор" in t or "председатель" in t or "представитель" in t else "invest" if "вложение" in t or "инвестор" in t else "professional"
        if rel == "sale" and t.startswith("покупка"): rel = "acquire"
        a, b = when(x["date"]); E("wikileaks_evidence", x["from"], x["to"], rel, a=a, b=b, sources=[x["source"]], grade="A" if x["class"] == "DOC" else x["class"][0], modality="fact" if x["class"] == "DOC" else "party", note=t)
    # 5. должности: только организация, названная в записи о ротации
    org = L("history/mgmt_rotation.json"); names = {**{k: v["name"] for k, v in ASSET.items()}, "state": "Государство", "rr": "СП «РР Казахстан — торговля и финансирование»"}
    for x in org["episodes"]: E("mgmt_rotation", x["person"], AGENCY(x["role"]) if x["org"] == "state" else names.get(x["org"], x["org"]), "manage", a=str(x["start"] or ""), b=str(x["end"] or ""), sources=[x["source"]], note=x["role"])
    # 6. сделки реестра: продавец → покупатель и покупатель → объект, один event на сделку
    for c in CLAIMS.values():
        if not c["is_ownership"] or not c["buyer"]: continue
        ev = "claim:" + c["id"]; kw = dict(tx=c["event_date"] or "", amount=c["price_usd_m"], currency="USD млн" if c["price_usd_m"] else None, pct=c["stake_pct"], sources=[c["source"]], claims=[c["id"]], grade=c["evidence"], modality=MOD.get(c["claim_type"], "reported"), asset=c["asset"], event=ev, note=c["note"])
        if c["id"] in NOT_A_PURCHASE: E("historical_claims", c["seller"], c["buyer"], "payment", tx=c["event_date"] or "", sources=[c["source"]], claims=[c["id"]], grade=c["evidence"], event=ev, note=c["note"], cash=False); continue
        if c["seller"]: E("historical_claims", c["seller"], c["buyer"], "privatization" if c["seller"].startswith("Государство") else "sale", **kw)
        E("historical_claims", c["buyer"], OBJECT.get(c["id"], bank(c["asset"])), "acquire", **kw)
    # 7. сеть рейтингов Forbes: отдельный массив, те же правила
    LAY = {"own": "own", "mgmt": "manage", "office": "manage", "kin": "kin", "marriage": "kin", "deal": "joint", "priv": "acquire", "aid": "aid", "procure": "aid", "group": "joint", "friend": "professional"}
    label = {n["id"]: n["label"] for n in L("elite/nodes.json")}
    for x in L("elite/edges.json"):
        rel = LAY.get(x["layer"], "coincidence"); s, d = label[x["source"]], label[x["target"]]
        if x["layer"] in ("aid", "procure"): s, d = d, s   # в исходной таблице стрелка идёт от получателя к государству
        E("elite_edges", s, d, rel, a=x["event_date"] or str(x["start"] or ""), b=str(x["end"] or x["last_confirmed"] or ""), sources=["elite:" + i for i in x["source_ids"]], grade=x["reliability"], read="original" if x["evidence_class"] == "primary" else "extract",
          modality="party" if x["evidence_class"] == "testimony" else "calc" if x["evidence_class"] == "derived" else "reported" if x["id"] == "E087" else "fact", event="elite:" + x["id"], note=x["fact"], shown=x.get("observed_years"))
    # Таблица рейтингов приписывает сделки компаний их акционерам. В графе сторона сделки — та, которую называет источник:
    # банк или публичная компания не равны своему владельцу, а связь владельца с ними показана отдельно.
    LEGAL = {("ERG / ENRC", "2013-11", "sellers"): (["Вл. Ким"], "Kazakhmys PLC"), ("ERG / ENRC", "2013-11", "buyers"): (["Ибрагимовы"], "Eurasian Resources Group B.V."), ("БТА Банк", "2014-07-04", "buyers"): (["Субханбердин"], "Казкоммерцбанк"),
             ("Казкоммерцбанк", "2017-07", "buyers"): (["Т. Кулибаев", "Д. Кулибаева"], "Halyk Bank"), ("Halyk Bank Кыргызстан", "2024-04", "sellers"): (["Т. Кулибаев", "Д. Кулибаева"], "Halyk Bank"),
             ("Tenge Bank, Узбекистан", "2025-10", "sellers"): (["Т. Кулибаев", "Д. Кулибаева"], "Halyk Bank"),
             ("КазАзот", "2021-12-10", "sellers"): (["Т. Кулибаев"], "Joint Resources"),
             ("Шубарколь Премиум", "2024-09-13", "sellers"): (["Т. Кулибаев", "Раушан Сагдиева"], ["Joint Resources", "FCI Management", "Trans Coal Investment Group"]),
             ("Шубарколь Премиум", "2024-09-13", "buyers"): (["Ибрагимовы"], "Ибрагимов Шухрат Алиджанович"),
             ("Шубарколь Премиум", "2025-11-28", "buyers"): (["Ибрагимовы"], "Astra Capital Ltd."),
             ("Меломан-Марвин", "2025", "buyers"): (["Итемгенов"], "Aqniet Group")}
    # Доля каждого продавца, если документ её называет: иначе вся доля сделки приписывается каждому.
    PART = {("КазАзот", "2021-12-10"): {"Joint Resources": 50.0, "Идрисов": 30.0, "Достыбаев": 5.0},
            # кто из трёх продавцов кому и сколько продал, не раскрыто: у продажи доли нет, у покупки — по 50%
            ("Шубарколь Премиум", "2024-09-13"): {"Joint Resources": None, "FCI Management": None, "Trans Coal Investment Group": None, "Ракишев": 50.0, "Ибрагимов Шухрат Алиджанович": 50.0}}
    seen = set()
    for x in L("elite/deal_details.json"):
        for side in ("sellers", "buyers"):
            k = (x["asset"], x["date"], side)
            if k in LEGAL:
                people, firm = LEGAL[k]; assert set(people) <= set(x[side]), k; seen.add(k); x = {**x, side: (firm if isinstance(firm, list) else [firm]) + [p for p in x[side] if p not in people]}
        if (x["asset"], x["date"]) == ("ERG / ENRC", "2013-11"): x = {**x, "asset": "ENRC", "date": "2013-11-08"}   # куплены акции самой ENRC; день — по отчёту Kazakhmys PLC
        g = "A" if "первичн" in x["document_level"] else "C"; ev = "elite_deal:" + x["id"]; one = len(x["sellers"]) <= 1 and len(x["buyers"]) <= 1
        kw = dict(tx=x["date"], amount=x["price_usd_m"] if one else None, currency="USD млн" if x["price_usd_m"] and one else None, pct=x["stake_pct"], sources=["elite:" + i for i in x["source_ids"]], grade=g, event=ev, asset="elite:" + x["asset"], note=f"{x['asset']}: {x['stake_text'] or ''}")
        if (x["asset"], x["date"]) == ("24,5% «Казахтелекома»", "2016-07"): kw.update(modality="reported", note="24,5% «Казахтелекома»: две версии. Forbes называл владельцем пакета Нуриеву и писал о продаже. Биржа со слов эмитента назвала сделку передачей внутри одной группы и владельцем всех трёх фирм — Александра Клебанова.")
        for b in x["buyers"]:
            for s in ([] if x["asset"].startswith("Qarmet") else x["sellers"]): E("elite_deals", s, b, "privatization" if s.startswith("Государство") else "sale", **{**kw, "pct": PART.get((x["asset"], x["date"]), {}).get(s, kw["pct"])})
            E("elite_deals", b, x["asset"], "acquire", **{**kw, "pct": PART.get((x["asset"], x["date"]), {}).get(b, kw["pct"])})
    assert seen == set(LEGAL), set(LEGAL) - seen
    for x in L("beyond/owners.json"):
        for c in x["companies"]: E("beyond_owners", x["person"], c, "own", a=str(x["year"]), b=str(x["year"]), sources=["beyond:" + i for i in x["source_ids"]], grade="C", note=x["frame"])
    return out

if __name__ == "__main__":
    import collections as K
    e = structured(); print(len(e), len({x["src"] for x in e} | {x["dst"] for x in e})); print(K.Counter(x["table"] for x in e)); print(K.Counter(x["relation"] for x in e)); print(K.Counter(x["grade"] for x in e))
