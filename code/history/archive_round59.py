"""Шаг 59: Nelson, нефтяной контур, гарантии и поздний выход. Не доказательство оплаты Халыка."""
import banks3 as B3
import origins as OR
import dormant as DM
from data import PRIM, OFF, PRESS, EXTR, BAL
from finance import FACT, PRESSR
from archive_round51 import edge
sources = {
 "NELWSJ00": ("WSJ: Семья Назарбаева вышла на международный рынок", "Ведомости / WSJ", "2000-10-11", PRESS, "https://www.vedomosti.ru/newspaper/articles/2000/10/11/semya-nazarbaeva-vyshla-na-mezhdunarodnyj-rynok", "планируемые условия и сообщение о пакете банка"),
 "NELPECK04": ("Economic Development in Kazakhstan: The Role of Large Enterprises", "Anne E. Peck", "2004", PRESS, "https://ndl.ethernet.edu.et/bitstream/123456789/8396/1/23%20.%20Anne_E._Peck.pdf#page=267", "с. 180, 256; ссылается на релиз Nelson 13.03.2000"),
 "KOAHIST": ("Хронология Казахойл Актобе", "КОА", "", PRIM, "https://www.koa.kz/en/chronology-of-events/", "июль 2000: 50% Nelson; 03.12.2001 первая нефть"),
 "OGJKOA02": ("Oil pipelines on tap to connect fields in western Kazakhstan", "Oil & Gas Journal", "2002", PRESS, "https://www.ogj.com/home/article/17234182/oil-pipelines-on-tap-to-connect-fields-in-western-kazakhstan", "начало продажи нефти в декабре 2001"),
 "NELKZT04": ("Nelson Resources планирует добычу в Алибекмоле", "Kazakhstan Today / Caravan", "2004", PRESS, "https://www.caravan.kz/amp/news/v-2004-godu-kanadskaya-kompaniya-nelson-resources-planiruet-dobyt-na-mestorozhdenii-alibekmola-v-aktyubinskojj-oblasti-bolee-1-mln-192474/", "заявление руководства о банковском финансировании; без разбивки по кредиторам"),
 "NELSEC02": ("Chaparral Resources Form 8-K", "SEC / Chaparral", "2002-05-10", PRIM, "https://www.sec.gov/Archives/edgar/data/19252/000100009602000330/chaparral8k051002.txt", "вклад CAIH, кредит ККБ, доля CAIH в Nelson"),
 "NELSEC04": ("Nelson Resources Schedule 13D", "SEC / Nelson", "2004-05", PRIM, "https://www.sec.gov/Archives/edgar/data/1290361/000095013604001707/file001.txt", "покупка у CAIH: вексель, залог, корпоративные роли"),
 "NELRNS04": ("Nelson Resources Final Results, 2004", "Nelson / RNS", "2005-04-01", PRIM, "https://www.lse.co.uk/rns/NLG/final-results-bzimvuf4z62g5oq.html", "отчёты 2003–04, примечание 10: гарантия Халыка"),
 "NELRNS05": ("Holdings in Company", "Nelson / RNS", "2005-10-31", PRIM, "https://www.lse.co.uk/rns/NLG/holdings-in-company-iz35huw9pn43cci.html", "точное число акций и корпоративное возмещение"),
 "NELRNS13": ("Lukoil Update", "Nelson / RNS", "2005-10-13", PRIM, "https://www.lse.co.uk/rns/NLG/lukoil-update-2hxomfvc58j9m1e.html", "структура интересов директоров"),
 "NELCLOSE05": ("Acquisition of Nelson Resources", "ЛУКОЙЛ", "2005-12-06", PRIM, "https://www.lukoil.com/InvestorAndShareholderCenter/RegulatoryDisclosure/ArchiveRegulatoryDisclosure2005/06122005AcquisitionofNelson", "закрытие полной сделки"),
 "NELENER03": ("Nelson Resources financing and shareholder profile", "Energy Intelligence", "2003", PRESS, "https://www.energyintel.com/0000017b-a7a2-de4c-a17b-e7e29c9e0000", "доли EII, CAIH, Cott; описание связей с Халыком, не реестр; сайт закрыт для нашего робота (выяснено на шаге 100) — проверить вручную"),
 "CHEUGOFF": ("EU GUARDLINE LLP officers", "Companies House", "", OFF, "https://find-and-update.company-information.service.gov.uk/company/OC308407/officers", "история корпоративных членов, не бенефициаров"),
 "CHEUGFIL": ("EU GUARDLINE LLP filing history", "Companies House", "", OFF, "https://find-and-update.company-information.service.gov.uk/company/OC308407/filing-history?page=2", "подача dormant accounts; сами приложения не прочитаны"),
 "CHEUGFIL2": ("EU GUARDLINE LLP filing history", "Companies House", "", OFF, "https://find-and-update.company-information.service.gov.uk/company/OC308407/filing-history", "изменения данных Oilex и Xena в 2011–12"),
 "XENALUX10": ("Mémorial C 713, Oilex / Xena Investments", "Journal officiel Luxembourg", "2010", OFF, "https://memorialc.public.lu/memorial/2010/C/Pdf/c0713064.pdf#page=40", "переименование Oilex SARL в Xena Investments SARL"),
 "VITOLPE18": ("Vitol in Kazakhstan", "Public Eye", "2018", PRESS, "https://stories.publiceye.ch/vitolinkazakhstan/", "сообщение о Xena и Ingma, со ссылкой на Vitol; не прямое раскрытие платежей"),
}
for k,(t,p,d,c,u,l) in sources.items():
    B3.SRC3[k]=(t,p,d,c,EXTR,u,l)
    B3.CLASS[k]="A" if c==PRIM else "B" if c==OFF else "C"
