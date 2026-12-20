"""Отчёты четвёртого прохода: история капитала Народного банка и баланс отношений с государством (русская и английская версии)."""
import halyk_state as HS
import banks3 as B3
def bind(g): globals().update({k: g[k] for k in ("SRC", "O", "L", "lk")})
def n(x, en=False):
    if x is None: return "—"
    if isinstance(x, float) and not x.is_integer(): s = f"{x:,.2f}".rstrip("0").rstrip(".")
    else: s = f"{int(round(x)):,}"
    return s if en else s.replace(",", " ").replace(".", ",")
ev = lambda s: f"{lk(s)} ({B3.CLS(s)})"
HEAD = "Четвёртый проход, 18.12.2026. Предварительно, открыто для независимой проверки. Каждая строка помечена: **факт** (прочитано в документе), **расчёт** (посчитано здесь из фактов), **контрфакт** (расчёт при явном допущении), **гипотеза**. Класс доказательства: A — первичный корпоративный документ; B — госорган, регулятор или суд; C — сообщение периода событий; D — поздний пересказ."
HEAD_EN = "Fourth pass, 18 December 2026. Preliminary; open to independent review. Every line is marked as **fact** (read in a document), **calculation** (computed here from facts), **counterfactual** (calculation under a stated assumption) or **hypothesis**. Evidence grade: A — primary corporate document; B — government body, regulator or court; C — contemporaneous report; D — later retelling."

def _ops():
    """Операции с акциями Народного банка: продавец, покупатель, источник денег, сумма, дата, конечный бенефициар."""
    return [
     ("1993", "Сбербанк СССР (казахстанское отделение)", "государство", "—", "—", "государство", "HAL06", "факт"),
     ("1998-07-06", "—", "этапы приватизации (постановление № 644)", "—", "—", "государство сохраняет контроль", "P644", "факт"),
     ("1995-07-04", "—", "государство — единственный акционер; помещения переданы банку как вклад в уставный фонд", "государство (переоценка помещений, прибыль 1994 года)", "+99 млн ₸ к уставному капиталу", "государство", "P916", "факт"),
     ("1999-12-01", "государство (16,7%, закрытый тендер)", "консорциум «Азия-Инвест»: Комирбанк, Алматинский коммерческий банк, «Азия-Инвест»", "не установлен", "не названа; номинал 100 ₸", "не установлен; до тендера 10% — у ТОО «Дельта», 10% — у вкладчиков", "KASE121137", "сообщение"),
     ("2000-11", "банк (новые акции, частное размещение)", "узкий круг инвесторов", "по словам Нацбанка — кредиты Казкоммерцбанка под залог этих акций", "не названа", "не установлен", "MAR01", "сообщение регулятора"),
     ("2001-11-20", "государство (33,33%)", "консорциум с Мангистаумунайгазом", "не установлен", "$41 млн по проспекту 2006 года", "не установлен", "MOF01", "факт"),
     ("2001-12/2002-01", "консорциум", "Agys, Dakot, Karat 24, Tara-Invest поровну; АТФБ 0,4%", "не установлен", "не названа в документах; по воспоминаниям 2023 года — «по той же цене»", "не установлен", "KASE134653", "сообщение; причина — со слов и. о. председателя правления"),
     ("2001-12", "вторичный рынок", "«Алмэкс» (9,96%)", "не установлен", "не названа", "«Алмэкс»; владельцы «Алмэкса» в прочитанных документах 2001 года не названы", "HAL06", "факт"),
     ("2002", "банк и вторичный рынок", "«Алмэкс»: 13,02 млн новых и ≈12,46 млн существующих акций", "не установлен", "1 302 млн ₸ за новые (по номиналу); вторичные — не названа", "«Алмэкс»", "HALAR02", "факт"),
     ("2002", "банк", "пенсионный фонд банка: 16,5 млн привилегированных акций", "источник оплаты не раскрыт; НПФ ассоциированная компания", "1 650 млн ₸ (номинал)", "НПФ; экономический владелец на дату покупки неизвестен", "HALAR02", "факт"),
     ("2004-09", "банк (новые акции)", "«Алмэкс»", "не установлен", "≈5,9 млрд ₸", "по проспекту 2004 года «Алмэкс» и «Дельта» аффилированы через Т. Кулибаева", "HAL04E", "факт"),
     ("2006-12-14", "«Алмэкс» (существующие акции)", "покупатели расписок в Лондоне", "иностранные инвесторы", "$748 млн — доход продавца, не банка", "—", "HAL06P", "факт"),
     ("2009-03/05", "банк (новые акции)", "«Самрук-Казына»", "государство", "60 000 млн ₸", "государство", "HAL09F", "факт"),
     ("2011-03-30", "«Самрук-Казына»", "банк (213 млн) и «Алмэкс» (46,1 млн)", "банк — собственные деньги; «Алмэкс» — не установлен", "27 008 + 5 841 млн ₸ (вторая — расчёт)", "по заявлению банка — Т. и Д. Кулибаевы", "RNS110407", "факт"),
     ("2012-06/07", "«Самрук-Казына»", "банк (190 млн привилегированных)", "банк — собственные деньги", "34 199 млн ₸", "—", "RNS120705", "факт"),
    ]
