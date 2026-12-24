# One-way snapshot workflow

Work and research continue in `Timur-Urmanov/kazakhstan-elite-network`, branch `research/privatization-archives`. This repository is a separate publication and review target. Do not merge its commits back into the ongoing historical branch.

1. Make corrections and run the historical tests upstream.
2. In a local checkout of the upstream repository, fetch the research branch without changing the working tree.
3. In this repository, use the importer with an exact commit (recommended):

```sh
git -C ../kazakhstan-elite-network fetch origin research/privatization-archives
python scripts/import_upstream.py ../kazakhstan-elite-network --ref FETCH_HEAD
# After reviewing the dry-run plan:
python scripts/import_upstream.py ../kazakhstan-elite-network --ref FETCH_HEAD --apply
python scripts/verify_snapshot.py
python code/history/build.py
python code/history/report.py
python scripts/build_halyk_page.py
python -m pytest -q code/history/tests code/halyk/tests code/graph/tests --deselect code/graph/tests/test_graph_real.py::test_all_names_are_resolved_exactly_once
python -m pytest -q code/forensic/tests
python -m pytest -q code/access/tests
python code/access/build.py
node code/halyk/tests/dashboard_smoke.cjs
python scripts/check_docs.py
python scripts/verify_snapshot.py
git diff --stat
```

The importer reads Git blobs from the chosen commit, not the upstream working tree; preserves paths; records the exact upstream commit, Git blob IDs and sizes; and refuses to overwrite locally modified imported files. Review the diff, commit and push normally. The importer itself never pushes, tags, releases or deploys Pages. After a reviewed commit reaches public main, CI deploys the tested docs directory to [GitHub Pages](https://timur-urmanov.github.io/halyk-capital-history/). If the historical module acquires new external dependencies, update the explicit allowlist after reviewing them.

The snapshot intentionally excludes the upstream Git history, v7/v8 research branches, ranking datasets other than the minimal referenced dependencies, procurement data, and unrelated workflows. Imported historical reports and data include comparative material because the historical generator uses a shared registry.

The whole-graph module (`code/graph`, `data/graph`, `reports/graph`, `docs/graph`) is imported ready-made. It is tested here but not rebuilt: the build needs ranking and deal tables that stay upstream. For the same reason one test, which compares names with those tables, runs only upstream. The financial review (`code/forensic`, `data/forensic`, `reports/forensic`, `docs/forensic`) is imported and tested the same way. It never changes the status of a historical hypothesis or the graph of recorded facts. The download rules (`code/access`) and the report on our own fault in them (`reports/methodology`) are imported as well; the report is rebuilt and tested here.

The standalone dashboard is generated from the snapshot, but its template and generator are maintained independently here. Review the numerical tests and regenerate `docs/index.html` on every import. Update the dated snapshot counts and exact upstream link in both README files, and add any new reports to [REPORTS.md](REPORTS.md). Check the Pages deployment and open both live dashboards after successful CI. The inherited licensing notices and research reports remain byte-identical to the selected upstream snapshot.