B3.DEP3.extend([("CHEUGFIL","CHEUGOFF","тот же реестр, другой вид"),("CHEUGFIL2","CHEUGOFF","тот же реестр, другой вид"),("CHEUGOFF","CHEUG","тот же реестр Companies House")])
def claim(d,a,b,s,n,t=FACT):
    B3.NEW_C3.append(("almex",d,BAL,a,b,None,None,None,s,n,t))
claim("2000-10-11","Korinth Trade & Investment; CAIH","Nelson Gold","NELWSJ00","Планируемая подписка на 70% за $15,2 млн (35% каждой). Korinth названа держателем крупного пакета Халыка; размер, регистрация, действительный плательщик и конечное владение не установлены. Фактическая уплата $15,2 млн не подтверждена.",PRESSR)
claim("2000","CAIH; Korinth","Nelson Gold","NELPECK04","Peck приводит 70% и ссылается на релиз Nelson 13.03.2000; оригинал релиза ещё не найден. Не независимое подтверждение оплаты.",PRESSR)
claim("2000-07","Nelson Resources","Казахойл Актобе","KOAHIST","50% КОА приобрёл Nelson в июле 2000; первая нефть 03.12.2001, после аукциона Халыка 20.11.2001.")
claim("2001-12","Казахойл Актобе","Продажа нефти","OGJKOA02","Первые продажи в декабре 2001. Выручка КОА от этих продаж не могла оплатить ноябрьский аукцион; другие активы и кредитование не исключаются.",PRESSR)
claim("2004","Халык; Казкоммерцбанк; BNP Paribas","Nelson Resources","NELKZT04","Руководство сообщило о кредитных линиях трёх банков в сумме $101,5 млн; в частности о привлечении $40 млн на начальном этапе. Разбивка по банкам и транши не раскрыты.",PRESSR)
claim("2002-05","CAIH","Chaparral","NELSEC02","$8 млн equity, $4 млн заём (12%), варранты; $33 млн кредитная линия ККБ дочерней KKM, $28 млн предназначалось для погашения Shell, ещё $5 млн — оборотный капитал. $45 млн включает $12 млн CAIH и $33 млн ККБ; не три независимые суммы. CAIH раскрыта как владелец 35% Nelson.")
claim("2003-12-15","Халык; CSFB","Nelson Petroleum Buzachi BV","NELRNS04","Гарантия Халыка до $45 млн в составе кредитной линии CSFB $90 млн. Выборки $58 млн в 2003 и $32 млн в феврале 2004 на доли 35% и 15% Северных Бузачей. Кредит погашен в 2004 за счёт нефтяного аванса Vitol и денежных средств. Гарантия не равна выдаче или исполнению; это не покупка акций Халыка.")
claim("2004-05-17","CAIH","Nelson Resources / NRL","NELSEC04","Chaparral: 22 925 701 акций, $4 млн долговой инструмент, варранты на 3 076 923 акций и права; возмещение $23 911 884 векселем на год под 10,5%, залог акций и варрантов. Не денежный платёж в момент приобретения. CAIH держала 23,2% Nelson.")
claim("2004-05","Мирбулат Абуов","Nelson Resources; Народный банк","NELSEC04","Раскрытие SEC: член советов Nelson и Халыка. Асқар Алшынбаев — CEO CAIH, член советов ККБ и Nelson; Нуржан Субханбердин — председатель CAIH и ККБ, член совета Nelson; Арвинд Тику — управляющий директор EII и директор Nelson. Роли не равны собственности или перетоку денег.")
claim("2003","Energy Investments International; CAIH; Cott","Nelson Resources","NELENER03","Отраслевая пресса описывает три крупных пакета по 22%, EII характеризуется через связь с Халыком; юридическая идентичность с Korinth и собственность банка не установлены.",PRESSR)
cash = [
 dict(year=2003,revenue=40591,net_income=-11011,operating_net=172,investing_net=-88181,financing_net=123748,shares_issued=37074,loans_received=78000,loans_repaid=0,opening_cash=7507,closing_cash=43246),
 dict(year=2004,revenue=242394,net_income=3695,operating_net=61809,investing_net=-162057,financing_net=113488,shares_issued=110814,loans_received=190215,loans_repaid=189259,opening_cash=43246,closing_cash=56486)]
