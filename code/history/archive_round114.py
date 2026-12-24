"""Шаг 114: независимые истории групп капитала вне контура Народного банка.

Утверждения — state/round114.json; подтверждённые аудитом правки прежних записей — state/fixes114.json
(старая формулировка, новая и причина сохраняются там же, исходные модули не переписаны).
"""
import json, pathlib
import banks3 as B3, finance as FN, research_state as RSN

B3.NEW_ASSETS3["capital"] = ("Крупный капитал Казахстана: другие группы", "группа")
applied = RSN.apply_round(114)
FIXES = json.loads((pathlib.Path(__file__).parent / "state/fixes114.json").read_text(encoding="utf-8"))

FN.EDITS = {}
for x in FIXES: FN.EDITS.setdefault(x["claim_id"], []).append(x)

# прежний адрес отчёта Chaparral за 2000 год отвечает 404; тот же отчёт открывается по этому адресу
_s = B3.SRC3["CHAP10K00"]; B3.SRC3["CHAP10K00"] = (*_s[:5], "https://www.sec.gov/Archives/edgar/data/19252/0001050502-01-000370.txt", *_s[6:])

# сообщение о покупке 29% «Казцинка» вышло 15.02.2013 (Interfax того же дня, «Ведомости» 07.02.2013), а не в 2011 году
_s = B3.SRC3["TREND11KZN"] if "TREND11KZN" in B3.SRC3 else None
if _s: B3.SRC3["TREND11KZN"] = (_s[0].replace("15.02.2011", "15.02.2013"), _s[1], "2013-02-15", *_s[3:])
