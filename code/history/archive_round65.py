"""Шаг 65: ранняя компания Достар S и преемственность Hanwha–Seven Rivers–Freedom."""
import banks3 as B3
import origins as OR
import dormant as DM
from data import PRIM, PRESS, ORIG, EXTR, BAL
from finance import FACT, PRESSR
from archive_round51 import edge

sources={
 "FFIN18SRC":("Проспект выпуска акций АО Фридом Финанс","Эмитент / KASE","2018",PRIM,EXTR,"https://old.kase.kz/files/emitters/FFIN/ffin_shares_issue_081118_1.pdf#page=40","список аффилированных лиц: Компания Достар S, 02.04.1998, рег. №17939-1910-ТОО, дата аффилированности 01.11.2006"),
 "HAN07SRC":("Hanwha Securities выходит на рынок ценных бумаг Казахстана","Hanwha Securities","2007-06-08",PRIM,ORIG,"https://www.hanwhawm.com/main/bbs/indexView.cmd?cc_gubun=all&mode=center&nn_id=48739&num=1936&pageVal=1061&vc_bid=notice","06.06.2007: договор о подписке на новые акции 50% SRC; деловые связи и опыт партнёра; не вторичная продажа"),
 "HAN07KRW":("Hanwha Securities создаёт СП в Казахстане","Hankyung","2007-06-07",PRESS,EXTR,"https://www.hankyung.com/article/2007060774056","по объявлению Hanwha общий размер вклада 1,24 млрд KRW; не проверенный платёж"),
 "SRC07KASE":("Hanwha Securities стала акционером Seven Rivers Capital","Интерфакс-Казахстан / KASE","2007-06-07",PRESS,ORIG,"https://kase.kz/ru/information/news/show/1025029/","сообщение председателя правления: Hanwha 50%, Юрий Цхай 50%; заявленные доли"),
 "LOGC08SRC":("Заключение листинговой комиссии по облигациям Логиком второго выпуска","KASE","2008-12-19",PRIM,EXTR,"https://kase.kz/files/emitters/LOGC/logcb2_list.pdf#page=7","стр. 7: Caspian Group держит 155 000 простых акций Seven Rivers Capital, 50%"),
 "SRC12TRADE":("Казахстанская компания купила акции на Корейской фондовой бирже на сумму 2 млрд долларов","Казинформ / Параграф","2012-06-28",PRESS,ORIG,"https://prg.kz/Document/?doc_id=31215366","заявление зампреда SRC о клиентской покупке корейских бумаг в 2011; получатель не назван"),
 "FFIN16MEM":("Меморандум АО Фридом Финанс","Эмитент / KASE","2016",PRIM,EXTR,"https://kase.kz/files/emitters/FFIN/ffinf7_2016.pdf#page=23","стр. 10, 23: два договора апреля 2013, даты расчёта по ценным бумагам, 100% покупателю; 2016 2 млн акций"),
 "SRC13DEC":("Решение №28 единственного акционера Seven Rivers Capital","Эмитент / KASE","2013-08-26",PRIM,EXTR,"https://kase.kz/files/emitters/SEVEN/seven_m_resh_260813.PDF#page=1","стр. 1–2: 801 415 голосующих простых акций, единственный акционер ООО ИК Фридом Финанс; подпись Турлова"),
 "SRC13REN":("Изменено наименование АО Seven Rivers Capital","KASE по справке о перерегистрации","2013-09-17",PRIM,ORIG,"https://kase.kz/ru/information/news/show/1201549/","перерегистрация 09.09.2013"),
 "FFIN15FS":("Финансовая отчётность Фридом Финанс за 2015 год","Эмитент / KASE","2016-04-25",PRIM,EXTR,"https://kase.kz/files/emitters/SEVEN/sevenf6_2015_rus_2.pdf#page=12","примечание 1: регистрация 01.11.2006, лицензии 21.03.2007, решение №28, Турлов владел 100% материнской компании с 25.11.2010"),
 "FFIN17SEC":("Form 10-K BMB Munai","SEC EDGAR / эмитент","2017",PRIM,EXTR,"https://www.sec.gov/Archives/edgar/data/924805/000165495417006033/bmbm_10k.htm","Freedom RU acquired Freedom KZ from unrelated parties 2013; описывает корейский контроль до покупки, продавцов не называет"),
}
for k,v in sources.items():
    B3.SRC3[k]=v
    B3.CLASS[k]="A" if v[3]==PRIM else "C"