for r in cash:
    claim(str(r["year"]),"Nelson Resources","Денежные потоки","NELRNS04",f"USD тыс.: операционный поток после оборотного капитала {r['operating_net']}, инвестиционный {r['investing_net']}, финансовый {r['financing_net']}; размещение акций {r['shares_issued']}, полученные кредиты {r['loans_received']}, погашенные {r['loans_repaid']}. Не поток в адрес акционеров и не прибыль.")
exits=[
 dict(seller="CAIH",shares=172501884,pct=19.78,proceeds_usd=378058579),
 dict(seller="Energy Investments International (EII)",shares=171343328,pct=19.65,proceeds_usd=375519465),
 dict(seller="Cott",shares=154208994,pct=17.69,proceeds_usd=337967515),
 dict(seller="Center Finance Corporation",shares=68338956,pct=7.84,proceeds_usd=149773023)]
for r in exits:
    claim("2005-10-14",r["seller"],"ЛУКОЙЛ","NELRNS05",f"Продажа {r['shares']:,} акций ({r['pct']}% всего выпуска на дату раскрытия), корпоративное возмещение USD {r['proceeds_usd']:,}. Не прибыль, не личный доход или транзит в Алмэкс.")
claim("2005-10-31","Мирбулат Абуов; Арвинд Тику","Energy Investments International (EII)","NELRNS05","40% и 32% голосующих акций холдинга EII у названных директоров; это доли голосов в холдинге, не прямые доли Nelson или равнозначные доли в выручке. Cott раскрыта как 100% президента Nelson Куандыкова; у Center Finance указан представитель, не конечный владелец. Доля Алшынбаева в верхней компании CAIH 12,5% против 11% в более раннем раскрытии.")
claim("2005-10-13","Асқар Алшынбаев","CAIH","NELRNS13","На дату раннего раскрытия доля в верхней компании CAIH указана как 11%; позднее 12,5%. Не распределение выручки.")
claim("2012","Oilex NV; Xena Investments SARL","EU GUARDLINE LLP","CHEUGFIL2","История подач: изменение данных Oilex NV зарегистрировано 28.06.2011, Xena — 29.06.2012. Даты подачи не даты движения денег.")
claim("2005-12-06","ЛУКОЙЛ","Nelson Resources","NELCLOSE05","Закрытие полного приобретения; $2,19162 за акцию. Выручка от продажи 2005 не могла оплатить покупку банка 1999–2001 либо операции до 2005.")
claim("2006-01-02","Sparti Investments B.V.; Xena Investments SARL","EU GUARDLINE LLP","CHEUGOFF","Одновременное членство в британском LLP, до 07.02.2013; ранее членами были Meridian и Trinitron (Белиз), позднее Jonquil Group Ltd (BVI). Реестр состава членов, не доли и не платежи.")
claim("2010","Oilex SARL","Xena Investments SARL","XENALUX10","Люксембургская официальная публикация о переименовании. Британские filings фиксируют изменение данных Oilex NV в 2011, Xena в 2012 (даты событий раньше даты подачи). Не доказательство платежей между Sparti и Xena.")
claim("2018","Xena Investments SARL","Ingma","VITOLPE18","Public Eye сообщает об участии Xena в Ingma и ссылается на подтверждение Vitol; дальнейшая проверка оригинала ответа необходима. Поздняя структура не устанавливает источник капитала 1999–2001.",PRESSR)
claim("2009","EU GUARDLINE LLP","Companies House","CHEUGFIL","В реестре видны подачи dormant accounts 2005–2008, запись 2009 и её исправление. Уточнение шага 100: пять отчётов за 2005–2009 годы прочитаны, во всех активы и обязательства — ноль; исправленный отчёт за 2009 год показал вложение июля 2005 года (H1161). Отсутствие операций эти нули не доказывают.")
OR.EARLY["nelson"]=dict(unit="тыс. USD",
 announced_subscription=dict(date="2000-10-11",announced_total_usd=15200000,announced_pct=70,korinth_pct=35,caih_pct=35,actual_payment_usd=None,korinth_halyk_pct=None,source="NELWSJ00"),
 first_koa_oil="2001-12-03",first_koa_sales="2001-12",auction_date="2001-11-20",
 csfb=dict(date="2003-12-15",facility_usd=90000000,halyk_guarantee_max_usd=45000000,draw_2003_usd=58000000,draw_2004_usd=32000000,guarantee_paid_usd=None,source="NELRNS04"),
 chaparral=dict(date="2004-05-17",note_usd=23911884,cash_at_acquisition_usd=0,source="NELSEC04"),
 cash=cash,exits=exits,exit_date="2005-10-14",exit_disclosure="2005-10-31",total_shares=871943094,exit_price_per_share_usd=2.19162,exit_source="NELRNS05",full_close="2005-12-06",
 sparti_members=dict(company="EU GUARDLINE LLP",number="OC308407",start="2006-01-02",end="2013-02-07",other_member="Xena Investments SARL (ранее Oilex)",source="CHEUGOFF"),
 limitation="Первичные документы доказывают кредитные обязательства, корпоративные сделки и более позднюю продажу. Гарантия не равна платежу; вексель не наличные; поступления 2005 года не финансируют приобретение Халыка до 2005 года. Фактические источники оплаты 1999–2001 не установлены. Korinth и EII не отождествлены.")
