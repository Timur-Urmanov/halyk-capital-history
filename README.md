# Halyk Capital History

**Privatization, Capital Accumulation and Corporate Control in Kazakhstan: The Case of Halyk Bank, 1991–2013**

Independent research by Timur Urmanov. [Русская версия](README.ru.md).

**Status: preliminary research snapshot. No independent peer review or formal release yet.**

This study reconstructs the privatization of Kazakhstan's former state savings bank, the evolution of ownership and voting control, potential sources of acquisition financing, the 2004 capital transactions, and state support and subsequent share repurchases in 2009–2013. It asks how formerly public assets became concentrated in private hands and what can be established using surviving documentary evidence.

## Interactive dashboard

[Halyk Capital History dashboard](docs/index.html) — ownership snapshots, interactive relationship graph, comparative hypothesis register, 2004 transaction volumes/prices and conditional funding reconstruction, retained earnings, public support, and searchable evidence. Download the HTML and open locally, or download the `halyk-dashboard` artifact from a successful [CI run](https://github.com/Timur-Urmanov/halyk-capital-history/actions). Runs offline without external scripts. For the deployed edition (once Pages is enabled), open the [public dashboard](https://timur-urmanov.github.io/halyk-capital-history/).

## Read the study

| Topic | Report |
| --- | --- |
| Main narrative / evidence | [Halyk capital history (EN)](reports/history/HALYK_CAPITAL_HISTORY_EN.md) · [RU](reports/history/HALYK_CAPITAL_HISTORY.md) |
| Privatization, shareholders and dated ownership snapshots | [Privatization and ownership (RU)](reports/history/HALYK_PRIVATIZATION.md) · [Graph gaps (RU)](reports/history/HALYK_GRAPH_GAPS.md) |
| Acquisition of control in 2004 | [Reconstruction (EN)](reports/history/ALMEX_2004_RECONSTRUCTION_EN.md) · [RU](reports/history/ALMEX_2004_RECONSTRUCTION.md) |
| Cash flows and accounting reconciliation | [2004 cash flows (RU)](reports/history/ALMEX_CASH_2004.md) |
| Origins of Almex's capital | [Origins (EN)](reports/history/ALMEX_ORIGINS_EN.md) · [RU](reports/history/ALMEX_ORIGINS.md) · [Evidence map (RU)](reports/history/ALMEX_ORIGIN_MAP.md) |
| Documentary access and foreign archival sources | [Source catalogue (RU)](reports/history/HISTORICAL_ARCHIVES.md) · [Foreign source families (EN)](reports/history/FOREIGN_SOURCE_FAMILIES_EN.md) · [Search index policy (RU)](reports/history/SEARCH_INDEX_SOURCES.md) |

The historical module also contains comparative banking, industrial privatization and coupon privatization material. Those files are included as reproducibility dependencies and comparative context, not as separate conclusions about Halyk Bank.

## Evidence and limitations

- Direct ownership, beneficial control, nominee holdings, collateral and related-party relationships are distinct concepts; they must not be added together.
- Records and numerical reconciliations are separated from hypotheses. Matching aggregate transaction volumes do not alone establish counterparties or ultimate funding sources.
- Some potentially material primary documents can currently be read only in fragments from the search index. Their original PDFs have not been visually verified. A missing record is not proof of a missing transaction or wrongdoing.
- The provenance of early capital, the parties to several transactions, financing sources and accounting treatments remain open questions.
- The reports are the upstream authors' preliminary reconstruction, not findings of a court or an independent accounting audit. See [audit queue](AUDIT.md) before citing conclusions.

## Reproduce

Python 3.13 and pytest (see the upstream-pinned version in `requirements.txt`):

```sh
python -m pip install pytest==9.1.1
python scripts/verify_snapshot.py
python code/history/build.py
python code/history/report.py
python scripts/build_halyk_page.py
python -m pytest -q code/history/tests code/halyk/tests
python scripts/verify_snapshot.py
```

Open `docs/history/index.html` locally for the inherited interactive historical graph. It includes comparative assets and is not a Halyk-only visualization. The Pages deployment includes both dashboards.

## Repository structure and updates

- `reports/history/`: reports in Russian and English.
- `data/history/`: machine-readable claims, ownership, financing, source provenance and unresolved questions.
- `code/halyk/`: dashboard template and tests; `scripts/build_halyk_page.py` derives the page from the pinned research data.
- `code/history/`: upstream calculation and report generation code and tests.
- `data/elite/`: the minimal upstream reference inputs required for the historical generator, tests and licensing.
- `UPSTREAM_SNAPSHOT.json`: exact originating commit and Git blob identities.

The research continues in [kazakhstan-elite-network, research/privatization-archives](https://github.com/Timur-Urmanov/kazakhstan-elite-network/tree/research/privatization-archives). This repository receives one-way, reviewable snapshots. See [SYNC.md](SYNC.md). The imported files should be corrected upstream and then re-exported, not independently rewritten here.

## Licensing and citation

Code: MIT. Original datasets, reports and visualizations: CC BY 4.0; third-party material is excluded. Inherited [license notice](LICENSE-DATA.md) and [third-party notice](THIRD_PARTY.md) describe the upstream project's scope; not every listed upstream material is included here. Cite the exact source commit in `UPSTREAM_SNAPSHOT.json` and the relevant report. See [CONTRIBUTING.md](CONTRIBUTING.md) for corrections.
