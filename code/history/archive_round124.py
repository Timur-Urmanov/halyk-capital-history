"""Шаг 124: уголь и рудные покупатели, первые банки и кооперативы, купонные фонды, жильё и проблемные активы, отчёты горных компаний в Лондоне, иностранная нефть, лекарства, первые иностранцы в связи и табаке.

Утверждения — state/round124.json; подтверждённые аудитом правки прежних записей — state/fixes124.json.
"""
import json, pathlib
import finance as FN, research_state as RSN

applied = RSN.apply_round(124)
for x in json.loads((pathlib.Path(__file__).parent / "state/fixes124.json").read_text(encoding="utf-8")): FN.EDITS.setdefault(x["claim_id"], []).append(x)
