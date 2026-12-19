"""Verify that imported files match the recorded upstream Git blobs."""
import json
from import_upstream import MANIFEST, validate_snapshot


def main():
    doc = json.loads(MANIFEST.read_text(encoding="utf-8"))
    errors = validate_snapshot(doc)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Verified {len(doc['files'])} files from {doc['commit']}")


if __name__ == "__main__":
    main()
