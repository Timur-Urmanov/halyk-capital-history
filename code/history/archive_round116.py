"""Шаг 116: второй круг историй групп капитала — уголь, полиметаллы, нефть запада, первые банки, Караганда, медь и титан.

Утверждения — state/round116.json; подтверждённые аудитом правки прежних записей — state/fixes116.json.
"""
import json, pathlib
import finance as FN, research_state as RSN

applied = RSN.apply_round(116)
for x in json.loads((pathlib.Path(__file__).parent / "state/fixes116.json").read_text(encoding="utf-8")): FN.EDITS.setdefault(x["claim_id"], []).append(x)
