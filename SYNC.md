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
python -m pytest -q code/history/tests code/halyk/tests
python scripts/verify_snapshot.py
git diff --stat
```

The importer reads Git blobs from the chosen commit, not the upstream working tree; preserves paths; records the exact upstream commit, Git blob IDs and sizes; and refuses to overwrite locally modified imported files. Review the diff, commit and push normally. The importer itself never pushes, tags, releases or deploys Pages. After a reviewed commit reaches main, Pages can deploy the tested docs directory. If the historical module acquires new external dependencies, update the explicit allowlist after reviewing them.

The snapshot intentionally excludes the upstream Git history, v7/v8 research branches, ranking datasets other than the minimal referenced dependencies, procurement data, and unrelated workflows. Imported historical reports and data include comparative material because the historical generator uses a shared registry.

The standalone dashboard is generated from the snapshot, but its template and generator are maintained independently here. Review the numerical tests and regenerate `docs/index.html` on every import.
