"""Снимок показателей исследования для сравнения «до и после»: python code/access/snapshot.py НАЗВАНИЕ [КОРЕНЬ]

Считает только по готовым файлам data/, сам ничего не пересобирает. Результат — state/snapshot_НАЗВАНИЕ.json."""
import collections
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent


def take(root):
    J = lambda p: json.loads((root / "data" / p).read_text(encoding="utf-8"))
    rows = lambda x: x if isinstance(x, list) else next(v for v in x.values() if isinstance(v, list))
    src, claims, reg = rows(J("history/source_dependency.json")), rows(J("history/historical_claims.json")), rows(J("history/hypothesis_register.json"))
    shift, gs, front, fs = J("graph/shift.json"), J("graph/summary.json"), J("graph/frontier.json"), J("forensic/summary.json")
    count = lambda xs: dict(sorted(collections.Counter(str(x) for x in xs).items()))
    hyp = rows(J("forensic/hypotheses.json"))
    return dict(
        step=gs["step"], claims=len(claims), sources=len(src), conflicts=len(rows(J("history/source_conflicts.json"))), read_as=count(s["read_as"] for s in src),
        doc_class=count(s["doc_class"] for s in src), claims_read_as=count(c["read_as"] for c in claims), evidence=count(c["evidence"] for c in claims),
        hypotheses={h["id"]: h["status"] for h in reg},
        graph=dict(nodes=gs["nodes"], edges=gs["edges"], tiers=gs["tiers"], clusters=gs["clusters"], stable_clusters=gs["stable_clusters"], components={k: v["after"] for k, v in shift["components"].items()},
                   ranks={k: {n: v["after"][0] for n, v in f.items()} for k, f in shift["focus"].items()}, scores={k: {n: v["after"][1] for n, v in f.items()} for k, f in shift["focus"].items()},
                   sales={k: gs["patterns"]["all"][k] for k in ("sales", "sales_price_known", "sales_money_shown", "deals", "owner_shown")}),
        frontier=dict(top=[d["label"] for d in front["directions"] if not d["status"].startswith("отклонено")][:40], rejected=sum(d["status"].startswith("отклонено") for d in front["directions"]), one_sided=len(front["one_sided"]), without_owner=len(front["without_owner"])),
        forensic=dict(hypotheses=fs["hypotheses"], cases=fs["cases"], anomalies=fs["anomalies"], proof=fs["proof"], legal=fs["legal_levels"], ratings={h["id"]: h["ratings"] for h in hyp}))


if __name__ == "__main__":
    name, root = sys.argv[1], pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else HERE.parents[1])
    d = take(root)
    (HERE / "state" / f"snapshot_{name}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(name, {k: v for k, v in d.items() if not isinstance(v, dict)}, d["graph"]["nodes"], d["graph"]["edges"], d["frontier"]["top"][:4])
