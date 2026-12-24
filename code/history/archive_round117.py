"""Шаг 117: третий круг историй групп капитала — электростанции, зерно, золото и уран, небольшие нефтяные фирмы, торговля и стройка.

Утверждения — state/round117.json; подтверждённые аудитом правки прежних записей — state/fixes117.json.
"""
import json, pathlib
import finance as FN, research_state as RSN

applied = RSN.apply_round(117)
for x in json.loads((pathlib.Path(__file__).parent / "state/fixes117.json").read_text(encoding="utf-8")): FN.EDITS.setdefault(x["claim_id"], []).append(x)
