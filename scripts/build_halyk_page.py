"""Build the standalone Halyk dashboard from the pinned historical snapshot."""
import json
import re
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/history"
TEMPLATE = ROOT / "code/halyk/page.html"
OUTPUT = ROOT / "docs/index.html"


def load(name):
    return json.loads((DATA / (name + ".json")).read_text(encoding="utf-8"))


def integer(value):
    return int(value.replace(" ", "").replace("\u00a0", ""))


def extract(pattern, note):
    match = re.search(pattern, note)
    if not match:
        raise ValueError(f"Source wording changed; review dashboard extraction: {pattern}")
    return match


def chain_rows(overview, origins):
    """Purchases with a numeric amount for the chart; a dollar price uses the lower documented tenge version and is marked as unsure."""
    rows = []
    for x in overview["chain"]:
        # two sums joined by «и» (two buyers of one issue) are added; «млрд» is turned into millions
        found = re.search(r"((?:\d[\d \u00a0]*(?:,\d+)?(?: и )?)+) (млн|млрд) ₸", x["amount"])
        parts = [float(re.sub(r"[ \u00a0]", "", p).replace(",", ".")) for p in found[1].split(" и ")] if found else []
        amount, sure = (round(sum(parts) * (1000 if found[2] == "млрд" else 1), 4), "расчёт" not in x["amount"]) if found else (None, False)
        label = x["amount"].split(" (")[0]
        if x["date"] == "20.11.2001":
            amount = min(origins["early_capital"]["auction"]["price_kzt_candidates"]) / 1_000_000
        rows.append(dict(x, buyer=x["buyer"][0].upper() + x["buyer"][1:], amount_m=amount, amount_sure=sure, amount_label=label))
    return rows


