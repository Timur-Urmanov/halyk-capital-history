"""Отчёты и страница. Запуск: python code/history/report.py (после build.py)"""
import json, pathlib, sys
from collections import Counter
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from data import *
import finance as FN, banks3 as B3, halyk_state as HS, foreign_sources as FS, report3, dormant as DM, archive_round49, archive_round50, archive_round51, archive_round52, archive_round53, archive_round54, archive_round55, archive_round56, archive_round57, archive_round58, archive_round59, archive_round60, archive_round61, archive_round62, archive_round63, archive_round64, archive_round65, archive_round66, archive_round67, archive_round68, archive_round69, archive_round70, archive_round71, archive_round72, archive_round73, archive_round74, archive_round75, archive_round76, archive_round77, archive_round78, archive_round79, archive_round80, archive_round81, archive_round82, archive_round83, archive_round84, archive_round85, archive_round86, archive_round87, archive_round88, archive_round89, archive_round90, archive_round91, archive_round92, archive_round93, strategic as SG93, archive_round94, joint_share as JS94, archive_round95, archive_round96, archive_round97, archive_round98, archive_round99, archive_round100, archive_round101, archive_round102, archive_round103, archive_round104, archive_round105, archive_round106, archive_round107, archive_round108, archive_round109, archive_round110, archive_round111, archive_round112, archive_round114, archive_round115, archive_round116, archive_round117, archive_round118, archive_round119, archive_round120, archive_round121, archive_round122, archive_round123, archive_round124, enforcement as EF, kramds as KR97, network as NW95, wikileaks as WL, alliance as AL
SRC.update(FN.NEW_SRC); ASSETS.update(FN.NEW_ASSETS); UP.update(FN.NEW_UP); SRC.update(B3.SRC3); ASSETS.update(B3.NEW_ASSETS3); UP.update(B3.UP3)
R = pathlib.Path(__file__).resolve().parents[2]; D = R/"data/history"; O = R/"reports/history"; L = lambda n: json.loads((D/f"{n}.json").read_text(encoding="utf-8"))
num = lambda x: "—" if x is None else f"{x:,g}".replace(",", " ").replace(".", ","); lk = lambda s: f"[{SRC[s][1]}]({SRC[s][5].replace(' ', '%20')})" if s in SRC else s
DT = lambda c: c["event_date"] or "не датировано"; AN_ = lambda a: ASSETS[a][0] if a in ASSETS else a
CUR = {"USD": "$", "KZT": "₸"}
money = lambda f: "сумма не названа" if f["amount"] is None else (f"${num(f['amount'])} млн" if f["currency"] == "USD" else f"{num(f['amount'])} млн ₸")
FLOW = ["zhez", "kazchrome", "paz", "shnos", "ung", "turan", "halyk", "ktk"]
HEAD = "Второй проход, 18.12.2026. Предварительно. Факты, расчёты и гипотезы помечены отдельно."
def archives():
    S = L("source_dependency")["sources"]; s = L("summary"); r = s["claims_by_reading"]; c = s["first_pass_check"]
    t = "\n".join(f"| `{x['id']}` | [{x['title']}]({x['url'].replace(' ', '%20')}) | {x['publisher']} | {x['published']} | {x['doc_class']} | {x['read_as']} |" for x in S)
    d = "\n".join(f"| `{x['source']}` | {UP.get(x['depends_on'], '`'+x['depends_on']+'`')} | {x['basis']} |" for x in L("source_dependency")["links"])
    return f"""# Зарубежные архивы: каталог источников

{HEAD} Источников: {s['sources']}, утверждений: {s['claims']}.

## Сверка первого прохода
Из 100 записей первого прохода:

- в оригинале прочитано {c.get('прочитано в оригинале', 0)};
- сверено по цитате — {c.get('сверено: цитата', 0)};
- сверено по повторной выписке программы — {c.get('сверено: повторная выписка', 0)};
- подтверждено другим документом — {c.get('подтверждено другим документом', 0)};
- **не подтвердилось — {c.get('не подтверждено при сверке', 0)}**: записи исправлены, старые значения названы в примечаниях;
- не перепроверено — {c.get('не перепроверено', 0)}: проспект Kazakhmys, отчёты ENRC и Chaparral, МВФ (сайт закрыт), часть прессы.

«Цитата» здесь — точные слова документа, которые выдала программа чтения. Сам PDF глазами не просмотрен.

## Как прочитаны все утверждения
- Текст оригинала: {r.get(ORIG, 0)}.
- Автоматическая выписка: {r.get(EXTR, 0)}.
- Выдержка в поиске: {r.get(SNIP, 0)}.

## Источники
| Код | Документ | Издатель | Дата публикации | Вид | Как прочитано |
|---|---|---|---|---|---|
{t}

Справки KASE пересказывают документы самих эмитентов: это первичные сведения, но от заинтересованной стороны. Энциклопедии используются только там, где нет другого источника, и помечены.

## Кто на кого опирается
| Источник | Опирается на | Основание |
|---|---|---|
{d}

Хотя бы два независимых источника есть у {s['assets_two_independent']} объектов из {s['assets']}.
"""
def flow(a):
    P_ = [p for p in L("historical_asset_registry") if p["id"] == a][0]["periods"]; y = lambda v: str(int(v)); ids = [f"{a}{i}" for i in range(len(P_))]
    return "```mermaid\nflowchart TD\n"+"\n".join(f'  {i}["{p["holder"]}<br/>{p["kind"]}, {p["mode"]}"]' for i, p in zip(ids, P_))+"\n"+"\n".join(f"  {ids[i]} -->|{y(P_[i+1]['start'])}| {ids[i+1]}" for i in range(len(P_)-1))+"\n```"