B3.DEP3.extend([("HAN07KRW","HAN07SRC","пресса передаёт сообщение Hanwha; сумма вклада есть только в публикации прессы"),("SRC13REN","SRC13DEC","разные акты одной операции переименования, не независимые покупки")])
def claim(d,a,b,s,n,t=FACT): B3.NEW_C3.append(("almex",d,BAL,a,b,None,None,None,s,n,t))
claim("1998-04-02","Компания Достар S","регистрация №17939-1910-ТОО","FFIN18SRC","Проспект 2018 раскрывает дату и адрес делового центра Достар, аффилированность с эмитентом датирована 01.11.2006. Не смешивать с Компанией Достар 1995, Достар Сауда 2000 или одноимённой компанией в Шымкенте; исторические участники, БИН и активы неизвестны.")
claim("2006-11-01","Seven Rivers Capital","регистрация","FFIN15FS","Согласно примечанию 1 финансовой отчётности, регистрация 01.11.2006; лицензии 21.03.2007. Позднее переименовано в Фридом Финанс.")
claim("2007-06-06","Hanwha Securities","Seven Rivers Capital","HAN07SRC","Официальное корейское сообщение: заключён договор о приобретении 50% путём подписки на НОВЫЕ акции; не выкуп существующего пакета у Цхая. Указана ценность его деловой сети и опыта в банке, страховании и строительстве; финансовый результат неизвестен.")
claim("2007-06-07","Hanwha Securities","Seven Rivers Capital","HAN07KRW","Hankyung со ссылкой на раскрытие компании: объявленный общий вклад 1 240 000 000 KRW. Не банковская выписка, фактический платёж неизвестен.",PRESSR)
claim("2007-06-06","Цхай Юрий Андреевич","Seven Rivers Capital","SRC07KASE","Объявленные после сделки доли 50% Hanwha и 50% лично Юрий по словам председателя правления. Дата реестрового перехода от Юрия к Caspian Group не установлена.",PRESSR)
claim("2008-12-19","Caspian Group","Seven Rivers Capital","LOGC08SRC","Заключение KASE по Логиком: у Caspian Group 155 000 простых акций Seven Rivers Capital (50%). Номинальное число всех акций из этого среза 310 000, не знаменатель 2013.")
claim("2011","Seven Rivers Capital","корейские ценные бумаги","SRC12TRADE","По заявлению зампреда правления 28.06.2012, в 2011 одной неназванной казахстанской финансовой организации проданы корейские ценные бумаги на $2 млрд. Клиентский оборот, не собственный капитал, не прибыль и не подтверждённый денежный поток группы.",PRESSR)
claim("2013-04-29","Hanwha Investment & Securities","ООО ИК Фридом Финанс (РФ)","FFIN16MEM","Договор продажи простых акций Seven Rivers Capital 29.04.2013; списание/зачисление 28.06.2013. Цена и точное количество проданных акций не раскрыты.")
claim("2013-04-30","Caspian Group","ООО ИК Фридом Финанс (РФ)","FFIN16MEM","Договор продажи простых акций Seven Rivers Capital 30.04.2013; списание/зачисление 10.06.2013. Цена и точное количество проданных акций не раскрыты.")
claim("2013-06-28","ООО ИК Фридом Финанс (РФ)","Seven Rivers Capital","FFIN16MEM","Итог двух операций: 100% покупателю после второго перехода 28.06.2013; 10.06.2013 — достижение порога 10%, а не автоматически 100%. Не раскрыты оплата и источник денег.")
claim("2013-08-26","ООО ИК Фридом Финанс (РФ)","Seven Rivers Capital","SRC13DEC","Решение №28 единственного акционера: 801 415 голосующих простых акций; переименование подписано Тимуром Турловым, не Юрием Цхаем. 2 млн простых акций в меморандуме — срез 2016, не число 2013.")
claim("2013-09-09","Seven Rivers Capital","АО Фридом Финанс (Казахстан)","SRC13REN","Справка о государственной перерегистрации подтверждает новое наименование; не создание нового юрлица.")
claim("2010-11-25","Тимур Турлов","ООО ИК Фридом Финанс (РФ)","FFIN15FS","Отчётность 2015 указывает 100% материнской компании с 25.11.2010; это устанавливает контур покупателя, не доказывает конкретного финансирования 2013.")
claim("2013","Freedom RU","Freedom KZ","FFIN17SEC","Раскрытие SEC 2017 описывает приобретение Freedom KZ в 2013 у несвязанных сторон, указывает корейский контроль до покупки; продавцы не названы. Имена юридических лиц и даты уточняются меморандумом KASE.")
x=OR.EARLY["dostar"]
ids=list(sources)
x["source_ids"]=list(dict.fromkeys(x["source_ids"]+ids))
x["seven_rivers"]=dict(dostar_s_registration="1998-04-02",dostar_s_registry="17939-1910-ТОО",dostar_s_bin=None,dostar_s_affiliation="2006-11-01",registered="2006-11-01",licences="2007-03-21",subscription_date="2007-06-06",subscription_pct=50,announced_krw=1240000000,actual_subscription_payment=None,other_announced_holder="Цхай Юрий Андреевич",other_announced_pct=50,caspian_snapshot="2008-12-19",caspian_shares=155000,caspian_pct=50,yuri_to_caspian_date=None,client_trade_reported_usd=2000000000,client_trade_profit=None,buyer="ООО ИК Фридом Финанс (РФ)",buyer_owner="Тимур Турлов",buyer_owner_since="2010-11-25",sales=[dict(seller="Hanwha Investment & Securities",contract="2013-04-29",securities_transfer="2013-06-28",shares=None,price=None),dict(seller="Caspian Group",contract="2013-04-30",securities_transfer="2013-06-10",shares=None,price=None)],full_control="2013-06-28",decision="2013-08-26",voting_shares_decision=801415,rename="2013-09-09",later_shares_2016=2000000,buyer_funds=None,halyk_funding=None,source_ids=ids)
OR.EARLY["source_ids"]=list(dict.fromkeys(OR.EARLY["source_ids"]+ids))
OR.HYP.extend([("H-DOSTAR-SEVEN-RIVERS","Hanwha–Цхай–Caspian Group–Freedom: преемственность брокерского бизнеса","два продавца, договоры и переходы акций документированы; цены открыты","Корейское сообщение о подписке в 2007 (50%, вклад 1,24 млрд KRW объявлен); Caspian Group 155 тыс. акций / 50% на декабрь 2008. Договоры Hanwha и Caspian Group с ООО ИК Фридом Финанс 29–30.04.2013, переходы 10 и 28 июня, итог 100%. Не установлены цены, точные пакеты 2013, оплата и источник покупки. Это поздняя ветка — не финансирование аукциона Халыка 2001.",ids)])
OR.REQUESTS.append(("Реестры Seven Rivers Capital 2006–2013, соглашение 2007 и два договора 2013, Достар S №17939-1910-ТОО","KASE, архив Hanwha, DART, реестр юрлиц","суммы оплаты, доли и изменение числа акций, источник капитала, момент перехода Юрий → Caspian Group и прежние активы Достар S","H-DOSTAR-SEVEN-RIVERS"))
links=[
 ("2006-11-01","Компания Достар S","Seven Rivers Capital","дата возникновения аффилированности в проспекте 2018; не доля","аффилированность","FFIN18SRC",False),
 ("2007-06-06","Hanwha Securities","Seven Rivers Capital","договор подписки на новые акции 50%; оплата неизвестна","подписка; договор","HAN07SRC",False),
 ("2007-06-06","Цхай Юрий Андреевич","Seven Rivers Capital","объявленные 50% после сделки","сообщение о владении","SRC07KASE",False),
 ("2008-12-19","Caspian Group","Seven Rivers Capital","155 000 простых акций, 50% по листингу Логиком","владение","LOGC08SRC",False),
 ("2013-06-10","Caspian Group","ООО ИК Фридом Финанс (РФ)","продажа акций Seven Rivers; договор 30.04.2013; цена неизвестна","переход ценных бумаг","FFIN16MEM",False),
 ("2013-06-28","Hanwha Investment & Securities","ООО ИК Фридом Финанс (РФ)","продажа акций Seven Rivers; договор 29.04.2013; цена неизвестна","переход ценных бумаг","FFIN16MEM",False),
 ("2013-06-28","ООО ИК Фридом Финанс (РФ)","Seven Rivers Capital","100% после двух сделок; цена неизвестна","владение","FFIN16MEM",False),
 ("2010-11-25","Тимур Турлов","ООО ИК Фридом Финанс (РФ)","100% по отчётности 2015","владение","FFIN15FS",False),
 ("2013-09-09","Seven Rivers Capital","АО Фридом Финанс (Казахстан)","переименование, не новое юрлицо","преемственность","SRC13REN",False),
]
DM.COUNTERPARTIES["links"].extend(edge("capital",d,a,b,l,k,s,p) for d,a,b,l,k,s,p in links)
DM.COUNTERPARTIES["note"]+=" Шаг 65: продажа Seven Rivers Capital в 2013, две точно датированные передачи акций; цена и платежи неизвестны."