def build_data():
    ownership = load("halyk_ownership_graph")
    state = load("halyk_state_relations")
    origins = load("almex_origin_map")
    dormant = load("dormant_hypotheses")
    overview = load("hypothesis_overview")
    alliance = load("alliance_components")
    joint = load("joint_share")
    wiki = load("wikileaks_evidence")
    cited = {i for k in ("answers", "chain", "timeline", "rivals") for x in overview[k] for i in x["claims"]}
    claims = [c for c in load("historical_claims") if c["asset"] in {"halyk", "almex"} or c["id"] in cited]
    byid = {c["id"]: c for c in claims}

    deals = []
    for cid in ("H425", "H453", "H454"):
        claim = byid[cid]
        m = extract(r"(\d[\d ]*\d) простых акций(?: HSBK)?[^;]*? по (?:одной |средневзвешенной )?цене (\d+,\d+) ₸", claim["note"])
        shares = integer(m[1])
        price = Decimal(m[2].replace(",", "."))
        deals.append(dict(date=claim["event_date"], shares=shares, price=float(price),
                          amount_m=float(Decimal(shares) * price / Decimal(1_000_000)),
                          source=claim["source"], claim=cid, kind="secondary",
                          parties="Стороны в биржевом обзоре не названы"))
    issue = byid["H409"]
    issue_shares = integer(extract(r"(\d[\d ]*\d) новых простых акций", issue["note"])[1])
    issue_amount = integer(extract(r"(\d[\d ]*\d) тыс\. ₸ поступлений от выпуска", issue["note"])[1]) / 1000
    deals.append(dict(date="2004-09-27", shares=issue_shares, price=issue_amount*1000000/issue_shares,
                      amount_m=issue_amount, source=issue["source"], claim=issue["id"],
                      kind="issue", parties="Новые акции банка → «Алмэкс»"))
    m = extract(r"01\.04\.2004 \(([\d ]+)\) и 01\.07\.2004 \(([\d ]+)\)", byid["H425"]["note"])
    a, b = integer(m[1]), integer(m[2])
    additional = integer(extract(r"«Алмэкс» \+([\d ]+) =", byid["H455"]["note"])[1])
    share_count = [{"date":"2004-04-01","shares":a,"ref":"H425"},
                   {"date":"2004-07-01","shares":b,"ref":"H425"},
                   {"date":"2004-09-27","shares":b+additional,"ref":"H455"}]
    scenario = deals[2]["amount_m"]-deals[1]["amount_m"]
    m = extract(r"нераспределённая прибыль ([\d ]+) / ([\d ]+) / ([\d ]+)\.", byid["H479"]["note"])
    earnings = [{"year":y,"amount_m":integer(v)/1000} for y,v in zip([2002,2003,2004],m.groups())]
    capital = (integer(extract(r"уставный ([\d ]+);", byid["H479"]["note"])[1]) +
               integer(extract(r"дополнительно оплаченный ([\d ]+);", byid["H479"]["note"])[1]))/1000

    ledger = {x["id"]: x for x in state["ledger"]}
    groups = [
        {"id":"equity","label":"Взнос в капитал","from":"Самрук-Казына","to":"Банк","ids":["G01","G02"],"note":"Один поток капитала; G03 — первоначальный депозит, использованный на те же акции."},
        {"id":"deposit","label":"Отдельный депозит","from":"Самрук-Казына","to":"Банк","ids":["G04"],"note":"Не капитализация и не дополнительный расход по G03."},
        {"id":"deposit_return","label":"Возврат депозита","from":"Банк","to":"Самрук-Казына","ids":["G19"],"note":"Возвращён основной долг; проценты не установлены."},
        {"id":"options","label":"Покупка прав опциона","from":"Банк","to":"Алмэкс","ids":["G12","G13"],"note":"Платежи за права, а не цена выкупа акций фонда."},
        {"id":"buyback","label":"Выкуп акций у фонда","from":"Банк и Алмэкс","to":"Самрук-Казына","ids":["G15","G16","G17","G18","G32"],"note":"Сумма платежей за акции, включая завершение в 2014 году. Не чистая прибыль фонда."},
    ]
    for g in groups:
        g["amount_m"] = sum(ledger[i]["amount_kzt_m"] for i in g["ids"])
        g["sources"] = list(dict.fromkeys(ledger[i]["source"] for i in g["ids"]))
    conflicts = [c for c in load("source_conflicts") if c["asset"] in {"halyk","almex"}]
    gaps = load("archive_gaps")
    term = re.compile(r"народн|halyk|hsbk|алм[эе]кс|almex|almx|дельт[аы]|азия.инвест", re.I)
    archive = [dict(x, category="Недоступен") for x in gaps["not_accessible"] if term.search(json.dumps(x, ensure_ascii=False))]
    archive += [dict(x, category="Не найден") for x in gaps["missing_primary"] if term.search(json.dumps(x, ensure_ascii=False))]
    refs = set(c["source"] for c in claims)
    refs.update(origins.get("early_capital", {}).get("source_ids", []))
    refs.update(x["source"] for x in ownership["snapshots"])
    refs.update(x["ref"] for x in ownership["edges"])
    refs.update(x["source"] for x in state["ledger"]+state["before_support"]+state["after_support"])
    for x in state["options"]+conflicts+origins["hypotheses"]+dormant["hypotheses"]:
        refs.update(x.get("sources", []))
    refs.update(x["source"] for x in alliance["components"] + alliance["conflict"] if x["source"])
    sources = [s for s in load("source_dependency")["sources"] if s["id"] in refs]
    missing = refs - {s["id"] for s in sources}
    if missing:
        raise ValueError(f"Missing source records: {missing}")
    manifest = json.loads((ROOT/"UPSTREAM_SNAPSHOT.json").read_text())
    return dict(snapshot=manifest["commit"], ownership=ownership, state=state, origins=origins, dormant=dormant,
                claims=claims, conflicts=conflicts, archives=archive, sources=sources, deals=deals,
                history=dict(summary=load("summary"), hypotheses=load("hypothesis_register"),
                             deval=load("deval_hypothesis")["summary"],
                             mgmt=load("mgmt_rotation")["counts"],
                             metal=load("metal_rr")["sugar_metal_flows"]["result"]),
                share_count=share_count, earnings=earnings, contributed_m=capital,
                scenario=dict(gross_m=scenario, issue_m=issue_amount, remainder_m=scenario-issue_amount,
                              share_difference=deals[1]["shares"]-deals[2]["shares"]),
                state_groups=groups, overview={k: v for k, v in overview.items() if k != "archive"}, chain=chain_rows(overview, origins),
                joint=[dict(date=x["date"], pct=x["pct"], all=x["all"], refs=x["refs"]) for x in joint["register"]],
                alliance={k: alliance[k] for k in ("components", "conflict", "findings", "buyers", "independence")},
                wikileaks=dict(findings=wiki["findings"], counts=wiki["counts"]))


def render():
    data = json.dumps(build_data(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    text = TEMPLATE.read_text(encoding="utf-8")
    if text.count("/* SNAPSHOT_DATA */") != 1:
        raise ValueError("Expected exactly one data placeholder")
    return text.replace("/* SNAPSHOT_DATA */", data)


if __name__ == "__main__":
    OUTPUT.write_text(render(), encoding="utf-8")
    print(f"Built {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size:,} bytes)")
