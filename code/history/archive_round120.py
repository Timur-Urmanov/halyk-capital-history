"""Шаг 120: промышленные империи — электроэнергетика, нефть, сталь, медь, табак и новый финансовый капитал.

Утверждения — state/round120.json; подтверждённые аудитом правки прежних записей — state/fixes120.json.
"""
import json, pathlib
import finance as FN, research_state as RSN

applied = RSN.apply_round(120)
for x in json.loads((pathlib.Path(__file__).parent / "state/fixes120.json").read_text(encoding="utf-8")): FN.EDITS.setdefault(x["claim_id"], []).append(x)