OR.EARLY["source_ids"]=list(dict.fromkeys(OR.EARLY["source_ids"]+list(sources)))
OR.HYP.extend([
 ("H-KORINTH-2000","Korinth как мост между пакетом Халыка и Nelson","открыта; современная сделке публикация","WSJ сообщает о пакете Халыка и предполагаемой подписке на 35% Nelson; SEC подтверждает 35% CAIH в 2002, но не юридическую идентичность Korinth/EII, плательщика или бенефициара.",["NELWSJ00","NELPECK04","NELSEC02"]),
 ("H-NELSON-HSBK","Кредитование нефтяных проектов и банковский контур","частично подтверждена; направление финансирования ограничено","Гарантия Халыка до $45 млн по CSFB и финансирование нефтяных активов раскрыты; исполнение гарантии и движение денег к покупателям Халыка не установлены. Первые продажи КОА позже аукциона.",["NELRNS04","NELKZT04","KOAHIST","OGJKOA02"]),
 ("H-NELSON-EII-TRACE","Дальнейшее движение корпоративного возмещения при продаже Nelson","открыта; суммы выхода раскрыты","Четыре продавца, корпоративные суммы $1,241 млрд в октябре 2005. Эти поступления не объясняют оплату госпакетов 1999–2001; конечное распределение неизвестно.",["NELRNS05","NELRNS13","NELCLOSE05"]),
 ("H-XENA-SPARTI","Связи Sparti с Oilex/Xena и их экономическое содержание","открыта; совместное членство подтверждено после 2005","Британский реестр устанавливает совместное членство 2006–2013, люксембургская публикация — переименование. Не переносить связь назад на 2001; нет данных о переводах, вкладах или бенефициарах.",["CHEUGOFF","CHEUGFIL2","XENALUX10","VITOLPE18"]),
])
OR.REQUESTS.extend([
 ("Релиз Nelson 13.03.2000; проспект, подписные соглашения и реестр 2000–2002","архивы канадских эмитентов, SEDAR+, TSX, биржевые архивы","юридические имена, фактические взносы, смена держателей","H-KORINTH-2000"),
 ("Гарантия Халыка и соглашение CSFB 15.12.2003; раскрытие залогов и исполнения","архив эмитента, кредиторов; закрытые документы только при законном доступе","условия, обеспечение и факт исполнения","H-NELSON-HSBK"),
 ("Раскрытия EII, Korinth, Center Finance, Cott и CAIH 1999–2005","реестры после установления номера каждой компании, проспекты эмитентов","идентичность и владение; распределение возмещения только при документальном раскрытии","H-KORINTH-2000, H-NELSON-EII-TRACE"),
 ("Полные исторические filings Eugene, Oilex/Xena и Sparti 2000–2013","Companies House, Luxembourg RCS, KvK","участники, капитал, договоры при наличии, не предполагаемые платежи","H-XENA-SPARTI"),
])
links=[
 ("2000-10-11","Korinth Trade & Investment","Народный банк","крупный пакет, сообщение WSJ","сообщение прессы","NELWSJ00",False),
 ("2000-10-11","Korinth Trade & Investment","Nelson Resources","план 35%","план подписки","NELWSJ00",True),
 ("2002-05","CAIH","Nelson Resources","35%","раскрытие SEC","NELSEC02",False),
 ("2000-07","Nelson Resources","Казахойл Актобе","50%","хронология эмитента","KOAHIST",False),
 ("2003-12-15","Народный банк","Nelson Petroleum Buzachi BV","гарантия до $45 млн","гарантия, не выдача","NELRNS04",False),
 ("2003-12-15","CSFB","Nelson Petroleum Buzachi BV","кредитная линия $90 млн","кредитная линия","NELRNS04",False),
 ("2002-05","Казкоммерцбанк","KKM","кредитная линия $33 млн","кредитная линия","NELSEC02",False),
 ("2004-05-17","CAIH","Nelson Resources","вексель $23,912 млн за Chaparral","неденежная сделка","NELSEC04",False),
 ("2004-05","Мирбулат Абуов","Nelson Resources","директор","карьерное раскрытие","NELSEC04",False),
 ("2004-05","Мирбулат Абуов","Народный банк","директор","карьерное раскрытие","NELSEC04",False),
 ("2004-05","Асқар Алшынбаев","CAIH","CEO","карьерное раскрытие","NELSEC04",False),
 ("2004-05","Нуржан Субханбердин","CAIH","председатель","карьерное раскрытие","NELSEC04",False),
 ("2004-05","Арвинд Тику","Nelson Resources","директор","карьерное раскрытие","NELSEC04",False),
 ("2006-01-02","Sparti Investments B.V.","EU GUARDLINE LLP","член 2006–2013","реестр участников","CHEUGOFF",False),
 ("2006-01-02","Xena Investments SARL","EU GUARDLINE LLP","член 2006–2013","реестр участников","CHEUGOFF",False),
]
links += [("2005-10-14",r["seller"],"ЛУКОЙЛ",f"USD {r['proceeds_usd']/1e6:.3f} млн за акции Nelson","корпоративная продажа","NELRNS05",False) for r in exits]
DM.COUNTERPARTIES["links"].extend(edge("capital",d,a,b,l,k,s,p) for d,a,b,l,k,s,p in links)
DM.COUNTERPARTIES["note"] += " Шаг 59: нефтяной контур Nelson, гарантии и выход 2005, поздний британский LLP; не доказательство финансирования приватизации Халыка."
