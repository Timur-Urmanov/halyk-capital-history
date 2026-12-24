"""Шаг 119: непрочитанная «Панорама», распродажи, иностранные покупатели и вопрос об избирательном применении закона.

Утверждения — state/round119.json; подтверждённые аудитом правки прежних записей — state/fixes119.json.
"""
import json, pathlib
import finance as FN, research_state as RSN

applied = RSN.apply_round(119)
for x in json.loads((pathlib.Path(__file__).parent / "state/fixes119.json").read_text(encoding="utf-8")): FN.EDITS.setdefault(x["claim_id"], []).append(x)
