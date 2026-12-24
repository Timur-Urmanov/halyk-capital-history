"""Import a pinned historical module from a local upstream Git repository."""
import argparse
import hashlib
import json
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "UPSTREAM_SNAPSHOT.json"
UPSTREAM = "https://github.com/Timur-Urmanov/kazakhstan-elite-network"
BRANCH = "research/privatization-archives"
PREFIXES = ("code/history/", "data/history/", "reports/history/", "docs/history/",
            "code/graph/", "data/graph/", "reports/graph/", "docs/graph/",
            "code/forensic/", "data/forensic/", "reports/forensic/", "docs/forensic/",
            "code/access/", "reports/methodology/")
DEPENDENCIES = {
    ".gitignore", "LICENSE", "LICENSE-DATA.md", "THIRD_PARTY.md",
    "requirements.txt", "data/elite/privatisation_events.json",
    "data/elite/nodes.csv", "data/elite/third_party_fields.csv",
}


def selected(path):
    p = pathlib.PurePosixPath(path)
    return (not p.is_absolute() and ".." not in p.parts and
            (path in DEPENDENCIES or path.startswith(PREFIXES)))


def blob_sha(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def manifest(commit, files):
    return {
        "schema_version": 1, "repository": UPSTREAM, "branch": BRANCH,
        "commit": commit, "files": sorted(files, key=lambda f: f["path"]),
    }


def validate_snapshot(doc, root=ROOT, prefixes=PREFIXES):
    errors = []
    if doc.get("schema_version") != 1 or doc.get("repository") != UPSTREAM:
        errors.append("Unexpected snapshot schema or upstream repository")
    if not re.fullmatch(r"[0-9a-f]{40}", doc.get("commit", "")):
        errors.append("Invalid upstream commit SHA")
    seen = set()
    for f in doc["files"]:
        path = f["path"]
        if path in seen or not selected(path):
            errors.append(f"Duplicate or out-of-scope path: {path}")
            continue
        seen.add(path)
        p = root / path
        if p.is_symlink() or not p.is_file() or root.resolve() not in p.resolve().parents:
            errors.append(f"Missing or unsafe path: {path}")
            continue
        data = p.read_bytes()
        if len(data) != f["size"] or blob_sha(data) != f["sha"]:
            errors.append(f"Changed imported file: {path}")
    missing_deps = DEPENDENCIES - seen
    if missing_deps:
        errors.append(f"Missing declared dependencies: {sorted(missing_deps)}")
    for prefix in prefixes:
        if not any(x.startswith(prefix) for x in seen):
            errors.append(f"Empty required upstream directory: {prefix}")
    return errors


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def extract(repo, ref):
    sha = git(repo, "rev-parse", "--verify", ref + "^{commit}").decode().strip()
    entries = git(repo, "ls-tree", "-r", "-z", sha).split(b"\0")
    files = []
    blobs = {}
    for entry in filter(None, entries):
        meta, raw_path = entry.split(b"\t", 1)
        mode, typ, oid = meta.decode().split()
        path = raw_path.decode()
        if not selected(path):
            continue
        if typ != "blob" or mode not in {"100644", "100755"}:
            raise ValueError(f"Unsupported Git entry: {path}")
        data = git(repo, "cat-file", "blob", oid)
        if blob_sha(data) != oid:
            raise ValueError(f"Git blob failed verification: {path}")
        data.decode("utf-8-sig")  # This export is a text-only research module.
        files.append({"path": path, "sha": oid, "size": len(data)})
        blobs[path] = data
    if set(blobs) & DEPENDENCIES != DEPENDENCIES:
        raise ValueError(f"Missing dependencies: {DEPENDENCIES - set(blobs)}")
    if not all(any(p.startswith(prefix) for p in blobs) for prefix in PREFIXES):
        raise ValueError("Upstream historical module is incomplete")
    return manifest(sha, files), blobs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=pathlib.Path)
    parser.add_argument("--ref", required=True, help="Pinned commit or known ref")
    parser.add_argument("--apply", action="store_true", help="Write the reviewed snapshot")
    args = parser.parse_args()
    old = json.loads(MANIFEST.read_text(encoding="utf-8"))
    # A newly allowed directory cannot be in the previous snapshot yet.
    covered = [p for p in PREFIXES if any(f["path"].startswith(p) for f in old["files"])]
    errors = validate_snapshot(old, prefixes=covered)
    if errors:
        raise SystemExit("Refusing to overwrite modified snapshot:\n" + "\n".join(errors))
    new, blobs = extract(args.upstream, args.ref)
    before = {f["path"]: f["sha"] for f in old["files"]}
    after = {f["path"]: f["sha"] for f in new["files"]}
    added = sorted(after.keys() - before.keys())
    removed = sorted(before.keys() - after.keys())
    changed = sorted(p for p in before.keys() & after.keys() if before[p] != after[p])
    for p in added:
        target = ROOT / p
        if target.exists() or target.is_symlink():
            raise SystemExit(f"Refusing to overwrite non-imported path: {p}")
    print(f"Upstream {old['commit']} -> {new['commit']}")
    for label, paths in (("ADD", added), ("CHANGE", changed), ("REMOVE", removed)):
        for p in paths:
            print(label, p)
    print(f"{len(added)} added, {len(changed)} changed, {len(removed)} removed")
    if not args.apply:
        print("Dry run only; use --apply to write this snapshot.")
        return
    for p in added + changed:
        target = ROOT / p
        target.parent.mkdir(parents=True, exist_ok=True)
        if ROOT.resolve() not in target.resolve().parents:
            raise SystemExit(f"Unsafe destination: {p}")
        target.write_bytes(blobs[p])
    for p in removed:
        (ROOT / p).unlink()
    MANIFEST.write_text(json.dumps(new, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    errors = validate_snapshot(new)
    if errors:
        raise SystemExit("\n".join(errors))
    print("Import verified. Review, test and commit manually; no push or release performed.")


if __name__ == "__main__":
    main()
