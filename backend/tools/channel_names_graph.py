"""Build/check an isolated documentary graph; no app, SQL or provider access."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "graphify-out/channel-names-20261201/graph.json"
SOURCES = (
    "frontend/src/institution/Channels.tsx",
    "backend/app/institutional/channels.py",
    "frontend/src/test/channelNames.test.tsx",
    "backend/tests/test_channel_inbox_labels.py",
    "docs/reports/CHANNEL_NAMES_20261201.md",
    "artifacts/live/channel-names-20261201.json",
    "backend/tools/channel_names_graph.py",
)
RELATIONS = (
    (0, 1, "uses_cosmetic_save"),
    (2, 0, "tests"),
    (3, 1, "tests_connection_preservation"),
    (4, 0, "documents"),
    (4, 5, "records_validation"),
    (6, 4, "checks_documentary_provenance"),
)


def snapshot():
    return {
        "scope": "Channel names; documentary provenance only, not live acceptance",
        "hash_encoding": "UTF-8 with LF line endings",
        "nodes": [{"id": path, "sha256_utf8_lf": hashlib.sha256(
            (ROOT / path).read_text(encoding="utf-8").encode("utf-8")).hexdigest()} for path in SOURCES],
        "edges": [{"source": SOURCES[a], "target": SOURCES[b], "relation": rel}
                  for a, b, rel in RELATIONS],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "check"))
    args = parser.parse_args()
    expected = snapshot()
    if args.command == "build":
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(expected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ok = OUT.exists() and json.loads(OUT.read_text(encoding="utf-8")) == expected
    print(json.dumps({"ok": ok, "nodes": len(SOURCES), "edges": len(RELATIONS)}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
