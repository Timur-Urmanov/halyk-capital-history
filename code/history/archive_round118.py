"""Шаг 118: возврат к источникам, которые раньше отклонил загрузчик.

Утверждения — state/round118.json; подтверждённые аудитом правки прежних записей — state/fixes118.json.
"""
import json, pathlib
import finance as FN, research_state as RSN

applied = RSN.apply_round(118)
for x in json.loads((pathlib.Path(__file__).parent / "state/fixes118.json").read_text(encoding="utf-8")): FN.EDITS.setdefault(x["claim_id"], []).append(x)
