"""Шаг 123: уран, химия и лекарства, золото, машиностроение и текстиль, госзаказ и нефтесервис, внешняя торговля начала 1990-х годов, напитки и рынки, неназванные владельцы.

Утверждения — state/round123.json; подтверждённые аудитом правки прежних записей — state/fixes123.json.
"""
import json, pathlib
import finance as FN, research_state as RSN

applied = RSN.apply_round(123)
for x in json.loads((pathlib.Path(__file__).parent / "state/fixes123.json").read_text(encoding="utf-8")): FN.EDITS.setdefault(x["claim_id"], []).append(x)