def privatization():
    Q, X, s = L("historical_claims"), L("source_conflicts"), L("summary"); k = s["first_holder_kind"]; h = s["kept"]
    rows = "\n".join(f"| `{c['id']}` | {AN_(c['asset'])} | {DT(c)} | {c['mechanism']} | {c['buyer']} | {num(c['stake_pct'])} | {num(c['price_usd_m'])} | {num(c['pledged_usd_m'])} | {num(c['assumed_debt_usd_m'])} | {lk(c['source'])} | {c['check']} | {c['note'] or ''} |" for c in Q)
    xs = "\n".join(f"| `{x['id']}` | {AN_(x['asset'])} | {x['field']} | {' / '.join(num(v) if isinstance(v, (int, float)) else str(v) for v in x['values'])} | {' / '.join(lk(i) for i in x['sources'])} | {x['status']}. {x['resolution']} |" for x in X)
    fl = "\n\n".join(f"### {AN_(a)}\n{flow(a)}" for a in FLOW)
    return f"""# Приватизация 1991–2012 годов по зарубежным документам

{HEAD} Реестр собран без опоры на рейтинг Forbes.

## Главное
- **Сначала крупные предприятия чаще получали иностранцы.** Первым негосударственным держателем иностранная компания была у {k['иностранный']} объектов из {s['first_holder_assets']}.
- **Управление часто шло раньше собственности.** С договора управления или концессии начинали {s['started_with_management']} объектов. Управляющий потом купил долю у {len(s['manager_became_buyer'])}: {', '.join(AN_(a) for a in s['manager_became_buyer'])}.
- **Первые держатели удерживались плохо:** из {s['kept_known']} известных случаев полностью сохранили актив {h['да']}.
- **Цену, обещания и долги теперь считаем отдельно.** Например, «Казцинк»: обещано вложить $400 млн и погасить $133 млн долгов.
- **Противоречий {s['conflicts']}.** Разрешено или объяснено {s['conflicts'] - s['conflicts_by_status'].get('не разрешено', 0)}, остальные хранятся в обеих версиях.

## Правила записи
- Победа на тендере и подписанное соглашение не считаются сделкой.
- Управление и концессия не считаются переходом собственности.
- Национальность капитала не выводится из места регистрации. Kazvit зарегистрирована в Гибралтаре, но связана с Казкоммерцбанком — капитал записан как казахстанский с этой оговоркой.

## Как уходила собственность
Год на стрелке — начало следующего периода. Конец полосы — последний документ, а не конец владения.

{fl}

## Противоречия
| Код | Объект | О чём | Версии | Источники | Разбор |
|---|---|---|---|---|---|
{xs}

## Все утверждения
Доли в процентах, деньги в млн долларов. «Снимок долей» — кто владел на дату документа.

| Код | Объект | Дата | Что произошло | Кто получил | Доля | Цена | Обещано вложить | Принятый долг | Источник | Сверка | Примечание |
|---|---|---|---|---|--:|--:|--:|--:|---|---|---|
{rows}

## Ограничения
- Объекты попали в реестр, потому что о них писали иностранцы. Доля иностранцев завышена.
- «Не найдено» не значит, что события не было.
"""
def capital():
    t = "\n\n".join(f"### {c['who']}\n{c['finding']}.\n\n- Когда: {c['event_date']}.\n- Основание: {lk(c['source'])}; {c['strength']}.\n- Неизвестно: {c['missing']}." for c in L("capital_origins_historical"))
    return f"""# Откуда взялись первые капиталы: зарубежные документы

{HEAD} Подробнее о деньгах — [финансирование покупок](CAPITAL_FINANCING.md) и [модели накопления](ACCUMULATION_MODELS.md).

## Случаи
{t}

## Что это не доказывает
- Заём, должность или знакомство не говорят о нарушении.
- О 1985–1991 годах документов почти нет. Исключение — Банк ЦентрКредит: он вырос из кооперативного банка 1988 года.
"""
def gaps():
    G_ = L("archive_gaps"); t = "\n".join(f"| {('['+g['document']+']('+g['url']+')') if g['url'] else g['document']} | {g['reason']} | {g['expected']} | {g['next_step']} |" for g in G_["not_accessible"])
    m = "\n".join(f"| {g['document']} | {g['where']} | {g['would_show']} |" for g in G_["missing_primary"])
    return f"""# Пробелы и недоступные документы

18.12.2026. Отказы сайтов не обходили.

## Нужные первичные документы и где они могут храниться
| Документ | Где искать | Что даст |
|---|---|---|
{m}

## Недоступно или не дочитано
| Документ | Что помешало | Что там может быть | Что делать |
|---|---|---|---|
{t}

## Что осталось неизвестным
- Источник $72 млн за ТуранАлем и цена пакета Казахтелекома.
- Какая компания Trans World давала займы и на какую сумму.
- Кто стоял за Central Asian Industrial Holdings и Central Asia Petroleum.
- Кредиты банков связанным сторонам в 1990-е годы: найден только один случай, Народный банк в 2003 году.
- Консультанты приватизации и их последующие сделки.

## План следующего прохода
1. Дочитать 19 непроверенных записей: проспект Kazakhmys, отчёты ENRC и Chaparral.
2. Проспекты еврооблигаций Казкоммерцбанка и ТуранАлема: акционеры и связанные стороны.
3. Решения Верховного суда по Trans World: суммы и кредиторы.
4. ЕБРР, Transition Reports 1994–2005 годов.
5. USGS за 1999–2012 годы: продолжение истории каждого комбината.
"""
def comparison():
    s, A = L("summary"), L("historical_asset_registry"); l = s["first_holder_later_in_ranking"]; n = s["first_holder_assets"]; N = lambda q: ", ".join(AN_(a) for a in q)
    return f"""# Что меняют зарубежные источники в версиях 7 и 8

{HEAD} Версии 7 и 8 не изменены.

## Главное
- **Первый проход не подтверждает и не опровергает, что капиталы рейтинга выросли из приватизации.** Среди первых держателей люди из будущего рейтинга были у {l['да']}–{l['да']+l['не установлено']} объектов из {n}.
- **Чаще они приходили вторыми.** К 2012 году их контроль виден у {s['later_in_ranking']} объектов; у {s['later_not_first']} из них первым был кто-то другой или это не установлено.
- **Новое во втором проходе: банки.** Казкоммерцбанк и Евразийский банк были не только кредиторами, но и держателями промышленных пакетов. Народный банк в 2001 году купил консорциум, где был приватизированный в 1997 году Мангистаумунайгаз.
- **Вывод версии 7 о сохранении круга не опровергнут:** он о 2013–2026 годах.

## Что нового
| | Версия 7 | Исторический реестр |
|---|--:|--:|
| Объектов | {s['v7_objects']} | {s['assets']} |
| Общих | {s['v7_overlap']} | {s['v7_overlap']} |
| Объектов с ценой, которой не было в версии 7 | — | {len(s['priced_new_to_v7'])} |
| Финансовых операций | — | {s['flows']} |

- **Новые объекты:** {N(s['new_assets'])}.
- **Есть в версии 7, нет здесь:** {', '.join(s['v7_not_covered'])}.
- **Народный банк:** в версии 7 был консорциум 2001 года. Теперь видна вся лестница: 1998 — допэмиссия, 1999 — 66,7% и 50%, 2000 — 33,3%, 2001 — выход государства.
- **ТуранАлем:** к $72 млн цены добавились $90 млн государства в капитал и $62 млн выкупленных обязательств до продажи.

## Вопросы технического задания
| Вопрос | Ответ сейчас |
|---|---|
| Какую долю активов получили будущие участники Forbes? | Первыми — {l['да']}–{l['да']+l['не установлено']} из {n}; к 2012 году — не меньше {s['later_in_ranking']} из {s['assets']} |
| Сколько первых держателей сохранили актив? | {s['kept']['да']} полностью и {s['kept']['частично']} частично из {s['kept_known']} |
| Как часто активы переходили внутри групп? | Kazvit → Central Asian Industrial Holdings; Whiteswan и Japan Chrome → Евразийский банк, все с участием группы Шодиева |
| Какие группы возникли в приватизации? | Группа Шодиева, группа «Казахмыса» |
| Какие сложились без неё? | Казкоммерцбанк и Банк ЦентрКредит появились до приватизации предприятий |
"""
def banking():
    B = L("historical_bank_registry"); rows = "\n".join(f"| {b['name']} | {b['founded']} | {b['origin']} | {b['founders']} | {b['state']} | {b['fate']} |" for b in B["banks"])
    det = "\n\n".join(f"### {b['name']}\n- **Происхождение капитала:** {b['capital_origin']}.\n- **Руководители:** {b['leaders']}.\n- **Иностранные деньги:** {b['foreign']}.\n- **Кредиты связанным сторонам:** {b['related_loans']}.\n- **Приватизация и промышленные активы:** {b['privatisation']}; {b['industrial']}.\n- **Господдержка:** {b['support']}.\n- **Смена собственников:** {b['changes']}.\n- Источники: {', '.join(lk(x) for x in b['sources'])}." for b in B["banks"])
    cnt = "\n".join(f"| {c['year']} | {c['banks']} | {c['basis']} | {lk(c['source'])} |" for c in B["bank_count"]); cn = "\n".join(f"| {c['year']} | {c['cancelled']} | {lk(c['source'])} |" for c in B["licences_cancelled"])
    return f"""# Банковская система Казахстана, 1991–2012

{HEAD}

## Главное
- **Банков стало втрое меньше за пять лет:** около 200 в 1993 году и 71–82 в 1997–1998 годах. Лицензии отзывали десятками в год.
- **Крупные частные банки появились двумя путями.** Новые: Казкоммерцбанк (1990), ЦентрКредит (1988, кооператив), Евразийский (1994), АТФ (1995). Бывшие государственные: ТуранАлем и Народный банк.
- **Государство готовило банки к продаже.** В ТуранАлем до продажи вложено $90 млн, обязательства предшественников выкуплены на $62 млн. Затем банк продан за $72 млн.
- **Иностранные деньги приходили займами.** IFC, ЕБРР, экспортные агентства и синдикаты кредитовали Казкоммерцбанк и ТуранАлем с 1997 года.
- **Кто учредил большинство банков, первичные документы не говорят.** Учредителей АТФ и Евразийского банка называют только энциклопедии.

## Банки
| Банк | Создан | Происхождение | Учредители | Государство | Судьба |
|---|---|---|---|---|---|
{rows}

## Число банков
| Год | Банков | Что считали | Источник |
|--:|--:|---|---|
{cnt}

Источники считали по-разному, поэтому ряд приблизительный.

| Год | Отозвано лицензий | Источник |
|--:|--:|---|
{cn}

## По банкам
{det}

Подробнее о продаже госбанков — [приватизация банков](BANK_PRIVATIZATION.md).
"""
def bank_priv():
    Q = [c for c in L("historical_claims") if c["asset"] in ("turan", "halyk", "bcc", "kkb")]
    t = "\n".join(f"| {AN_(c['asset'])} | {DT(c)} | {c['mechanism']} | {c['seller'] or ''} | {c['buyer']} | {num(c['stake_pct'])} | {num(c['price_usd_m'])} | {lk(c['source'])} |" for c in sorted(Q, key=lambda c: (c["asset"], c["event_date"] or "")))
    return f"""# Приватизация банков

{HEAD}

## Главное
- **ТуранАлем продан целиком за раз,** на закрытом аукционе в марте 1998 года, за $72 млн. До продажи государство вложило $90 млн и выкупило обязательства на $62 млн. Вернуло ли оно эти деньги, не знал даже Всемирный банк.
- **Народный банк продавали четыре года:** допэмиссия 1998 года, тендер 1999 года (16,7% консорциуму с АТФ Банком), размывание 2000 года и продажа последних 33,33% за $41 млн в 2001 году.
- **Покупатель 2001 года через месяц перепродал пакет.** В консорциуме был Мангистаумунайгаз; среди новых покупателей — АТФ Банк и Agys Ltd. С декабря 2001 года акции копит «Алмекс»: 41,7% в 2002 году, 82,13% в 2006 году.
- **ЦентрКредит получил госбанк по тендеру:** Жилстройбанк влит в 1998 году. В 2000 году у государства было 16,54% ЦентрКредита; почему, документ не объясняет.
- **Господдержку нельзя считать выгодой покупателя.** $90 млн ушли на покрытие убытков: за 1997 год банк потерял 6,3 млрд ₸ на долгах предшественников.

## Все события
| Банк | Дата | Что | Продавец | Покупатель | Доля | $ млн | Источник |
|---|---|---|---|---|--:|--:|---|
{t}

## Покупатели ТуранАлема
Справка биржи 2001 года: в «Консорциум казахстанских инвесторов» входили компании группы «Астана-Холдинг» и другие. В январе 2001 года более 5% было у семи держателей — мелькомбинатов, асбестового комбината, «Аралтуза» и других; вместе 59%. Американский суд пишет, что консорциум контролировал М. Аблязов. Откуда у консорциума $72 млн, документы не говорят.

## Чего нет
- Договоров продажи и условий для покупателей.
- Участников, проигравших тендеры.
- Цены перепродажи пакета Народного банка в декабре 2001 года.
"""
def financing():
    F = L("financing_claims"); g = L("financial_flows")
    rows = "\n".join(f"| `{f['id']}` | {f['payer']} | {f['payee']} | {money(f)} | {f['event_date'] or 'не датировано'} | {f['kind']} | {f['purpose'] or ''} | {f['terms'] or ''} | {f['collateral'] or ''} | {', '.join(AN_(a) for a in f['assets'])} | {f['repayment'] or ''} | {lk(f['source'])} | {f['claim_type']} |" for f in F)
    mech = "\n".join(f"| {m} | {len(ids)} | {', '.join(ids) or '—'} |" for m, ids in g["mechanism_found"].items())
    return f"""# Чем платили за активы

{HEAD} Главный вопрос: откуда у покупателей были деньги.

## Главное
- **Прямо задокументирован один случай покупки на чужие заёмные деньги:** группа Шодиева и Trans World покупали металлургию на займы Trans World. Суммы неизвестны. В 1999 году казахстанский суд признал недействительными договоры и займы на $200 млн перед Trans World.
- **Обязательства по вложениям разрешали выполнять из прибыли самих предприятий.** Так записано для Южнефтегаза ($280 млн) и Шымкентского НПЗ ($150 млн). НПЗ в 1997–1999 годах вкладывал только собственную прибыль.
- **Продажа актива с вложением выручки видна один раз.** Владелец Шымкентского НПЗ получил за него $118 млн, большую часть — акциями покупателя. Ещё один случай похож, но не доказан: приватизированный Мангистаумунайгаз в 2001 году участвовал в покупке Народного банка; откуда были его деньги, неизвестно.
- **Кредит казахстанского банка покупателю актива не найден ни разу.** Есть только связь: покупатель НПЗ связан с Казкоммерцбанком.
- **Обещания часто больше цены в разы,** но выполнение известно лишь в двух случаях: Южнефтегаз — 50% к 2000 году, НПЗ — около $87 млн из $150 млн.

## Какие механизмы подтвердились
Это категории для проверки, а не схемы. Ноль значит «документа не нашли».

| Механизм | Операций | Коды |
|---|--:|---|
{mech}

Займы иностранных банков Казкоммерцбанку и ТуранАлему отнесены к «иностранный инвестор → казахстанская группа». Связать их с конкретной покупкой документы не позволяют.

## Все операции
Сумма в миллионах. «Обязательство» — обещание, а не платёж.

| Код | Кто платит или даёт | Кто получает | Сумма | Дата | Вид | Назначение | Условия | Обеспечение | Актив | Погашение или исполнение | Источник | Тип |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
{rows}

## Trans World и будущая ENRC
Что установлено, что решили суды и что утверждали стороны — в [отдельной хронологии](#хронология-спора).

### Хронология спора
""" + "\n".join(f"- **{t['date']}** — {t['statement']}. _{t['type']}_, {lk(t['source'])}." for t in L("trans_world_dossier")) + """

Займы на покупку и $200 млн, признанные судом недействительными, — возможно, разные суммы. Связать их документы не позволяют.
"""
def support():
    F = [f for f in L("financing_claims") if f["mechanism"] == FN.M6 or f["payer"].startswith(("Нацбанк", "Центральный", "государствен", "Всемирный")) or f["payer"] == G]
    t = "\n".join(f"| `{f['id']}` | {f['payer']} | {f['payee']} | {money(f)} | {f['event_date'] or ''} | {f['kind']} | {f['repayment'] or ''} | {lk(f['source'])} |" for f in F)
    return f"""# Государственная поддержка, 1991–2012

{HEAD}

## Главное
- **Крупнейший документированный случай — ТуранАлем:** $90 млн в капитал, заём $60 млн по данным Всемирного банка и выкуп обязательств на $62 млн. Затем продажа за $72 млн.
- **Вернулись ли деньги, неизвестно.** Всемирный банк сам написал, что сведений о возврате у него нет.
- **Поддержка не равна выгоде покупателя.** Деньги покрывали убытки старых долгов. Сколько из них досталось покупателю, по документам посчитать нельзя.
- **Через частные банки шли госпрограммы кредитования:** у ЦентрКредита в 2000 году — $4,7 млн.
- **Суд как поддержка:** решения 1999 года освободили предприятия от займов перед Trans World на $200 млн. Это не бюджетные деньги, но выгода для новых владельцев.

## Операции
| Код | Откуда | Кому | Сумма | Дата | Вид | Возврат | Источник |
|---|---|---|---|---|---|---|---|
{t}

## Чего нет
- Отчёта о закрытии кредита Всемирного банка FSAL.
- Списка банков, получавших стабилизационные кредиты в 1994–1996 годах.
"""
def foreign():
    F = [f for f in L("financing_claims") if f["mechanism"] in (FN.M3, FN.M4) or f["payer"] in ("Samsung", "Daewoo", "Hurricane Kumkol Ltd., Кипр", "AES", "Glencore и Asturiana de Zinc")]
    t = "\n".join(f"| `{f['id']}` | {f['payer']} | {f['payee']} | {money(f)} | {f['event_date'] or ''} | {f['kind']} | {f['repayment'] or ''} | {lk(f['source'])} |" for f in F)
    return f"""# Иностранный капитал, 1991–2012

{HEAD}

## Главное
- **Иностранцы платили за активы и обещали вложения:** Samsung, Hurricane, Glencore, AES и другие.
- **Иностранные займы покупателям видны дважды:** Trans World — группе Шодиева, World Wide Minerals — Целинному комбинату ($12,7 млн под залог всех основных активов).
- **Иностранные банки и фонды кредитовали казахстанские банки с 1997 года:** IFC, ЕБРР, FMO, DEG, экспортные агентства, синдикаты. Заём ТуранАлему на $13,5 млн погашен в 2000 году.
- **Часть иностранных покупателей уступила активы казахстанским группам:** Daewoo — Казкоммерцбанку через восемь месяцев; Trans World — партнёрам по решению суда.
- **Место регистрации не говорит о происхождении денег.** Japan Chrome, Ivedon, Whiteswan зарегистрированы на БВО, но на 50% принадлежали казахстанско-узбекской группе Шодиева.

## Операции
| Код | Откуда | Кому | Сумма | Дата | Вид | Возврат | Источник |
|---|---|---|---|---|---|---|---|
{t}
"""
def info():
    I = L("information_asymmetry"); s = L("summary"); c = Counter(x["category"] for x in I)
    t = "\n".join(f"| {x['case']} | {x['finding']} | {x['category']} | {lk(x['source'])} | {x['not_shown'] or ''} |" for x in I)
    k = "\n".join(f"| {x['person']} | {x['start']}–{x['end']} | {x['role']} | {x['sector']} | {lk(x['source'])} |" for x in L("careers_historical"))
    return f"""# Информационное преимущество

{HEAD} Здесь стартовые возможности участников рынка, а не обвинения. Доступ к сведениям по должности не значит, что ими злоупотребили. Прямых доказательств использования служебной информации в прочитанных документах нет.

## Главное
- **Управление до продажи давало преимущество — так пишет сама Kazakhmys.** Управляющий потом купил долю у {len(s['manager_became_buyer'])} из {s['started_with_management']} объектов, начинавшихся с управления. Остальные управляющие ушли.
- **Из регулятора в банки:** трое бывших руководителей Нацбанка позже работали в советах или правлениях Казкоммерцбанка и Народного банка.
- **Из банков в правительство:** К. Масимов возглавлял АТФ Банк и Народный банк, в 2000 году стал министром.
- **Консультанты программ приватизации в сделках не найдены.** Это пробел, а не вывод.

## Случаи
| Случай | Что установлено | Категория | Источник | Чего это не доказывает |
|---|---|---|---|---|
{t}

## Публичные должности
| Человек | Годы | Должность | Сфера | Источник |
|---|---|---|---|---|
{k}

## Ограничения измерения
- Документы описывают тех, кто стал заметен. Кто имел доступ и не воспользовался им, не видно.
- Должности известны по энциклопедиям и справкам; первичных приказов нет.
- Совпадение должности и сделки по времени не говорит о причине.
"""
def models():
    H = L("accumulation_hypotheses"); O = {o["id"]: o for o in H["observations"]}
    t = "\n\n".join(f"### {h['id']}. {h['text']}\n**За:** " + ("; ".join(f"{O[i]['text']} ({', '.join(lk(s) for s in O[i]['sources'])})" for i in h["supports"]) or "нет наблюдений") + ".\n\n**Против:** " + ("; ".join(f"{O[i]['text']}" for i in h["contradicts"]) or "нет наблюдений") + "." for h in H["hypotheses"])
    tab = "\n".join(f"| {h['id']} | {h['text']} | {len(h['supports'])} | {len(h['contradicts'])} |" for h in H["hypotheses"])
    return f"""# Модели первоначального накопления

{HEAD}

**Вывод: победителя нет.** {H['verdict']} Число наблюдений «за» — не вероятность: наблюдения разные по весу и не независимы.

| Код | Гипотеза | Наблюдений за | против |
|---|---|--:|--:|
{tab}

## Предварительная картина
Это гипотеза, а не вывод. В металлургии деньги на покупки шли от иностранного торгового партнёра, потом активы закрепились за казахстанской группой через суды. В нефти иностранцы покупали сами, а обязательства исполнялись из прибыли предприятий. В банках частные банки появились раньше приватизации и потом участвовали в покупках; бывшие госбанки купили консорциумы промышленных компаний. Если это подтвердится, верной окажется H6.

## Наблюдения
{t}

## Как проверить дальше
- H2 опровергается или подтверждается договорами кредитов на покупку. Их пока нет ни одного.
- H3 нужны внешнеторговые лицензии и квоты 1991–1995 годов.
- H5 нужны должности участников на день сделки, а не позже.
"""
def page():
    A, Q, X, SN, F = (L(n) for n in ("historical_asset_registry", "historical_claims", "source_conflicts", "ownership_snapshots", "financing_claims"))
    E = L("legal_entities")["entities"]; K = L("careers_historical")
    d = dict(A=[dict(id=r["id"], n=r["name"], s=r["sector"], p=[[p["holder"], p["kind"], p["start"], p["last_confirmed"], p["mode"]] for p in r["periods"]]) for r in A],
        Q=[dict(id=c["id"], a=c["asset"], d=c["event_date"], m=c["mechanism"], x=c["seller"], y=c["buyer"], k=c["stake_pct"], p=c["price_usd_m"], v=c["pledged_usd_m"], b=c["assumed_debt_usd_m"], s=c["source"], t=c["note"], c=c["check"], ty=c["claim_type"]) for c in Q],
        SN=[dict(id=x["id"], a=x["asset"], d=x["date"], h=[[h["holder"], h["share"], h["kind"]] for h in x["holders"]], s=x["source"], t=x["note"]) for x in SN],
        F=[dict(id=f["id"], f=f["payer"], to=f["payee"], m=f["amount"], c=f["currency"], d=f["event_date"], k=f["kind"], p=f["purpose"], r=f["repayment"], mm=f["mechanism"], a=f["assets"], s=f["source"], ty=f["claim_type"]) for f in F],
        X=[dict(id=x["id"], a=x["asset"], f=x["field"], v=x["values"], s=x["sources"], st=x["status"]) for x in X], K=[[k["person"], k["start"], k["end"], k["role"], k["sector"], k["source"]] for k in K],
        E=[[e["id"], e["name"], e["registered"], e["controlled_by"], e["source"]] for e in E], S={k: [v[0], v[1], v[2], v[5], v[4], v[3]] for k, v in SRC.items()}, SM=[FN.M1, FN.M6],
        BS=[[x["bank"], x["date"], x["holder"], x["share"], x["form"], x["source"], x["evidence"], x["note"]] for x in L("historical_bank_shareholders")],
        BC=[dict(id=f["id"], l=f["lender"], b=f["borrower"], m=f["amount"], c=f["currency"], d=f["event_date"], p=f["purpose"], z=f["collateral"], a=f["asset"], r=f["repayment"], t=f["money_type"], s=f["source"], e=f["evidence"], n=f["evidence_note"]) for f in L("historical_credit_flows")["flows"]],
        CG=L("capital_flow_graph"), HG=L("halyk_ownership_graph"), CP=L("coupon_privatization"), OR=L("almex_origin_map"), HY=L("hypothesis_register"), DM=L("dormant_hypotheses"), SG=L("sugar_case"), RS=L("restruct_hypothesis"), BZ=[dict(id=z["id"], a=z["asset"], h=z["holder"], f=z["form"], w=z["what"], d=z["date"], r=z["fate"], s=z["source"], e=z["evidence"]) for z in L("collateral_registry")])
    return (pathlib.Path(__file__).parent/"page.html").read_text(encoding="utf-8").replace("/*DATA*/", json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
FILES = {O/"HISTORICAL_ARCHIVES.md": archives, O/"PRIVATIZATION_1991_2012.md": privatization, O/"CAPITAL_ORIGINS_HISTORICAL.md": capital, O/"ARCHIVE_GAPS.md": gaps, O/"COMPARISON_WITH_V8.md": comparison,
    O/"BANKING_HISTORY_1991_2012.md": banking, O/"BANK_PRIVATIZATION.md": bank_priv, O/"CAPITAL_FINANCING.md": financing, O/"STATE_SUPPORT_HISTORICAL.md": support, O/"FOREIGN_CAPITAL_FLOWS.md": foreign, O/"INFORMATION_ASYMMETRY.md": info, O/"ACCUMULATION_MODELS.md": models, R/"docs/history/index.html": page}
report3.bind(globals()); FILES.update(report3.FILES3())
import report4
report4.bind(globals()); FILES.update(report4.FILES4())
import report5
report5.bind(globals()); FILES.update(report5.FILES5())
def dormant_report():
    return DM.report(L("dormant_hypotheses"), lk)
FILES[O/"DORMANT_DEPOSITS.md"] = dormant_report
import research_state as RSN
RSN.apply_source_edits(SRC)
FILES[O/"HYPOTHESIS_REVISION.md"] = lambda: RSN.revision_report(L("hypothesis_revision_matrix"))
FILES[O/"AUDIT_STEP112.md"] = lambda: __import__("asia").report_audit(RSN.load("audit112")).replace("# Независимый аудит шага 112", "# Сверка опорных записей с оригиналами, шаг 112", 1)
FILES[O/"AUDIT_STEP114.md"] = lambda: __import__("asia").report_audit(RSN.load("audit114"))
FILES[O/"AUDIT_STEP116.md"] = lambda: __import__("asia").report_audit(RSN.load("audit116"))
FILES[O/"AUDIT_STEP117.md"] = lambda: __import__("asia").report_audit(RSN.load("audit117"))
FILES[O/"AUDIT_STEP118.md"] = lambda: __import__("asia").report_audit(RSN.load("audit118"))
FILES[O/"AUDIT_STEP119.md"] = lambda: __import__("asia").report_audit(RSN.load("audit119"))
FILES[O/"AUDIT_STEP120.md"] = lambda: __import__("asia").report_audit(RSN.load("audit120"))
FILES[O/"AUDIT_STEP121.md"] = lambda: __import__("asia").report_audit(RSN.load("audit121"))
FILES[O/"AUDIT_STEP122.md"] = lambda: __import__("asia").report_audit(RSN.load("audit122"))
FILES[O/"AUDIT_STEP123.md"] = lambda: __import__("asia").report_audit(RSN.load("audit123"))
FILES[O/"AUDIT_STEP124.md"] = lambda: __import__("asia").report_audit(RSN.load("audit124"))
FILES[O/"AUDIT_STEP111.md"] = lambda: __import__("asia").report_audit(RSN.load("audit111")).replace("# Независимый аудит шага 111", "# Сверка опорных записей с оригиналами, шаг 111", 1)
FILES[O/"HYPOTHESIS_OVERVIEW_ARCHIVE.md"] = lambda: RSN.overview_archive(L("hypothesis_overview"))
FILES[O/"HYPOTHESIS_OVERVIEW.md"] = lambda: RSN.overview_report(L("hypothesis_overview"))
FILES[O/"SELECTIVE_ENFORCEMENT.md"] = lambda: EF.report(L("selective_enforcement"))
FILES[O/"WIKILEAKS.md"] = lambda: WL.report(L("wikileaks_evidence"))
FILES[O/"ALIYEV_KULIBAYEV.md"] = lambda: AL.report(L("alliance_components"))
FILES[O/"STRATEGIC_TARGET.md"] = lambda: SG93.report(L("strategic_target"))
FILES[O/"JOINT_SHARE.md"] = lambda: JS94.report(L("joint_share"))
FILES[O/"NETWORK.md"] = lambda: NW95.report(L("network"))
FILES[O/"ASIA_INVEST_OWNER.md"] = lambda: __import__("asia").report(RSN.load("asia"), SRC)
FILES[O/"AUDIT_STEP96.md"] = lambda: __import__("asia").report_audit(RSN.load("audit96"))
KD97 = KR97.data(L("historical_claims"), L("hypothesis_register"))
for _n, _f in (("KRAMDS", KR97.report), ("KRAMDS_ASSETS", KR97.report_assets), ("KRAMDS_CREDITS", KR97.report_credits), ("KRAMDS_PEOPLE", KR97.report_people), ("KRAMDS_REGULATION", KR97.report_regulation), ("KRAMDS_REQUESTS", KR97.report_requests)): FILES[O/f"{_n}.md"] = lambda f=_f: f(KD97)
FILES[R/"docs"/"history"/"kramds.svg"] = lambda: KR97.infographic(KD97)
FILES[R/"docs"/"history"/"kramds.html"] = lambda: KR97.page(KD97)
FILES[O/"AUDIT_STEP97.md"] = lambda: __import__("asia").report_audit(RSN.load("audit97"))
FILES[O/"OPEN_TASKS_109.md"] = lambda: __import__("pass39").report(RSN.load("pass39"), SRC)
FILES[O/"AUDIT_STEP109.md"] = lambda: __import__("asia").report_audit(RSN.load("audit109"))
FILES[O/"OPEN_TASKS_108.md"] = lambda: __import__("pass38").report(RSN.load("pass38"), SRC)
FILES[O/"AUDIT_STEP108.md"] = lambda: __import__("asia").report_audit(RSN.load("audit108"))
FILES[O/"OPEN_TASKS_107.md"] = lambda: __import__("pass37").report(RSN.load("pass37"), SRC)
FILES[O/"AUDIT_STEP107.md"] = lambda: __import__("asia").report_audit(RSN.load("audit107"))
FILES[O/"OPEN_TASKS_106.md"] = lambda: __import__("pass36").report(RSN.load("pass36"), SRC)
FILES[O/"AUDIT_STEP106.md"] = lambda: __import__("asia").report_audit(RSN.load("audit106"))
FILES[O/"OPEN_TASKS_105.md"] = lambda: __import__("pass35").report(RSN.load("pass35"), SRC)
FILES[O/"AUDIT_STEP105.md"] = lambda: __import__("asia").report_audit(RSN.load("audit105"))
FILES[O/"OPEN_TASKS_104.md"] = lambda: __import__("pass34").report(RSN.load("pass34"), SRC)
FILES[O/"AUDIT_STEP104.md"] = lambda: __import__("asia").report_audit(RSN.load("audit104"))
FILES[O/"OPEN_TASKS_103.md"] = lambda: __import__("pass33").report(RSN.load("pass33"), SRC)
FILES[O/"AUDIT_STEP103.md"] = lambda: __import__("asia").report_audit(RSN.load("audit103"))
FILES[O/"OPEN_TASKS_102.md"] = lambda: __import__("pass32").report(RSN.load("pass32"), SRC)
FILES[O/"AUDIT_STEP102.md"] = lambda: __import__("asia").report_audit(RSN.load("audit102"))
FILES[O/"OPEN_TASKS_101.md"] = lambda: __import__("pass31").report(RSN.load("pass31"), SRC)
FILES[O/"AUDIT_STEP101.md"] = lambda: __import__("asia").report_audit(RSN.load("audit101"))
FILES[O/"OPEN_TASKS_100.md"] = lambda: __import__("pass30").report(RSN.load("pass30"), SRC)
FILES[O/"AUDIT_STEP100.md"] = lambda: __import__("asia").report_audit(RSN.load("audit100"))
FILES[O/"OPEN_TASKS_99.md"] = lambda: __import__("pass29").report(RSN.load("pass29"), SRC)
FILES[O/"AUDIT_STEP99.md"] = lambda: __import__("asia").report_audit(RSN.load("audit99"))
FILES[O/"OPEN_TASKS_98.md"] = lambda: __import__("pass28").report(RSN.load("pass28"), SRC)
FILES[O/"AUDIT_STEP98.md"] = lambda: __import__("asia").report_audit(RSN.load("audit98"))
FILES[O/"CAREERS_NETWORK.md"] = lambda: NW95.report_careers(L("network"))
FILES[O/"SHARE_MOVES.md"] = lambda: NW95.report_moves(L("network"))
FILES[O/"REGULATORY_MATRIX.md"] = lambda: NW95.report_matrix(L("network"))
FILES[O/"AUDIT_STEP95.md"] = lambda: NW95.report_audit(L("network"))
FILES[R/"docs"/"history"/"network.svg"] = lambda: NW95.infographic(L("network"))
FILES[R/"docs"/"history"/"network.html"] = lambda: NW95.page(L("network"))
FILES[O/"RESEARCH_QUEUE.md"] = lambda: RSN.queue_report(L("research_queue"), L("research_progress"))
FILES[O/"UNVERIFIED_LEADS.md"] = lambda: RSN.leads_report(L("unverified_leads"))
FILES[O/"SOURCE_USE_TABLES.md"] = lambda: RSN.tables_report(L("source_use_tables"))
if __name__ == "__main__":
    for p, f in FILES.items(): p.write_text(f(), encoding="utf-8"); print(p.name)
