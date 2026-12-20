# История капитала Народного банка

**Приватизация, накопление капитала и корпоративный контроль в Казахстане: кейс Народного банка, 1991–2013.**

Тимур Урманов. Независимое исследование. [English README](README.md).

**Статус: предварительная версия; независимой проверки и официального релиза пока нет.**

Исследование реконструирует переход государственного банка в частную собственность, движение голосующих акций, первоначальное накопление капитала, финансирование операций 2004 года и государственную поддержку с последующим выкупом долей в 2009–2013 годах. Оно не устанавливает факт правонарушения.

## Интерактивная страница

[История капитала Народного банка — графики и документы](docs/index.html). Включает интерактивный граф переходов собственности, реестр сравнительных гипотез, динамику долей, объём и цены сделок 2004 года, условную реконструкцию финансирования, первоначальный капитал, государственную поддержку и поиск по источникам. Скачайте HTML и откройте локально либо скачайте архив `halyk-dashboard` из успешного [CI](https://github.com/Timur-Urmanov/halyk-capital-history/actions). Страница работает без сети. [Публичная интерактивная версия](https://timur-urmanov.github.io/halyk-capital-history/) доступна после включения Pages.

## Основные материалы

- [История капитала Народного банка](reports/history/HALYK_CAPITAL_HISTORY.md) · [EN](reports/history/HALYK_CAPITAL_HISTORY_EN.md).
- [Приватизация и смена собственников](reports/history/HALYK_PRIVATIZATION.md).
- [Приобретение контроля в 2004 году: реконструкция](reports/history/ALMEX_2004_RECONSTRUCTION.md) · [EN](reports/history/ALMEX_2004_RECONSTRUCTION_EN.md).
- [Реконструкция денежных потоков «Алмэкса»](reports/history/ALMEX_CASH_2004.md).
- [Первоначальный капитал «Алмэкса»](reports/history/ALMEX_ORIGINS.md) · [EN](reports/history/ALMEX_ORIGINS_EN.md).
- [Карта доказательств](reports/history/ALMEX_ORIGIN_MAP.md).
- [Каталог источников](reports/history/HISTORICAL_ARCHIVES.md) · [Правила использования поискового индекса](reports/history/SEARCH_INDEX_SOURCES.md).
- [Открытые вопросы перед независимой проверкой](AUDIT.md).

В репозиторий перенесён исторический модуль целиком, включая сравнительный контекст по другим банкам, промышленности и купонной приватизации: это необходимо для воспроизведения исходных расчётов. Неизвестные стороны сделок не отождествляются с конкретными лицами; совпадения объёмов и дат остаются косвенными свидетельствами.

Интерактивный исторический граф: `docs/history/index.html` (открывается локально). Он унаследован от основного проекта и охватывает не только Народный банк.

## Воспроизведение

```sh
python -m pip install pytest==9.1.1
python scripts/verify_snapshot.py
python code/history/build.py
python code/history/report.py
python scripts/build_halyk_page.py
python -m pytest -q code/history/tests code/halyk/tests
python scripts/verify_snapshot.py
```

Рабочий источник — ветка `research/privatization-archives` репозитория [Kazakhstan Elite Network](https://github.com/Timur-Urmanov/kazakhstan-elite-network). Публикационные снимки переносятся только в одном направлении; конкретный коммит и состав файлов зафиксированы в `UPSTREAM_SNAPSHOT.json`. Порядок импорта — [SYNC.md](SYNC.md).
