"""Отчёт пятого прохода: семейства зарубежных источников (русская и английская версии)."""
import foreign_sources as FS
import banks3 as B3
def bind(g): globals().update({k: g[k] for k in ("SRC", "O", "L", "lk")})
ev = lambda s: f"{lk(s)} ({B3.CLS(s)})"
HEAD = "Пятый проход, 18.12.2026. Предварительно, открыто для независимой проверки. Факты, позиции сторон и указатели из утечек помечены раздельно."
CROSS = [
 ("Держатели «Казхрома» 2004 года", "отчёт эмитента на KASE: Dauphin Associates 17,5%, Hillford Investment 7% (Багамы)", "база ICIJ: две багамские компании с этими названиями зарегистрированы в один день, 19.05.1999; Hillford исключена из реестра в 2007 году", "юрисдикция и названия совпадают; тождество и владельцы не установлены"),
 ("Лидер консорциума, купившего 33,33% Народного банка в 2001 году", "сообщения KASE: консорциум во главе с Мангистаумунайгазом", "EIA (США) и KASE: 60% Мангистаумунайгаза с 1997 года у Central Asia Petroleum — индонезийской группы, зарегистрированной на Британских Виргинских островах", "иностранная компания стояла над лидером консорциума; кто финансировал покупку пакета банка, не установлено"),
 ("Приватизация через управление по контрактам", "постановления и сообщения 1995–1998 годов", "Всемирный банк (2001): контракты доставались в основном казахстанским компаниям, иногда без тендера и в тайне", "независимая оценка подтверждает непрозрачность механизма в целом, но не называет участников"),
 ("Нефтяные сделки 1995–1999 годов", "казахстанские сообщения о продаже долей иностранным компаниям", "суд США: позиция обвинения о выплатах из вознаграждений консультанта на швейцарские счета; признан только налоговый пункт; около $84 млн возвращено через фонд BOTA", "движение денег по названным счетам задокументировано; вывод о вине конкретных чиновников судом не сделан"),
 ("Кто стоит за «Алмэксом»", "отчётность банка с 2009 года: «конечный контроль» Кулибаевых", "облигационный проспект для иностранных инвесторов (2006, с. 116): Т. Кулибаев с семьёй — бенефициарный владелец 100% «Алмэкса»; там же — нарушение предела кредитов одной связанной стороне в марте 2003 года, устранённое в 2004", "заявление эмитента на дату проспекта; хранится как бенефициарный контроль, не как запись реестра"),
 ("Владельцы Казкоммерцбанка в 1990-х", "казахстанские сообщения о «частных инвесторах»", "IFC (1999): 62% у руководства банка, 32% у западных фондов через ADR после размещения 1997 года", "имена руководителей-владельцев в документе IFC не названы"),
 ("Владельцы ТуранАлема в 2001 году", "сообщения биржи о консорциуме 1998 года", "изложение облигационного проспекта 2001 года: четыре из семи крупных держателей записаны через доверительных управляющих; компании группы «Астана Холдинг» — 30,73%", "доверительное управление записано отдельно от владения"),
 ("Роль АТФ Банка в приватизации Народного банка", "сообщения биржи 2001–2002 годов", "проспект банка 2006 года для иностранных инвесторов (с. 45): АТФ Банк (бывший Алматинский торговый банк) — участник консорциума тендера 1999 года и покупатель перепроданного пакета в 2001 году; по сообщению биржи он же был консультантом победителя аукциона 2001 года", "один банк в трёх ролях подряд; вывода о нарушении нет — нужны договоры консультирования и купли-продажи"),
 ("Реабилитационный банк 1995–1998 годов", "постановление № 656 и поправки: 21 предприятие по п. 1; в редакции 1996 года — 17 строк, в том числе «Карагандауголь», Белогорский ГОК, Иртышский полиметаллический комбинат, «Кустанайасбест»; выход из перечня, как правило, — передача госпакета на продажу", "пересказ отчёта Всемирного банка 1995 года: 45 крупнейших должников, в основном металлургия и горная добыча; к 1998 году — 14 реструктурированы или ликвидированы", "21 против 45 не сходится; крупнейшие комбинаты в прочитанных редакциях перечня не названы"),
 ("Расследование SFO против ENRC", "—", "SFO закрыла дело в августе 2023 года из-за недостатка допустимых доказательств; суд признал нарушения со стороны самой SFO; спор урегулирован в 2025 году", "обвинения против ENRC судом по существу не рассматривались"),
 ("Владение Kazakhmys PLC", "отчёты компании", "Companies House: KCC International PLC создана 15.07.2004 и переименована в 2005; по заявлению компании, Cuprum Holding B.V. контролируется лихтенштейнским трастом", "цепочка «траст → нидерландская компания → английская компания» записана как доверительное управление, не владение"),
]
CROSS_EN = [
 ("Kazchrome's 2004 holders", "issuer report on KASE: Dauphin Associates 17.5%, Hillford Investment 7% (Bahamas)", "ICIJ database: two Bahamian companies with these names were incorporated on the same day, 19 May 1999; Hillford was struck off in 2007", "names and jurisdiction match; identity and owners not established"),
 ("Leader of the consortium that bought 33.33% of Halyk in 2001", "KASE reports: a consortium led by Mangistaumunaigas", "US EIA and KASE: 60% of Mangistaumunaigas held since 1997 by Central Asia Petroleum, an Indonesian group registered in the BVI", "a foreign company stood above the consortium leader; who financed the bank-stake purchase is not established"),
 ("Privatisation through management contracts", "decrees and reports 1995–1998", "World Bank (2001): contracts went mostly to Kazakh firms, sometimes without tender and confidentially", "an independent evaluation confirms the opacity of the mechanism, without naming participants"),
 ("Oil transactions 1995–1999", "Kazakh reports of stake sales to foreign companies", "US court: the prosecution's case on payments from consultant fees to Swiss accounts; only a tax count was admitted; ~$84m returned via the BOTA Foundation", "money movements through named accounts are documented; no court finding of guilt of specific officials"),
 ("Who stands behind Almex", "bank statements from 2009: 'ultimately controlled' by the Kulibayevs", "2006 notes offering circular for foreign investors (p. 116): T. Kulibayev with family beneficially owns 100% of Almex; also a March 2003 breach of the single related-party lending limit, cured in 2004", "issuer statement at the prospectus date; stored as beneficial control, not a register entry"),
 ("Owners of Kazkommertsbank in the 1990s", "Kazakh reports of 'private investors'", "IFC (1999): 62% held by the bank's management, 32% by Western funds via ADRs after the 1997 offering", "the management owners are not named by IFC"),
 ("Owners of TuranAlem in 2001", "exchange reports on the 1998 consortium", "summary of the 2001 bond prospectus: four of seven large holders registered through trustees; Astana Holding group companies held 30.73%", "trust management kept separate from ownership"),
 ("ATF Bank's role in Halyk's privatisation", "exchange reports 2001–2002", "Halyk's 2006 prospectus (p. 45): ATF Bank (formerly Almaty Merchant Bank) was in the 1999 tender consortium and among the buyers of the resold block in 2001; per the exchange it was also adviser to the 2001 auction winner", "one bank in three successive roles; no finding of wrongdoing — advisory and sale contracts are needed"),
 ("Rehabilitation Bank 1995–1998", "Decree 656 and amendments: 21 enterprises per para. 1; 17 lines in the 1996 version, incl. Karagandaugol, Belogorsk GOK, Irtysh Polymetallic, Kustanayasbest; leaving the list usually meant the state block went to sale", "summary of the 1995 World Bank appraisal: 45 largest debtors, mostly metallurgy and mining; by 1998, 14 restructured or liquidated", "21 vs 45 does not reconcile; the largest combines are not named in the versions read"),
 ("SFO investigation of ENRC", "—", "SFO closed the case in August 2023 for insufficient admissible evidence; the court found misconduct by the SFO itself; settled in 2025", "the allegations against ENRC were never tried on the merits"),
 ("Ownership of Kazakhmys PLC", "company reports", "Companies House: KCC International PLC incorporated 15 July 2004, renamed in 2005; per the company, Cuprum Holding B.V. is controlled by a Liechtenstein trust", "the chain trust → Dutch company → English company is recorded as trust control, not ownership"),
]
def ru():
    D = L("foreign_source_families")
    fam = "\n".join(f"| {f['name']} | {len(f['sources'])} | {f['can_show']} | {f['cannot_show']} | {f['grading']} |" for f in D["families"])
    rules = "\n".join(f"{i}. {r}" for i, r in enumerate(D["rules"], 1))
    cross = "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in CROSS)
    sw = "\n".join(f"| {c['case']} | {c['opened']} | {c['status']} | {c['what']} | {', '.join(ev(s) for s in c['sources'])} |" for c in D["swiss_cases"])
    mfi = "\n".join(f"- {x['finding']} ({ev(x['source'])})" for x in D["mfi_findings"])
    foia = "\n".join(f"- {x['finding']} ({ev(x['source'])})" for x in D["foia"])
    nr = "\n".join(f"| {x['jurisdiction']} | {x['what']} | {x['why']} |" for x in D["not_reached"])
    Q = [c for c in L("historical_claims") if c["source"] in FS.SRC9]
    cl = "\n".join(f"| `{c['id']}` | {c['event_date'] or '—'} | {c['buyer']} | {c['claim_type']} | {ev(c['source'])} | {c['note']} |" for c in Q)
    return f"""# Зарубежные источники: семейства, правила и первые результаты

{HEAD}

English version: [FOREIGN_SOURCE_FAMILIES_EN.md](FOREIGN_SOURCE_FAMILIES_EN.md).

## Зачем
Первоначальное накопление шло через приватизацию и иностранные компании, поэтому значительная часть следов осталась за пределами Казахстана: в условиях кредитов международных организаций, в проспектах лондонских размещений, в иностранных реестрах, в американских и английских судах. Эти документы независимы от казахстанских и позволяют проверить их с другой стороны.

## Главное
1. **Держатели «Казхрома» 2004 года — реальные багамские компании с общей датой регистрации.** В базе ICIJ Dauphin Associates Limited и Hillford Investment Corp. зарегистрированы на Багамах в один день — 19 мая 1999 года. Владельцы не указаны, и тождество с держателями «Казхрома» не доказано: это указатель из утечки.
2. **Над лидером консорциума, купившего госпакет Народного банка, стояла иностранная компания.** 60% Мангистаумунайгаза с 1997 года принадлежали Central Asia Petroleum — индонезийской группе с регистрацией на Британских Виргинских островах. Договор о её покупке предусматривал зачёт налогов компании на 9,85 млрд ₸.
3. **Суд США задокументировал движение денег от нефтяных сделок на швейцарские счета, но не вину чиновников.** В обвинении — более $78 млн, затем более $84 млн неназванным высокопоставленным лицам; подсудимый признал только налоговый пункт. Около $84 млн, замороженных в 1999 году, вернулись в Казахстан через фонд BOTA.
4. **Швейцарское расследование 2010 года закрыто.** Его открыли по заявлению группы граждан, примерно через три года закрыли, все меры отменены. Это не вывод о вине.
5. **Всемирный банк сам признал непрозрачность приватизации по контрактам управления**, но не назвал ни покупателей, ни цен.

## Семейства источников
| Семейство | Источников в реестре | Что может показать | Чего не может | Класс |
|---|---|---|---|---|
{fam}

Казахстанских источников: {D['domestic_sources']}; зарубежных: {D['foreign_sources']}.

## Правила чтения
{rules}

## Перекрёстная проверка: что зарубежные документы добавили к казахстанским
| Тема | Казахстанский источник | Зарубежный источник | Итог |
|---|---|---|---|
{cross}

## Новые записи
| № | Дата | Объект | Вид сведений | Источник | Что сказано |
|---|---|---|---|---|---|
{cl}

## Швейцарские разбирательства
| Дело | Открыто | Статус | Что известно | Источники |
|---|---|---|---|---|
{sw}

## Международные организации
{mfi}

## FOIA и депеши
{foia}

## Куда не удалось попасть
| Реестр или архив | Что искали | Почему не получено |
|---|---|---|
{nr}

## Что дальше
- Проспекты GDR Казкоммерцбанка, БТА и Народного банка 2006 года — разделы о крупных акционерах и связанных сторонах.
- Решения английских судов по ENRC (дело ENRC против SFO, 2023) — описание группы и её истории.
- Карточки ЕБРР и IFC 1990-х годов по Казкоммерцбанку, ТуранАлему и ABN AMRO Kazakhstan.
- Отчёты Всемирного банка по кредитам SAL (1995) и FSAL (1996): условия, касающиеся банков и крупных предприятий.
- Записи ICIJ по другим офшорным держателям из реестров: Cuprum Holding, Harper Finance, Mellow Fields — только юрлица и только как указатели.
"""
def en():
    D = L("foreign_source_families")
    fam_en = {"mfi": "International financial institutions (IMF, World Bank, EBRD, IFC, MIGA, ADB)", "exchange": "Exchange documents: LSE GDR prospectuses, RNS, SEC filings", "registry": "Corporate registries (UK, Netherlands, Luxembourg, Cyprus, Delaware, Jersey, Liechtenstein)", "court": "US and UK courts: criminal (incl. FCPA), civil, forfeiture, insolvency", "foia": "US government documents released under FOIA; presidential libraries", "leaks": "ICIJ leak databases and Swiss proceedings"}
    fam = "\n".join(f"| {fam_en[f['id']]} | {len(f['sources'])} |" for f in D["families"])
    cross = "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in CROSS_EN)
    return f"""# Foreign sources: families, rules and first results

Fifth pass, 18 December 2026. Preliminary; open to independent review. Facts, party positions and leak-derived pointers are kept apart.

Russian version (primary): [FOREIGN_SOURCE_FAMILIES.md](FOREIGN_SOURCE_FAMILIES.md). Data: `data/history/foreign_source_families.json`.

## Why
Early capital accumulation in Kazakhstan ran through privatisation and foreign companies, so much of the record lies abroad: in loan conditions of international institutions, London listing prospectuses, foreign registries and US and UK courts. These documents are independent of Kazakh ones and allow cross-checking from the other side.

## Key findings
1. **Kazchrome's 2004 holders match real Bahamian companies incorporated on the same day.** In the ICIJ database, Dauphin Associates Limited and Hillford Investment Corp. were both incorporated in the Bahamas on 19 May 1999. Owners are not shown, and identity with Kazchrome's holders is not proven — a leak-derived pointer.
2. **A foreign company stood above the leader of the consortium that bought Halyk's state block.** 60% of Mangistaumunaigas was held from 1997 by Central Asia Petroleum, an Indonesian group registered in the BVI; the purchase agreement provided for a KZT 9.85bn tax set-off.
3. **A US court record documents money moving from oil-deal fees to Swiss accounts, not the guilt of officials.** The indictments allege payments of over $78m, later over $84m, to unnamed senior officials; the defendant admitted only a tax count. About $84m frozen in 1999 was returned to Kazakhstan through the BOTA Foundation.
4. **The 2010 Swiss investigation was closed** about three years later with all measures lifted. That is not a finding of guilt.
5. **The World Bank acknowledged the opacity of privatisation through management contracts**, without naming buyers or prices.

## Source families
| Family | Sources in registry |
|---|---|
{fam}

Kazakh sources: {D['domestic_sources']}; foreign: {D['foreign_sources']}.

## Reading rules
1. A leak is a pointer, not proof: it guides the search for documents but supports no conclusion about ownership.
2. A matching name and jurisdiction do not prove identity without a matching address, number or a document linking both records.
3. An indictment states the prosecution's case; a fact is established only if a court finds it or the defendant admits it.
4. A nominee director or holder is not identified with the beneficial owner; issuer-declared beneficial control is a separate control form.
5. A closed investigation is not a finding of guilt and is not used as evidence of wrongdoing.
6. Private individuals named only in leaks are not entered in the repository.

## Cross-check
| Topic | Kazakh source | Foreign source | Outcome |
|---|---|---|---|
{cross}

## Not reached
Dutch (KvK), Cypriot, Luxembourg, Delaware and Liechtenstein registries (paid or closed); the official Bahamas registry; OpenCorporates (refused access); SEC EDGAR has no filings by Kazakh banks for 1990–2012; most Bush Library FOIA cables on Kazakhstan remain classified.
"""
FILES5 = lambda: {O/"FOREIGN_SOURCE_FAMILIES.md": ru, O/"FOREIGN_SOURCE_FAMILIES_EN.md": en}
