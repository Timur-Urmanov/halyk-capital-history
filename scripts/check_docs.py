"""Check publication documentation without fetching any third-party sources.

Run from any directory. This verifies repository-relative Markdown paths,
the report index, and the pinned dashboard coverage described by both READMEs.
External URLs, source availability and truth of historical claims are not tested.
"""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import re

from build_halyk_page import build_data

ROOT = Path(__file__).resolve().parents[1]
INLINE = re.compile(r"\]\(\s*(?:<([^>]+)>|([^\s)]+))")
REFERENCE = re.compile(r"^\s*\[[^\]]+\]:\s*<?([^\s>]+)", re.MULTILINE)


def targets(text):
    for match in INLINE.finditer(text):
        yield match.start(), match.group(1) or match.group(2)
    for match in REFERENCE.finditer(text):
        yield match.start(), match.group(1)


def local_target(document, target):
    url = urlsplit(target)
    if url.scheme or url.netloc or not url.path:
        return None
    path = unquote(url.path)
    if path.startswith("/"):
        return ROOT / path.lstrip("/")
    return (document.parent / path).resolve()


def main():
    # code/graph/input and code/forensic/input hold fragments rendered into reports; links are checked there.
    documents = sorted(p for p in ROOT.rglob("*.md") if not set(p.relative_to(ROOT).parts) & {".git", ".venv", ".pytest_cache", "private", "_site"} and not any(p.is_relative_to(ROOT / d) for d in ("code/graph/input", "code/forensic/input")))
    errors = []
    count = 0
    external = set()
    for document in documents:
        text = document.read_text(encoding="utf-8")
        for offset, target in targets(text):
            local = local_target(document, target)
            if local is None:
                if urlsplit(target).netloc:
                    external.add(target)
                continue
            count += 1
            if not local.exists() or not (local == ROOT or ROOT in local.resolve().parents):
                errors.append(f"{document.relative_to(ROOT)}:{text.count(chr(10), 0, offset)+1}: missing or out-of-scope link {target}")

    index = ROOT / "REPORTS.md"
    listed = {local_target(index, target) for _, target in targets(index.read_text(encoding="utf-8"))}
    reports = set((ROOT / "reports/history").glob("*.md")) | set((ROOT / "reports/methodology").glob("*.md"))
    for missing in sorted(reports - listed):
        errors.append(f"Report is absent from REPORTS.md: {missing.relative_to(ROOT)}")

    data = build_data()
    summary = data["history"]["summary"]
    expected_rows = [
        (len(data["claims"]), summary["claims"]),
        (len(data["sources"]), summary["sources"]),
        (len(data["conflicts"]), summary["conflicts"]),
        ("—", summary["assets"]),
    ]
    snapshot = json.loads((ROOT / "UPSTREAM_SNAPSHOT.json").read_text(encoding="utf-8"))
    for filename in ("README.md", "README.ru.md"):
        text = (ROOT / filename).read_text(encoding="utf-8")
        if f"/tree/{snapshot['commit']}" not in text:
            errors.append(f"{filename}: exact upstream commit URL missing or stale")
        for left, right in expected_rows:
            if not re.search(r"\|\s*" + str(left) + r"\s*\|\s*" + str(right) + r"\s*\|", text):
                errors.append(f"{filename}: outdated or missing coverage row {left} / {right}")
        if not re.search(rf"\b{len(data['ownership']['snapshots'])}\b[^.\n]*\b{len(data['ownership']['edges'])}\b", text):
            errors.append(f"{filename}: ownership graph coverage is missing or stale")
        for url in ("https://timur-urmanov.github.io/halyk-capital-history/", "https://timur-urmanov.github.io/halyk-capital-history/history/"):
            if url not in text:
                errors.append(f"{filename}: published dashboard link missing: {url}")

    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Verified {len(documents)} Markdown files, {count} local links, {len(reports)} indexed historical documents and READMEs against {snapshot['commit']}.")
    print(f"External URLs ({len(external)} unique) intentionally not fetched.")


if __name__ == "__main__":
    main()
