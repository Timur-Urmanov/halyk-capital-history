"""Шаг 122: наименее изученные отрасли — большие нефтяные проекты, связь и медиа, продовольствие, стройка и торговля, транспорт, независимые нефтяники, зарубежные владельцы.

Утверждения — state/round122.json; подтверждённые аудитом правки прежних записей — state/fixes122.json.
"""
import json, pathlib
import finance as FN, research_state as RSN

applied = RSN.apply_round(122)
for x in json.loads((pathlib.Path(__file__).parent / "state/fixes122.json").read_text(encoding="utf-8")): FN.EDITS.setdefault(x["claim_id"], []).append(x)
