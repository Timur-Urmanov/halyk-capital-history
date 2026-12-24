"""Сборка временного ориентированного мультиграфа: имена → субъекты, повторы → одно ребро, версии A–D, проекции."""
import collections, csv, hashlib, json, pathlib, re
import ingest as I, schema as S
HERE = pathlib.Path(__file__).resolve().parent
COLS = "claim src dst relation date_from date_to amount currency ownership_pct modality note".split()
EVENTS = {"sale", "acquire", "issue", "privatization", "loan", "payment", "invest", "deposit", "succession", "permit", "aid", "found", "pledge", "guarantee"}
MKEY = {m: i for i, m in enumerate(S.MODALITY)}
HYP = re.compile(r"\bH-[A-Z0-9][A-Z0-9-]+\b")

def root(s):
    """Первоисточник: зависимые источники и файлы с одним адресом — одно свидетельство."""
    seen = set()
    while s in I.SRC and I.SRC[s]["depends_on"] and s not in seen: seen.add(s); d = I.SRC[s]["depends_on"][0]; s = d["on"] if isinstance(d, dict) else d
    u = I.SRC.get(s, {}).get("url") or ""
    return u.split("#")[0] or s

def text_edges():
    out = []
    p = HERE / "input" / "text_edges.tsv"
    if not p.exists(): return out
    for r in csv.reader(p.open(encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
        x = dict(zip(COLS, r)); c = I.CLAIMS[x["claim"]]; num = lambda v: float(v.replace(",", ".").replace(" ", "")) if re.fullmatch(r"[\d .,]+", v or "") and re.search(r"\d", v) else None
        mod = x["modality"]
        if mod == "fact": mod = I.MOD.get(c["claim_type"], "reported") if c["claim_type"] in ("утверждение стороны", "расчёт", "предположение") else "fact" if c["evidence"] in "AB" else "reported"
        I.edge(out, "claims_text", x["src"], x["dst"], I.held(x["src"], x["relation"]), a=x["date_from"], b=x["date_to"], tx=x["date_from"] if x["relation"] in EVENTS else "", amount=num(x["amount"]), currency=x["currency"] or None,
               pct=num(x["ownership_pct"]), sources=[c["source"]], claims=[x["claim"]], grade=c["evidence"], read=I.READ.get(c["read_as"]), modality=mod, asset=None, event="text:" + x["claim"], note=x["note"])
    return out

class Entities:
    def __init__(self, path=HERE / "input" / "entities.json"):
        d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        self.raw = d; self.by = {e["id"]: e for e in d.get("entities", [])}; self.alias = {}; self.comp = {}; self.drop = set(d.get("not_actor", []))
        for e in self.by.values():
            for a in [e["name"], *e["aliases"]]:
                assert self.alias.setdefault(a, e["id"]) == e["id"], f"имя у двух субъектов: {a}"
        for c in d.get("composite", []): self.comp[c["name"]] = c["members"]
        self.unresolved = collections.Counter()
    def get(self, name):
        if name in self.alias: return [self.alias[name]]
        if name in self.drop: return []
        if name in self.comp: return self.comp[name]
        self.unresolved[name] += 1; return []

def successions(ent):
    """Правопреемства из реестра субъектов — такие же рёбра, как остальные."""
    out = []
    for x in ent.raw.get("successions", []):
        c = [k for k in x["evidence"] if k in I.CLAIMS]; g = min((I.CLAIMS[k]["evidence"] for k in c), default="D"); d = x.get("date") or ""; d = d if re.fullmatch(r"\d{4}(-\d\d(-\d\d)?)?", d) else ""
        if x["from"] in ent.by and x["to"] in ent.by: I.edge(out, "identity_register", ent.by[x["from"]]["name"], ent.by[x["to"]]["name"], "succession", tx=d, sources=[I.CLAIMS[k]["source"] for k in c], claims=c, grade=g, modality="fact" if g in "AB" else "reported", note=x["form"])
    return out

def compatible(a, b):
    """Даты разной точности совместимы, если одна — начало другой; пустая дата совместима только с пустой."""
    return a == b or (a and b and (a.startswith(b) or b.startswith(a)))

def label(n, use):
    """Короткое имя для схем: самое частое написание, если полное длинное."""
    if len(n["name"]) <= 32: return n["name"]
    a = sorted((x for x in n["aliases"] if len(x) <= 40), key=lambda x: (-use[x], len(x), x)); return a[0] if a else n["name"]

MONEY_TABLES = {"historical_credit_flows", "financing_claims"}
def same(ka, kb, a, b):
    num = lambda f, eps: a[f] is None or b[f] is None or (f == "amount" and a["currency"] != b["currency"]) or abs(a[f] - b[f]) <= eps
    if a["table"] == b["table"] and a["table"] in MONEY_TABLES and a["event"] != b["event"]: return False
    return compatible(ka, kb) and num("ownership_pct", 0.6) and num("amount", 1e-9 + 0.001 * abs(a["amount"] or 0))
def shown(x):
    """Годы, на которые запись сама показывает связь. У массива Forbes — только годы наблюдения, без достройки между ними."""
    if x.get("shown") is not None: return {int(y) for y in x["shown"]}
    a = (x.get("transaction_date") or x["date_from"])[:4]; b = (x["date_to"] or a)[:4]
    if not a.isdigit(): return set()
    return {int(a)} if x["relation"] in EVENTS or not b.isdigit() or b < a else set(range(int(a), int(b) + 1))

def build(entities=None, raw=None):
    ent = entities or Entities(); raw = raw if raw is not None else I.structured() + text_edges()
    groups = collections.defaultdict(list); dropped = collections.Counter()
    for x in raw:
        s, d = ent.get(x["src"]), ent.get(x["dst"])
        if not s or not d: dropped["безымянная или неразобранная сторона"] += 1; continue
        many = len(s) * len(d) > 1
        for a in s:
            for b in d:
                if a == b: dropped["петля после слияния имён"] += 1; continue
                y = dict(x, source_id=a, target_id=b)
                if many: y.update(group_amount=x["amount"], group_currency=x["currency"], amount=None, ownership_pct=None, note="доля и сумма — на всех участников вместе. " + x["note"])
                if x["relation"] in S.SYMMETRIC and a > b: y["source_id"], y["target_id"] = b, a
                groups[y["source_id"], y["target_id"], x["relation"]].append(y)
    edges = []
    for (a, b, rel), xs in groups.items():
        key = lambda x: x["transaction_date"] or x["date_from"]
        cl = []
        for x in sorted(xs, key=lambda x: (-len(key(x)), key(x), x["claims"], x["note"])):
            for c in cl:   # новая запись должна подходить ко всем записям группы; разные операции одной денежной таблицы не сливаются
                if all(same(key(h), key(x), h, x) for h in c): c.append(x); break
            else: cl.append([x])
        for c in cl:
            t = min(S.tier(rel, x["grade"], x["modality"], x["read"]) for x in c); best = min(c, key=lambda x: (S.tier(rel, x["grade"], x["modality"], x["read"]), MKEY[x["modality"]]))
            c.sort(key=lambda x: (S.tier(rel, x["grade"], x["modality"], x["read"]), MKEY[x["modality"]]))   # доля и сумма берутся из самой надёжной записи, где они есть
            val = next((S.tier(rel, x["grade"], x["modality"], x["read"]) for x in c if x["ownership_pct"] is not None or x["amount"] is not None), None)
            ev = sorted({e for x in c for e in x["evidence_ids"]}); cs = sorted({k for x in c for k in x["claims"]}, key=lambda k: int(k[1:]))
            hyp = sorted({h for k in cs for h in HYP.findall(I.CLAIMS[k]["note"] or "")}); pick = lambda f: next((x[f] for x in c if x[f] not in (None, "")), None)
            e = dict(source_id=a, target_id=b, relation_type=rel, date_from=(first := max((key(x) for x in c), key=lambda k: (len(k), k))), date_to=max((x["date_to"] for x in c), default="") or (first if rel in EVENTS else ""), transaction_date=pick("transaction_date") or "", amount=pick("amount"),
                     currency=next((x["currency"] for x in c if x["amount"] is not None), None), ownership_pct=pick("ownership_pct"), group_amount=next((x["group_amount"] for x in c if x.get("group_amount") is not None), None), group_currency=next((x["group_currency"] for x in c if x.get("group_amount") is not None), None), evidence_ids=ev, evidence_type=best["grade"], modality=best["modality"], confidence=S.CONFIDENCE[t], tier=t,
                     independent_sources=len({root(s) for s in ev}) or 1, claim_ids=cs, hypothesis_id=hyp, asset=pick("asset"), cash=all(x["cash"] for x in c), value_tier=val, shown_years=sorted(set().union(*(shown(x) for x in c))), event_ids=sorted({x["event"] for x in c if x["event"]}), tables=sorted({x["table"] for x in c}), note=best["note"])
            e["id"] = "G" + hashlib.sha256(json.dumps([a, b, rel, e["date_from"], e["ownership_pct"], e["amount"]], ensure_ascii=False).encode()).hexdigest()[:10]; edges.append(e)
    use = collections.Counter(x[k] for x in raw for k in ("src", "dst"))
    edges.sort(key=lambda e: (e["source_id"], e["target_id"], e["relation_type"], e["date_from"], e["id"]))
    n = collections.Counter(e["id"] for e in edges); assert max(n.values(), default=1) == 1, n.most_common(3)
    used = {i for e in edges for i in (e["source_id"], e["target_id"])}
    nodes = [dict({k: v for k, v in ent.by[i].items() if k != "aliases"}, original_names=ent.by[i]["aliases"], label=label(ent.by[i], use)) for i in sorted(used)]
    return dict(nodes=nodes, edges=edges, stats=dict(raw=len(raw), canonical=len(edges), nodes=len(nodes), dropped=dict(dropped), unresolved=dict(ent.unresolved.most_common())))

ORDER = "ABCD"
def version(edges, t): return [e for e in edges if ORDER.index(e["tier"]) <= ORDER.index(t)]
PROJ = {
    "economic": lambda e: e["relation_type"] in S.ECONOMIC,
    "ownership": lambda e: e["relation_type"] in S.OWNERSHIP | {"control"},
    "money": lambda e: e["relation_type"] in S.MONEY and e.get("cash", True),
    "people_org": lambda e: e["relation_type"] == "manage",
    "all": lambda e: e["relation_type"] not in {"address", "coincidence"},
    "full": lambda e: True,
}
def project(edges, name, keep="acquire"): x = [e for e in edges if PROJ[name](e)]; return once(x, keep) if name == "economic" else x
def flow(e):
    """Направление денег: покупатель платит продавцу, инвестор — объекту, кредитор — заёмщику."""
    return (e["target_id"], e["source_id"]) if e["relation_type"] in ("sale", "privatization", "issue") else (e["source_id"], e["target_id"])
def years(e):
    """Годы, на которые связь показана записями."""
    if "shown_years" in e: return e["shown_years"]
    return sorted(shown(dict(e, relation=e["relation_type"], shown=None)))
def once(edges, keep="acquire"):
    """Сделка входит в разрез один раз: пара «продавец → покупатель» убирается, если есть «покупатель → объект» той же записи (или наоборот)."""
    A = {(e["source_id"], k) for e in edges if e["relation_type"] == "acquire" for k in e["event_ids"]}; B = {(e["target_id"], k) for e in edges if e["relation_type"] in ("sale", "privatization") for k in e["event_ids"]}
    if keep == "acquire": return [e for e in edges if not (e["relation_type"] in ("sale", "privatization") and e["event_ids"] and all((e["target_id"], k) in A for k in e["event_ids"]))]
    return [e for e in edges if not (e["relation_type"] == "acquire" and e["event_ids"] and all((e["source_id"], k) in B for k in e["event_ids"]))]
