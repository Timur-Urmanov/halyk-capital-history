"""Шаг 112: сверка ещё 31 опорной записи с оригиналами. Тексты исправлены в исходных записях, здесь — поля, отметки и связь одинаковых документов."""
import finance as FN
from data import DEP
import research_state as RSN

applied = RSN.apply_round(112)
READ, NO, OTHER = "сверено: повторная выписка", "не подтверждено при сверке", "подтверждено другим документом"
FN.VER.update({h: (READ, s) for h, s in {"H188": "HALAR02", "H2208": "HALAR02", "H1286": "HSBKAUD02R", "H1588": "HALAR03", "H1228": "HAL04E", "H409": "HSBK04C", "H425": "KASEW040629",
    "H430": "HALIPO06", "H431": "HSBK04C", "H455": "HSBK04M5", "H456": "KASEW040921", "H2413": "HAL04E", "H3563": "HAL04E", "H284": "KASE133856", "H312": "HAL06", "H402": "HSBK06B",
    "H424": "ICSID08", "H533": "HAL02P9", "H537": "KASEL00", "H1113": "HAL06", "H1130": "ICSID08R", "H2052": "KASE108903", "H2272": "ICSID08R", "H3016": "HSBK04C", "H3830": "P402"}.items()})
# оригинал не открылся: запись остаётся, но подтверждённой не считается
FN.VER.update({"H408": (NO, "ALMXFS04"), "H429": (NO, "ALMXFS04"), "H436": (NO, "ALMXFS04"), "H2258": (NO, "ALMXFS04"), "H477": (NO, "ATFACAD"), "H437": (OTHER, "KASE104077")})
for h, f in {
    "H188": dict(seller="банк — 13 020 620 новых акций; продавцы остальных не названы"),
    "H2208": dict(asset="halyk", seller="Народный банк (размещение новых акций)", buyer="ТОО «Фирма „АЛМЭКС“» — 13 020 620; АТФБанк — 6 979 380"),
    "H1286": dict(asset="halyk", event_date="2002-12-31", seller="", buyer=""), "H1228": dict(asset="halyk", event_date="2002-12-31", seller="", buyer=""),
    "H1588": dict(asset="halyk", seller="", buyer=""), "H425": dict(stake_pct=33.8), "H456": dict(seller="", buyer=""), "H455": dict(seller="", buyer=""), "H2258": dict(seller="", buyer=""),
    "H2413": dict(asset="halyk", seller="«Алмэкс» (продажи после 93%)", buyer=""), "H3563": dict(asset="halyk"),
    "H284": dict(seller="Государство", buyer="консорциум: «Мангистаумунайгаз», «Меркурий», «Раимбек Боттлерс», «Рахимжан», «Алтын-Тараз»"),
    "H437": dict(asset="halyk", seller="", buyer="ТОО «Фирма „АЛМЭКС“» и его участники"), "H1113": dict(asset="halyk", seller="Народный банк (выпуск ноября 2000 года)", buyer="существующие акционеры, кроме правительства; имена не названы"),
    "H1130": dict(asset="kartel", seller="", buyer="учредители Telecom Invest: ТОО «Алмэкс» 87,5% и частное лицо 12,5%"), "H424": dict(asset="kartel"),
    "H2052": dict(asset="halyk", seller="", buyer="", claim_type="сообщение"), "H2272": dict(seller="", buyer=""), "H3016": dict(seller="", buyer=""), "H533": dict(buyer=""), "H537": dict(buyer=""), "H477": dict(buyer=""),
}.items(): FN.FIX.setdefault(h, {}).update(f)
DEP.extend([("ICSID08", "ICSID08R", "то же решение арбитража"), ("ALMXFS04B", "ALMXFS04", "тот же файл"), ("NB337", "KASE104077", "то же согласие со слов банка")])
