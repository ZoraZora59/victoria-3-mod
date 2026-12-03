"""Prepare Victoria 3 script_docs and a normalized Clausewitz MCP index (Python 3.10+)."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import urllib.request


CACHE = Path(__file__).resolve().parents[1] / ".tools" / "script-docs"
VERSION = "1.15.3"
COMMIT = "d77a1c02e69ce377d9d2a613118f5b29c266a165"
REPO = "Victoria-3-Modding-Co-op/Modding-Digests"
RAW_URL = f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/{VERSION}/docs"
# Git blob IDs recorded from the pinned tree. Verify cached files on every run.
BLOBS = {
    "custom_localization.log": "3dd83bcac4995b0d2b5d14897d873a45aa95aeae",
    "data_types_common.txt": "e0b0f2d605055a57d0a49a97c20ea4fc4213b3d9",
    "data_types_gui.txt": "c6063f1408cca1964d2fdb5bb913fd4c665bafa7",
    "data_types_internalclausewitzgui.txt": "e62f72a35dbf29824703d4f1b364bc1a3ce59953",
    "data_types_script.txt": "2c0e8b7fc3e821ac672315a6ed6a816fbe54e4ce",
    "data_types_uncategorized.txt": "0e8cb62636aee5d97bb2bf1b747465744ecd3b15",
    "effects.log": "349e3d5c78d7cde26228a5ed3f65969f9b7ef43c",
    "event_scopes.log": "d2c35247b017bd6649c6cb605ecbef889fd32d84",
    "event_targets.log": "fa60c3dffc5eec5d15be80f930f506388eb20a96",
    "modifiers.log": "c2539261192e2fd98909a249f08017d45264cfa8",
    "on_actions.log": "6f36c14f5105413b43b7797c0d51f74cc386af26",
    "triggers.log": "c5c948deb581c9306f092e1445fbadd20b4a9c99",
}

IDENTIFIER = r"([A-Za-z_][A-Za-z_0-9.]*)"
HEADINGS = {
    "effects.log": "## ",
    "triggers.log": "## ",
    "event_targets.log": "### ",
    "event_scopes.log": "",
    "modifiers.log": "",
    "on_actions.log": "",
}
RULE = re.compile(r"^\s*[-=_*]{3,}\s*$")
BOLD_FIELD = re.compile(r"^\*\*([^*]+?)\*\*:\s*(.*)$")
TARGET_FIELD = re.compile(r"^([A-Za-z][A-Za-z -]{0,28}):")


def git_blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def pinned_files(raw_dir: Path) -> dict[str, bytes]:
    result = {}
    for name, expected in BLOBS.items():
        path = raw_dir / name
        data = path.read_bytes() if path.is_file() else b""
        if git_blob(data) != expected:
            request = urllib.request.Request(f"{RAW_URL}/{name}", headers={"User-Agent": "Vic3-Mod-Docs"})
            with urllib.request.urlopen(request, timeout=45) as response:
                data = response.read()
            if git_blob(data) != expected:
                raise ValueError(f"{name}: download differs from Git blob {expected}")
        result[name] = data
    return result


def normalized_doc(filename: str, data: bytes) -> tuple[bytes, int]:
    # Some game-generated examples in the pinned dump contain malformed bytes.
    # Escape only those bytes in the index. The raw cache remains byte-exact.
    lines = data.decode("utf-8-sig", errors="backslashreplace").split("\n")
    prefix = HEADINGS[filename]
    heading = re.compile(prefix + IDENTIFIER + ("" if prefix else ":"))
    entries: dict[str, list[list[str]]] = {}
    body = None
    category = ""
    for line in lines:
        line = line.rstrip()
        if filename == "event_targets.log" and line == "Event Targets Saved from Code:":
            # This separate list names transient scopes saved by code, not scope links.
            break
        if filename == "modifiers.log" and line.startswith("--- ") and line.endswith(" ---"):
            category = line[4:-4]
            body = None
            continue
        if RULE.fullmatch(line):
            continue
        if match := heading.fullmatch(line):
            body = []
            entries.setdefault(match[1], []).append(body)
            if category:
                body.append(f"Category: {category}")
        elif body is not None:
            body.append(BOLD_FIELD.sub(r"\1: \2", line))
    if not entries:
        raise ValueError(f"{filename}: no recognized entries; inspect the raw export format")

    output = []
    for name, variants in entries.items():
        # docs.py keys by name. Keep overloaded links (e.g. law_type) together.
        block = [name]
        for number, variant in enumerate(variants, 1):
            if len(variants) > 1:
                block.append(f"Variant {number}:")
                # Avoid returning a mixture of different overloads' structured fields.
                variant = [TARGET_FIELD.sub(rf"Variant {number} \1:", line) for line in variant]
            while variant and not variant[-1]:
                variant.pop()
            block.extend(variant)
        output.append("\n".join(block))
    # Three rules also select docs.py's block parser for very small local exports.
    text = "---\n---\n---\n" + "\n---\n".join(output) + "\n"
    return text.encode("utf-8"), len(entries)


def write_changed(path: Path, data: bytes) -> None:
    if path.is_file() and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    staged = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            staged = Path(temp.name)
            temp.write(data)
        staged.replace(path)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)


def prepare(source: Path | None, version: str | None) -> dict:
    if source is None:
        dest = CACHE / VERSION
        files = pinned_files(dest / "raw")
        origin = f"https://github.com/{REPO}/tree/{COMMIT}/{VERSION}/docs"
    else:
        source = source.resolve(strict=True)
        if not source.is_dir():
            raise ValueError("--source must be the directory containing the exported .log and .txt files")
        dest = CACHE / f"local-{version or 'unversioned'}"
        files = {p.name: p.read_bytes() for p in source.iterdir()
                 if p.is_file() and p.suffix.lower() in (".txt", ".log")}
        origin = str(source)

    converted = {name: normalized_doc(name, files[name]) for name in HEADINGS if name in files}
    if not converted:
        raise ValueError(f"No supported script_docs filenames in {origin}")
    report = {
        "version": VERSION if source is None else version,
        "source": origin,
        "git_blob_ids": {name: git_blob(data) for name, data in sorted(files.items())},
        "mcp_entries_by_file": {name: count for name, (_, count) in converted.items()},
        "mcp_entries_total": sum(count for _, count in converted.values()),
    }
    # Finish parsing before updating any cached file. Repeated runs are byte-stable.
    provenance = dest / "provenance.json"
    previous = json.loads(provenance.read_text(encoding="utf-8")) if provenance.is_file() else {}
    for name, data in files.items():
        write_changed(dest / "raw" / name, data)
    for name, (data, _) in converted.items():
        write_changed(dest / "mcp" / name, data)
    for name in HEADINGS.keys() - converted.keys():
        (dest / "mcp" / name).unlink(missing_ok=True)
    if source is not None:
        for old in (dest / "raw").iterdir():
            digest = previous.get("git_blob_ids", {}).get(old.name)
            if old.is_file() and old.name not in files and digest and git_blob(old.read_bytes()) == digest:
                old.unlink()
    write_changed(provenance, (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode())
    print(f"Raw: {dest / 'raw'}")
    print(f"MCP: {dest / 'mcp'}")
    print(f"Source and blob IDs: {dest / 'provenance.json'}")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Read a local game-exported docs folder instead of GitHub")
    parser.add_argument("--version", help="Explicit game version of --source; omit if unknown")
    args = parser.parse_args()
    if args.version is not None and (not args.source or not re.fullmatch(r"\d+\.\d+(?:\.\d+){0,2}", args.version)):
        parser.error("--version expects a numeric version, e.g. 1.15.3, and requires --source")
    try:
        report = prepare(args.source, args.version)
    except (OSError, ValueError) as error:
        print(f"Script docs preparation failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report["mcp_entries_by_file"], indent=2))
    print(f"Total: {report['mcp_entries_total']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
