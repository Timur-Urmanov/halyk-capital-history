"""Что изменилось в сети после расширения: сравнение с сохранённым снимком (input/baseline_NNN.json).

Сдвиг места — не ошибка: прежняя выборка шла от Народного банка, и расширение должно её менять.
Субъект, которого раньше не было, места «до» не имеет; ноль ему не приписывается.
"""
FOCUS = ("halyk", "almex", "t_kulibayev", "kkb", "state_kz")

def jaccard(a, b): a, b = set(a), set(b); return len(a & b) / len(a | b) if a | b else 1.0

def ranks(table): return {r["id"]: [i + 1, round(r["betweenness"], 5)] for i, r in enumerate(sorted(table, key=lambda r: (-r["betweenness"], r["id"])))}

def compare(base, tables, clusters, structure, nodes, edges):
    """tables: {разрез: [строки слоя C]}; structure: {разрез: {слой: {...}}}."""
    now = {p: ranks(t) for p, t in tables.items()}; common = lambda p: set(base["betweenness"][p]) & set(now[p]); place = {}; moved = {}
    for p in sorted(set(now) & set(base["betweenness"])):
        old = base["betweenness"][p]; new = now[p]
        place[p] = {v: dict(before=old.get(v), after=new.get(v)) for v in FOCUS}
        up = [dict(id=v, before=old[v][0], after=new[v][0], share_before=old[v][1], share_after=new[v][1]) for v in common(p) if new[v][1] - old[v][1] >= .005]
        down = [dict(id=v, before=old[v][0], after=new[v][0], share_before=old[v][1], share_after=new[v][1]) for v in common(p) if old[v][1] - new[v][1] >= .005]
        moved[p] = dict(up=sorted(up, key=lambda r: (r["share_before"] - r["share_after"], r["id"]))[:15], down=sorted(down, key=lambda r: (r["share_after"] - r["share_before"], r["id"]))[:15],
                        new_in_top30=[dict(id=v, after=r[0], share_after=r[1]) for v, r in sorted(new.items(), key=lambda x: x[1][0])[:30] if v not in old],
                        new_subjects=len(set(new) - set(old)), gone=len(set(old) - set(new)))
    group = []
    for k in base["clusters"]:
        best = max(clusters, key=lambda c: (jaccard(k["members"], c["members"]), c["id"]), default=None)
        group.append(dict(id=k["id"], name=k["name"], size=len(k["members"]), was_stable=k["stable"], now=best and best["id"], overlap=round(jaccard(k["members"], best["members"]), 3) if best else 0, now_stable=bool(best and best["stable"])))
    parts = {p: dict(before=base["structure"][p]["C"], after=structure[p]["C"]) for p in sorted(set(structure) & set(base["structure"])) if "C" in structure[p] and "C" in base["structure"][p]}
    keep = ("nodes", "edges", "weak_components", "largest_share")
    return dict(baseline_step=base["step"], nodes=[base["nodes"], nodes], edges=[base["edges"], edges], focus=place, moved=moved, clusters=group, components={p: {t: {k: x.get(k) for k in keep} for t, x in d.items()} for p, d in parts.items()})