def _ops_en():
    return [
     ("1993", "USSR Sberbank (Kazakh branch)", "state", "—", "—", "state", "HAL06", "fact"),
     ("1998-07-06", "—", "privatisation stages (Decree No. 644)", "—", "—", "state keeps control", "P644", "fact"),
     ("1995-07-04", "—", "state as sole shareholder; premises transferred to the bank as a contribution to charter capital", "state (revaluation of premises, 1994 profit)", "+KZT 99m to charter capital", "state", "P916", "fact"),
     ("1999-12-01", "state (16.7%, closed tender)", "Asia-Invest consortium: Komirbank, Almaty Commercial Bank, Asia-Invest", "not established", "not stated; par KZT 100", "not established; before the tender Delta LLP held 10%, depositors 10%", "KASE121137", "report"),
     ("2000-11", "bank (new shares, private placement)", "a narrow circle of investors", "per the National Bank: Kazkommertsbank loans secured on these shares", "not stated", "not established", "MAR01", "regulator's statement"),
     ("2001-11-20", "state (33.33%)", "consortium including Mangistaumunaigas", "not established", "$41m per the 2006 prospectus", "not established", "MOF01", "fact"),
     ("2001-12/2002-01", "consortium", "Agys, Dakot, Karat 24, Tara-Invest equally; ATFB 0.4%", "not established", "not stated in documents; a 2023 memoir says 'at the same price'", "not established", "KASE134653", "report; reason as stated by the acting CEO"),
     ("2001-12", "secondary market", "Almex (9.96%)", "not established", "not stated", "Almex; its owners are not named in the 2001 documents read", "HAL06", "fact"),
     ("2002", "bank and secondary market", "Almex: 13.02m new and ~12.46m existing shares", "not established", "KZT 1,302m for new shares (par); secondary — not stated", "Almex", "HALAR02", "fact"),
     ("2002", "bank", "the bank's own pension fund: 16.5m preferred shares", "payment source not disclosed; fund was an associate", "KZT 1,650m (par)", "fund; ultimate economic owner at purchase date not established", "HALAR02", "fact"),
     ("2004-09", "bank (new shares)", "Almex", "not established", "~KZT 5.9bn", "per the 2004 circular, Almex and Delta are affiliated through T. Kulibayev", "HAL04E", "fact"),
     ("2006-12-14", "Almex (existing shares)", "GDR buyers in London", "foreign investors", "$748m — seller's proceeds, not new bank capital", "—", "HAL06P", "fact"),
     ("2009-03/05", "bank (new shares)", "Samruk-Kazyna", "state", "KZT 60,000m", "state", "HAL09F", "fact"),
     ("2011-03-30", "Samruk-Kazyna", "bank (213m) and Almex (46.1m)", "bank — own funds; Almex — not established", "KZT 27,008m + 5,841m (second is a calculation)", "per the bank — T. and D. Kulibayev", "RNS110407", "fact"),
     ("2012-06/07", "Samruk-Kazyna", "bank (190m preferred)", "bank — own funds", "KZT 34,199m", "—", "RNS120705", "fact"),
    ]
EN_LEDGER = {
"G01": "259,064,909 common shares at ~KZT 104.03 (calculation)", "G02": "196,232,499 non-convertible preferred shares at KZT 168.4", "G03": "first Samruk-Kazyna deposit, to be used for capitalisation — same money as G01+G02, not added",
"G04": "second, long-term 3-year deposit for real-sector projects; rate not disclosed; repaid early on 18.06.2010", "G05": "real-sector lending and refinancing out of G04; no separate amount", "G06": "mortgage refinancing from Samruk-Kazyna funds; amount for Halyk not stated",
"G07": "Damu SME loan at 7.7% due 2016 (balance, note 20)", "G08": "no state guarantees found in documents read", "G09": "no distressed-asset sales to the state found in documents read", "G10": "Almex call option on 259,064,909 Samruk common shares at fixed KZT 126.8 (agreement of 15.01.2009); premium not stated",
"G11": "Almex option on 196,232,499 Samruk preferred shares (22.04.2009); price gives Samruk 9.5% p.a. incl. dividends; premium not stated", "G12": "bank buys part of option G10 from Almex", "G13": "bank buys option rights G11 from Almex", "G14": "preferred dividends for the year, to all holders; Samruk's share not shown",
"G15": "bank buys back 213,000,000 Samruk common shares at KZT 126.8", "G16": "Almex buys 46,064,909 Samruk common shares (calculation at KZT 126.8)", "G17": "150,000,000 preferred at KZT 179.94", "G18": "40,000,000 preferred at KZT 180.21",
"G19": "early repayment of deposit G04", "G20": "repayment to Damu (exchange report)", "G21": "customer accounts of Samruk-Kazyna and subsidiaries — ordinary deposits of state companies, not support", "G22": "balances of Samruk subsidiaries as credit institutions (likely incl. Damu)",
"G23": "bank's interest expense to the Samruk group for the year", "G24": "bank says it disbursed over KZT 154bn under government programmes in 2009 — gross lending, not state spending", "G25": "over KZT 140bn disbursed by June 2009 — interim figure of the same volume",
"G26": "preferred dividend KZT 11.52 per share for 2009 × 196,232,499 Samruk shares (calculation)", "G27": "KZT 14.08 per share for 2010 × Samruk shares (calculation)", "G28": "KZT 13.44 per share for 2011 × Samruk shares (calculation)",
"G29": "customer accounts of Samruk-Kazyna and subsidiaries at end-2010 (240,765 end-2011; 11,765 end-2012) — ordinary balances", "G30": "bank's interest expense to the Samruk group 2010–2012: 5,339 + 6,024 + 528", "G32": "bank buys back the remaining 6,232,399 Samruk preferred shares at KZT 200.28; 100 shares remain with Samruk", "G33": "mortgage refinancing programme: Halyk's line in the fund's table shows 24,000 and 20,500 (column labels not read)", "G34": "preferred dividend KZT 11.20 for 2012 × the 6,232,499 shares left with Samruk (calculation)", "G31": "Damu deposit of 25.02.2009 (subsequent event in the 2008 statements); same money as balance G07"}
EN_CAT = dict(zip(HS.CATS, ["direct capitalisation", "state deposits", "corporate loan refinancing", "mortgage programmes", "SME funding", "guarantees", "distressed-asset operations", "options and derivatives", "dividends", "share buy-backs", "repayments to the state", "state-company balances (not support)", "gross programme volumes"]))
EN_KIND = {"поток": "flow", "остаток": "balance"}
EN_DIR = {"гос → банк": "state → bank", "банк → гос": "bank → state", "гос → «Алмэкс»": "state → Almex", "«Алмэкс» → гос": "Almex → state", "банк → «Алмэкс»": "bank → Almex", "банк → все владельцы привилегированных акций": "bank → all preferred holders"}

