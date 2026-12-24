"""Шаг 121: малоизученные владельцы крупных активов — хром и руда, уголь, свинец и цинк, ранняя нефть, первый частный капитал.

Утверждения — state/round121.json; подтверждённые аудитом правки прежних записей — state/fixes121.json.
"""
import json, pathlib
import finance as FN, research_state as RSN

applied = RSN.apply_round(121)
for x in json.loads((pathlib.Path(__file__).parent / "state/fixes121.json").read_text(encoding="utf-8")): FN.EDITS.setdefault(x["claim_id"], []).append(x)