def ledger_table(D, en=False):
    h = "| ID | Category | Kind | Direction | KZT m | Date | What | Source |\n|---|---|---|---|---|---|---|---|\n" if en else "| № | Категория | Вид | Направление | млн ₸ | Дата | Что | Источник |\n|---|---|---|---|---|---|---|---|\n"
    return h + "\n".join(f"| `{x['id']}` | {EN_CAT[x['category']] if en else x['category']} | {EN_KIND[x['kind']] if en else x['kind']} | {EN_DIR.get(x['direction'], x['direction']) if en else x['direction']} | {n(x['amount_kzt_m'], en)} | {x['date']} | {EN_LEDGER[x['id']] if en else x['what'] + ('. ' + x['note'] if x['note'] else '')} | {ev(x['source'])} |" for x in D["ledger"])

def ru():
    D = L("halyk_state_relations"); E = D["economics"]; C = L("counterfactuals"); P = D["participants"]; G = D["gap_259"]; M = L("bank_mechanism_matrix"); T = L("eurasian_bank_track"); F = L("capital_flow_graph")
    d = D["decree_644"]; bs = C["buyback_split"]; I = D["interested_parties"]
    ops = "\n".join(f"| {a} | {b} | {c} | {d_} | {e} | {f} | {ev(s)} | {t} |" for a, b, c, d_, e, f, s, t in _ops())
    pre = "\n".join(f"| {x['indicator']} | {x['date']} | {n(x['value'])} {x['unit']} | {ev(x['source'])} | {x['note'] or ''} |" for x in D["before_support"])
    post = "\n".join(f"| {x['indicator']} | {x['date']} | {n(x['value'])} {x['unit']} | {ev(x['source'])} | {x['note'] or ''} |" for x in D["after_support"])
    part = "\n".join(f"| {p['party']} | {'; '.join(f'{a}: {n(v)}' for a, v in p['documented']) or '—'} | {n(p['net_equity_cash'])} | {p['still_holds']} | {'; '.join(p['unknown'])} |" for p in P)
    sens = "\n".join(f"| {int(r['rate']*100)}% | {n(r['npv_common'])} | {n(r['npv_pref_without_dividends'])} |" for r in E["sensitivity"])
    grid = "\n".join(f"| {g['spread_pp']} п. п. | {n(g['subsidy'])} |" for g in E["deposit"]["grid"])
    cf = "\n".join(f"| {int(s['block_discount']*100)}% | {n(s['price'])} | {n(s['state_extra'])} | {n(s['option_value_bank_part'])} | {n(s['bank_paid_for_option'])} |" for s in C["scenarios"])
    opt = "\n\n".join(f"**{o['id']}. {o['agreement']}.** Базовый актив: {o['underlying']}. Выдал: {o['grantor']}; держатель: {o['holder']}. Цена: {o['strike']}. Премия: {'не установлена' if o['premium'] is None else o['premium']}. Исполнение: {o['exercise']}. Цена входа фонда: {o['state_cost_basis']}. Источники: {', '.join(ev(s) for s in o['sources'])}.\n\nНе установлено: " + "; ".join(o["unknown"]) + "." for o in D["options"])
    mat = "| Банк | " + " | ".join(M["mechanisms"]) + " |\n|" + "---|" * (len(M["mechanisms"]) + 1) + "\n" + "\n".join(f"| {b['bank']} | " + " | ".join(b["cells"][m] for m in M["mechanisms"]) + " |" for b in M["banks"])
    trk = "\n".join(f"| {x['date']} | {x['what']} | {x['claim_type']} | {ev(x['source'])} |" for x in T["steps"])
    off = "\n".join(f"| {x['name']} | {x['jurisdiction']} | {x['status']} |" for x in T["offshore_holders"])
    roles = "\n".join(f"| {r['year']} | {r['event']} | {n(r['amount'])} | {r['financier']} | {r['acquirer']} | {r['risk']} | {r['owner_after']} | {r['income']} | {n(r['returned_to_state'])} | {ev(r['source'])} |" for r in F["roles"])
    ns = "\n".join(f"- `{x['item']}` не складывается с `{x['overlaps']}`: {x['why']}." for x in D["not_summed"])
    rd = "\n".join(f"| {lk(x['source'])} | {x['read_as']} | {x['locator']} |" for x in D["reading_status"])
    gq = "\n".join(f"- {t} ({ev(s)})" for t, s in G["observations"]); gc = "\n".join(f"{i}. {c}" for i, c in enumerate(G["candidates"], 1))
    oq = "\n".join(f"| {a} | {b} | {c} |" for a, b, c in HS.OPEN4)
    return f"""# Народный банк: история капитала и отношения с государством, 1991–2015

{HEAD}

English version: [HALYK_CAPITAL_HISTORY_EN.md](HALYK_CAPITAL_HISTORY_EN.md). Раздел о приватизации 1993–2006 годов с полной цепочкой собственников — [HALYK_PRIVATIZATION.md](HALYK_PRIVATIZATION.md).

## Главное
1. **Государство вернуло вложенное с доходом.** Фонд вложил в акции 60 000 млн ₸ и к 2014 году получил обратно {n(60000 + P[0]['net_equity_cash'])} млн ₸ (факт по сумме платежей, без дивидендов); у него осталось 100 привилегированных акций. С рассчитанными дивидендами — ещё {n(P[0]['calculated_dividends'])} млн ₸. По простым акциям доход — {n(P[0]['gain_common'])} млн ₸, ≈{n(E['irr_common'])}% годовых (расчёт). Euromoney пишет о 15,75% — расхождение не объяснено. Если верна оценка Troika Dialog (цена выкупа на 66% ниже рынка), продажа на рынке дала бы фонду больше — это контрфакт, раздел 8.
2. **Опционы принадлежали не банку, а контролирующему акционеру.** «Алмэкс» получил их в январе и апреле 2009 года, а в 2011 и 2012 годах продал банку за 12 867 и 7 114 млн ₸ — всего 19 981 млн ₸ (факт). Платил ли «Алмэкс» премию фонду, в прочитанных документах не сказано.
3. **Чистый итог по деньгам (только задокументированное):** государство +{n(P[0]['net_equity_cash'])}, банк {n(P[1]['net_equity_cash'])}, «Алмэкс» +{n(P[2]['net_equity_cash'])} млн ₸ (расчёт). Банк заплатил больше, чем получил, но выкупил собственные акции ниже рынка — это выгода оставшихся акционеров, а не поток денег.
4. **Валовые 154 млрд ₸ — не государственные расходы.** Это объём кредитов, выданных банком по программам в 2009 году. Депозит 60 млрд ₸ возвращён досрочно в июне 2010 года. Ставки по нему не раскрыты, поэтому субсидия по депозиту дана сеткой, а не числом.
5. **Аблязов в 1998 году был представителем государства на собрании акционеров** (п. 3 постановления № 644). Это должность, а не участие в покупке акций; второго в прочитанных документах нет.
6. **Расхождение 259 млн ₸ не разрешено.** Найдены три наблюдения из отчётности 2012 года и четыре возможных объяснения; ни одно не выбрано.

## 1. Приватизация: постановление № 644 от 06.07.1998 (факт, {ev(d['source'])})
- **Представитель государства:** {d['state_representative']}.
- **Первый этап:** {d['stage1']}.
- **Минимальная доля государства:** {d['state_floor']}.
- **Второй этап:** {d['stage2']}.
- **В тексте нет:** {', '.join(d['not_in_text'])}.
- **Связанные акты:** {'; '.join(d['related'])}.
- {d['note']}

### Ранняя история: от отделения Сбербанка к приватизации
| Дата | Что | Источник | Вид |
|---|---|---|---|
{chr(10).join(f"| {x['date']} | {x['what']} | {ev(x['source'])} | {x['type']} |" for x in D['early_history'])}

Воспоминания бывших руководителей банка (класс D) записаны отдельно и не заменяют документы. Аналитик биржи в 2001 году писал, что цена аукциона (≈337 ₸ за акцию) почти втрое выше цен, по которым частные покупатели приобретали акции раньше (100–120 ₸); это наблюдение, а не вывод о нарушении.

## 2. Операции с акциями: кто продал, кто купил, на чьи деньги

| Дата | Продавец | Покупатель | Источник денег | Сумма | Конечный бенефициар | Источник | Вид |
|---|---|---|---|---|---|---|---|
{ops}

Размещение расписок 2006 года: $748 млн — выручка продавца («Алмэкса»), а не новый капитал банка. Новые акции банк выпускал отдельно; эти суммы не складываются.

## 3. Полный баланс отношений с государством, 2009–2012
Потоки (движение денег на дату) и остатки (сумма на балансе на дату) не складываются. Валовые объёмы программ — не расход государства.

{ledger_table(D)}

### Что нельзя складывать
{ns}

## 4. Банк накануне поддержки и после неё
Данные на конец 2008 года — из сравнительных колонок отчётности за 2009 год; отдельная отчётность за 2008 год не прочитана.

| Показатель | Дата | Значение | Источник | Примечание |
|---|---|---|---|---|
{pre}

**После поддержки:**

| Показатель | Дата | Значение | Источник | Примечание |
|---|---|---|---|---|
{post}

## 5. Опционы 2009–2012 годов
{opt}

### Должности и даты сделок
{I['statement']} ({ev(I['source'])}).

| Дата | Событие | Источник |
|---|---|---|
{chr(10).join(f"| {t['date']} | {t['what']} | {ev(t['source'])} |" for t in I['timeline'])}

{I['conclusion']}

**У других банков:** {'; '.join(f"{x['bank']} — {x['item']}: {x['status']}" for x in D['other_banks'])}.

### Расхождение {n(G['difference'])} млн ₸
Уплачено: опцион {n(G['paid']['option'])} + июнь {n(G['paid']['june'])} + июль {n(G['paid']['july'])} = {n(G['paid']['total'])} млн ₸ (расчёт). Учтено в колонке собственных акций: {n(G['recorded_treasury_column'])} млн ₸ (факт).

Наблюдения:
{gq}

Возможные объяснения (гипотезы, ни одно не выбрано):
{gc}

{G['verdict']}

### Цены выхода фонда и цены для других держателей
| Дата | Операция | Цена, ₸ | Источник |
|---|---|---|---|
{chr(10).join(f"| {x['date']} | {x['what']} | {x['price'] if isinstance(x['price'], str) else n(x['price'])} | {ev(x['source'])} |" for x in D['exit_prices'])}

{D['exit_note']}

## 6. Деньги по участникам (млн ₸)
| Участник | Задокументировано | Чистый итог | Что осталось | Не раскрыто |
|---|---|---|---|---|
{part}

## 7. Экономическая стоимость поддержки (расчёт)
{E['note']}

Доходность фонда по простым акциям: {n(E['irr_common'])}% годовых. По привилегированным без дивидендов — {n(E['irr_pref_without_dividends'])}%; с рассчитанными дивидендами — {n(E['irr_pref_with_dividends'])}%; по условиям опциона — {n(E['contractual_pref_return'])}%. {E['pref_check']} Рассчитанные дивиденды фонду за 2009–2011 годы — {n(P[0]['calculated_dividends'])} млн ₸ (в чистый итог раздела 6 не включены: это расчёт, а не прочитанный платёж).

**Чувствительность к альтернативной стоимости капитала** (чистая приведённая стоимость для фонда, млн ₸):

| Ставка | Простые акции | Привилегированные, без дивидендов |
|---|---|---|
{sens}

При ставке выше ≈10% вложение в простые акции не окупило альтернативную стоимость. С дивидендами по привилегированным акциям: {'; '.join(f"{int(r['rate']*100)}% — {n(r['npv'])}" for r in E['sensitivity_pref_with_dividends'])} млн ₸.

**Депозит 60 млрд ₸ на {n(E['deposit']['years'])} года.** {E['deposit']['note']}

| Разница ставок | Субсидия, млн ₸ |
|---|---|
{grid}

{E['risk_note']}

## 8. Контрфактические сценарии (не факты)
{C['note']} Цена рынка: {C['market_price_basis']}.

**Продажа госпакета простых акций по рынку вместо исполнения опциона:**

| Скидка за размер пакета | Цена, ₸ | Государство получило бы дополнительно, млн ₸ | Стоимость части опциона банка, млн ₸ | Банк заплатил за неё, млн ₸ |
|---|---|---|---|---|
{cf}

**{C['no_option']['name'].capitalize()}.** {C['no_option']['text']}

**{C['market_funding']['name'].capitalize()}.** {C['market_funding']['text']}

**{bs['name'].capitalize()}.** Выгода оставшихся акционеров за вычетом платежа «Алмэксу»: {n(bs['remaining_holders_gain'])} млн ₸; доля «Алмэкса» {n(bs['almex_share'])}% — {n(bs['almex_part'])} млн ₸, миноритариев {n(bs['minority_share'])}% — {n(bs['minority_part'])} млн ₸. {bs['note']}

**Кто выиграл (сводка, без оценки законности):**
1. Государство — вернуло деньги с доходом ≈10% годовых по простым акциям; недополучило разницу с рынком, если считать по оценке Troika.
2. Банк — получил капитал в кризис; потом заплатил больше, чем получил ({n(P[1]['net_equity_cash'])} млн ₸).
3. Контролирующий акционер — +{n(P[2]['net_equity_cash'])} млн ₸ деньгами и рост доли голосов с 54,1% до 69,3%, а по заявлению банка — до 90,28% голосующих у Кулибаевых.
4. Миноритарии — косвенно: несут часть платежа «Алмэксу», получают часть выгоды выкупа ниже рынка (расчёт выше).
5. Заёмщики — получили кредиты по программам; ставки и судьба кредитов не раскрыты.

## 9. Граф движения капитала по годам
Отдельно от графа собственности: стрелка — платёж. Файл данных — `data/history/capital_flow_graph.json`; на странице — режим «Капитал».

| Год | Операция | млн ₸ | Финансировал | Приобрёл | Нёс риск | Владел после | Получил доход | Вернули государству | Источник |
|---|---|---|---|---|---|---|---|---|---|
{roles}

## 10. Евразийский банк и активы ENRC: датированная цепочка
| Дата | Что | Вид | Источник |
|---|---|---|---|
{trk}

Дата данных таблицы Всемирного банка (опубликована в 2002 году) **не установлена**. Сообщение июня 2000 года — слова стороны, не реестр.

**Держатели 2004–2005 годов, которых нельзя отождествлять с бенефициарами:**

| Держатель | Юрисдикция | Что найдено |
|---|---|---|
{off}

## 11. Сравнение банков по механизмам
{mat}

{M['verdict']}

## 12. Что прочитано и как (этот проход)
| Источник | Как прочитан | Что именно |
|---|---|---|
{rd}

## 13. Нерешённые вопросы
| Вопрос | Где искать | Что покажет |
|---|---|---|
{oq}
"""

def en():
    D = L("halyk_state_relations"); E = D["economics"]; C = L("counterfactuals"); P = D["participants"]; G = D["gap_259"]; F = L("capital_flow_graph")
    bs = C["buyback_split"]
    ops = "\n".join(f"| {a} | {b} | {c} | {d_} | {e} | {f} | {ev(s)} | {t} |" for a, b, c, d_, e, f, s, t in _ops_en())
    sens = "\n".join(f"| {int(r['rate']*100)}% | {n(r['npv_common'], 1)} | {n(r['npv_pref_without_dividends'], 1)} |" for r in E["sensitivity"])
    grid = "\n".join(f"| {g['spread_pp']} pp | {n(g['subsidy'], 1)} |" for g in E["deposit"]["grid"])
    cf = "\n".join(f"| {int(s['block_discount']*100)}% | {n(s['price'], 1)} | {n(s['state_extra'], 1)} | {n(s['option_value_bank_part'], 1)} | 12,867 |" for s in C["scenarios"])
    pre = {x["indicator"]: x["value"] for x in D["before_support"]}; post = {x["indicator"]: x["value"] for x in D["after_support"]}
    return f"""# Halyk Bank: capital history and relations with the state, 1991–2015

{HEAD_EN}

Russian version (primary, with full tables): [HALYK_CAPITAL_HISTORY.md](HALYK_CAPITAL_HISTORY.md). Data: `data/history/halyk_state_relations.json`, `capital_flow_graph.json`, `counterfactuals.json`, `bank_mechanism_matrix.json`.

## Key findings
1. **The state got its money back with a return.** Samruk-Kazyna invested KZT 60,000m in shares and by 2014 received KZT {n(60000 + P[0]['net_equity_cash'], 1)}m back (fact, sum of payments, excluding dividends); it retains 100 preferred shares. Calculated dividends add KZT {n(P[0]['calculated_dividends'], 1)}m. On common shares the gain was KZT {n(P[0]['gain_common'], 1)}m, about {E['irr_common']}% a year (calculation). Euromoney reported 15.75% a year; the gap is unexplained. If Troika Dialog's estimate (buy-back price 66% below market) is right, a market sale would have yielded more — a counterfactual, section 7.
2. **The options belonged to the controlling shareholder, not to the bank.** Almex received them in January and April 2009 and sold them to the bank in 2011 and 2012 for KZT 12,867m and 7,114m — KZT 19,981m in total (fact). Whether Almex paid the state a premium is not stated in any document read.
3. **Net cash, documented items only:** state +{n(P[0]['net_equity_cash'], 1)}, bank {n(P[1]['net_equity_cash'], 1)}, Almex +{n(P[2]['net_equity_cash'], 1)} KZT m (calculation). The bank paid out more than it received, but bought back its own shares below market — a gain to remaining shareholders, not a cash flow.
4. **The gross KZT 154bn is not state spending.** It is the volume of loans the bank disbursed under programmes in 2009. The KZT 60bn deposit was repaid early in June 2010. Its rate is not disclosed, so the deposit subsidy is shown as a grid, not a number.
5. **In 1998 M. Ablyazov was the government's representative at the shareholders' meeting** (Decree No. 644, point 3). This is an office, not participation in buying shares; no document read shows the latter.
6. **The KZT 259m gap is unresolved.** Three observations from the 2012 statements and four possible explanations are recorded; none is chosen.

## 1. Privatisation framework: Decree No. 644 of 6 July 1998 (fact, {ev('P644')})
- The state keeps control during 1998–2001: at least two thirds (Q3 1998), then half plus one share (Q4 1998–1999), then one third (2000); for 2001 the government decides.
- Stage 1: open joint-stock company; capitalisation of pre-1998 profit (KZT 1,010.7m); new issue of KZT 1,311.9m par, of which KZT 301.2m par sold to a domestic investor by tender; about 10% of the state stake sold on the exchange.
- Stage 2: a new issue in 2000, preferably as one block to one investor; the remaining state stake sold in 2000–2001 on domestic and international markets, the method chosen to maximise proceeds.
- Not in the text: composition of the tender commission, valuation method, buyer conditions beyond the tender, any pension-fund role.

### Early history
- 1994 (memoir of the 1994–1997 CEO, grade D): about 4,000 branches; KZT 5m on the correspondent account against assets of nearly KZT 8bn; about 60% of loans non-performing.
- 4 July 1995, Cabinet Decree No. 916 (grade B): the government owns all shares; premises transferred to the bank with revaluation as a state contribution to charter capital; KZT 450m of provisions approved for doubtful 1992–1994 loans.
- 1 December 1999: a closed tender sold 16.7% to the Asia-Invest consortium; before it the state held 80%, depositors 10%, Delta LLP 10%.
- 20 November 2001: the 33.33% block (18,075,334 shares) sold at auction for $41m, ~KZT 337 per share, while earlier private buyers had paid KZT 100–120 (exchange analyst, grade C). Starting prices reported for the 2001 rounds differ (KZT 2.12bn; ~$17.5m; $35m) — kept as a conflict.
- November 2001: an exchange review attributes a drop in the currency market to banks' money being diverted to the auction (which banks and how much is not stated).
- 1 January 2002 (share prospectus, grade A): a director of Delta LLP sat on the bank's board, and a deputy chairman's biography lists work as a financial expert at Almex. These are governance links, not proof of a common owner; the owners of the LLPs are not disclosed.
- January 2002: the consortium resold the block to Agys, Dakot, Karat 24 and Tara-Invest (equal shares) and ATFB (0.4%); the stated reason was the bank's plan to raise KZT 3.5bn of capital in 2002. The resale price is not stated in any document; a 2023 memoir of the 2000–2002 CEO says "at the same price".
- End-2003 (grade A): loans to related parties fell to KZT 1,841m from KZT 14,774m a year earlier; Almex held 43.71%. The 2004 statements give KZT 4,622m for end-2003 on a basis including KazMunayGas — kept as a conflict.
- 2011–2012: related-party deals are for the board of directors (5 of 7 independent in 2011); no board decision on the option purchases was found. The 2012 press release states the preferred-share option ran until 2014.

## 2. Share transactions: seller, buyer, source of money

| Date | Seller | Buyer | Source of money | Amount | Ultimate beneficiary | Source | Type |
|---|---|---|---|---|---|---|---|
{ops}

The 2006 GDR placement: $748m was the seller's (Almex's) proceeds, not new capital for the bank.

## 3. Full ledger of relations with the state, 2009–2012
Flows (money moving on a date) and balances (amount on the balance sheet on a date) are never added together. Gross programme volumes are not state spending.

{ledger_table(D, True)}

## 4. The bank before and after support
End-2008 (from comparative columns of the 2009 statements): Tier 1 {pre['капитал первого уровня, Базель']}%, total capital {pre['достаточность капитала всего, Базель']}%, impairment allowance {pre['резервы на обесценение / кредиты брутто']}% of gross loans, cash KZT {n(pre['денежные средства и эквиваленты'], 1)}m. End-2009: Tier 1 {post['капитал первого уровня, Базель']}%, total {post['достаточность капитала всего, Базель']}%, allowance {post['резервы на обесценение / кредиты брутто']}%, loans 90+ days overdue {post['просрочка свыше 90 дней']}% (1 Jan 2010).

## 5. The 2009–2012 options
- **O1** — agreement of 15.01.2009 between Almex and Samruk-Kazyna on 259,064,909 common shares at a fixed KZT 126.8 (the state had paid ~KZT 104.03). Exercised on 30.03.2011: the bank bought 213m shares using the part of the option it had bought from Almex; Almex bought 46.1m.
- **O2** — agreement of 22.04.2009 on 196,232,499 preferred shares; the price gives Samruk 9.5% a year over the holding period including dividends. The bank exercised it on 190m shares in June–July 2012; 6,232,499 remain with Samruk.
- **Not established:** any premium paid to the state; how KZT 126.8 was set; who approved the bank's purchases of the options and whether interested parties voted; any independent valuation.
- **Offices and transaction dates (fact; no finding of wrongdoing):** note 35 of the 2012 statements says the group's ultimate shareholder, T. Kulibayev, held positions at Samruk-Kazyna and its subsidiaries until late 2011 – early 2012. Contemporaneous reports: deputy chairman of the fund's management board from October 2008, chairman from 12 April 2011, dismissed on 26 December 2011. The option agreements (January and April 2009) and the first exercise (30 March 2011) fall within his tenure; the second exercise (June–July 2012) after it. The March 2011 announcement says the transfer required approval by the corporate bodies of Almex and the bank; who approved and whether interested parties voted is not established.
- **Other banks:** a similar option is documented only for Kazkommertsbank, where Samruk also placed part of its shares in trust with voting rights with the major shareholders; in the 2014 buy-back the major shareholders did not take part. BTA: none (nationalised). Alliance: the seller of 76% expressly had no buy-back right.
- **The KZT {n(G['difference'], 1)}m gap:** payments total KZT {n(G['paid']['total'], 1)}m against KZT {n(G['recorded_treasury_column'], 1)}m in the treasury-share column. The 2012 equity statement shows further amounts of (227) and (45) in share-capital columns; the half-year statement records KZT 32,404m against KZT 34,105m paid for the June leg. Candidate explanations (none chosen): a liability component of the preferred shares; unexercised rights on 6.23m shares (≈KZT 226m, close but not equal); transaction costs; a reclassification between equity columns.

**Exit prices.** Samruk bought preferred shares at KZT 168.4 (2009) and sold them to the bank at 179.94–180.21 (2012) and 200.28 (2014); the bank offered other preferred holders 140–145 (Nov 2011) and bought from them at 140 (2015). On preferred shares the state exited above the price offered to others; on common shares (126.8) below the market estimate. A single verdict that "the state sold cheaply" does not fit both deals.

## 6. Economic cost of support (calculation)
Common-share IRR to the state: {E['irr_common']}%. Preferred, excluding dividends: {E['irr_pref_without_dividends']}%; with dividends calculated from the per-share rates in note 22 (KZT 11.52, 14.08, 13.44; payment dates assumed 1 June) and the remaining 6.23m shares at KZT 180.21: {E['irr_pref_with_dividends']}% — consistent with the contractual 9.5%. This supports the dividend calculation but does not prove the payments. Calculated dividends to Samruk 2010–2012: KZT {n(P[0]['calculated_dividends'], 1)}m (not included in net cash above).

| Opportunity cost | NPV common, KZT m | NPV preferred excl. dividends, KZT m |
|---|---|---|
{sens}

Deposit of KZT 60bn for {E['deposit']['years']} years; both the paid and the market rate are undisclosed:

| Rate spread | Subsidy, KZT m |
|---|---|
{grid}

## 7. Counterfactuals (not facts)
Market price assumption: ~KZT 373 per share, back-calculated from Troika Dialog's statement that KZT 126.8 was a 66% discount to the GDR price; the exchange price on the date was not read.

| Block discount | Price, KZT | Extra to the state, KZT m | Value of the bank's part of the option, KZT m | Bank paid Almex, KZT m |
|---|---|---|---|---|
{cf}

Buy-back below market, split by stake after the buy-back: remaining holders gain KZT {n(bs['remaining_holders_gain'], 1)}m net of the payment to Almex; Almex {bs['almex_share']}% → KZT {n(bs['almex_part'], 1)}m; minorities {bs['minority_share']}% → KZT {n(bs['minority_part'], 1)}m. No market-funding scenario is computed: no price for a private placement in March–May 2009 is available.

## 8. Comparative view of banks
Documents support the hypothesis that banks were one mechanism of concentrating industrial property only partly and unevenly: share purchases on borrowed money are established by an English court for BTA (2008); a pledge of shares rests on a regulator's statement for one Halyk block (2001); state support followed by restored private control is documented for Halyk and partly Kazkommertsbank. Nothing comparable was found for Temirbank, ATF, CenterCredit or Eurasian Bank, and mechanisms found in one bank are not transferred to others. Contrary evidence: in 2004 Eurasian Bank held no stakes of 10% or more; Kazchrome's 2004 holders were offshore companies, not the bank.

## 9. Eurasian Bank and ENRC assets
June 2000: the bank's chairman told Reuters the bank held stakes in Aluminium of Kazakhstan, Kazchrome, SSGPO and EEC (party statement). The date of the data in the World Bank table published in 2002 is not established. October 2004: Kazchrome's holders were the State Property Committee 31.37%, Perfetto Investments B.V. 26.37%, Dauphin Associates 17.5%, Hillford Investment 7%. January 2005: SSGPO's largest holder was a trust company with 58.89%. January 2006: Eurasian Bank was 100% owned by Eurasian Financial-Industrial Company. Registered holders are not identified with beneficial owners; no register entries for the offshore holders were found.

## 10. Capital-flow graph
A separate graph of payments (not ownership) by year, with who financed, who acquired, who bore the risk, who owned afterwards, who received income and what was returned to the state: `data/history/capital_flow_graph.json`, and the «Капитал» mode of the interactive page. {len(F['edges'])} documented edges.

## 11. Open questions
Assets inherited from USSR Sberbank; the 1998 tender commission and valuation; why the consortium resold the 33.33% block within a month; owners of Delta, Asia-Invest, Agys, Dakot, Karat-24 and Tara Invest; the full option agreements and corporate approvals; deposit and mortgage-programme rates; the KZT 154.2bn breakdown; dividends paid to Samruk; the date of the World Bank table; owners of Perfetto, Dauphin and Hillford; the fate of the remaining 6.23m preferred shares in 2013–2015.
"""
FILES4 = lambda: {O/"HALYK_CAPITAL_HISTORY.md": ru, O/"HALYK_CAPITAL_HISTORY_EN.md": en}
