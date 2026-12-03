"""Install and run the pinned Windows Victoria 3 Tiger validator."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.request
import zipfile


VERSION = "1.19.0"
URL = (
    f"https://github.com/amtep/tiger/releases/download/v{VERSION}/"
    f"vic3-tiger-windows-v{VERSION}.zip"
)
ARCHIVE_SHA256 = "45022a8fd91ed817f49712f35626d05c142715c8d0dc715c7b5bb7ac926ef8d7"
EXE_SHA256 = "a5737e8c3fdcb1fdbd5e45767033e429bcb5b46ef996415f6b6d25c6adedd333"
TOOL_DIR = Path(__file__).resolve().parents[1] / ".tools" / f"vic3-tiger-{VERSION}"
EXECUTABLE = TOOL_DIR / "vic3-tiger.exe"


def install():
    checksums = {
        EXECUTABLE.name: EXE_SHA256,
        "vic3-tiger.conf": "ac844ca18e3a14ade80ccba3ea2dd3fdd3d5a03293e2da1e8ef193cfaa263794",
        "LICENSE": "230184f60bae2feaf244f10a8bac053c8ff33a183bcc365b4d8b876d2b7f4809",
    }
    for name, expected in checksums.items():
        path = TOOL_DIR / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            break
    else:
        print(f"Verified local vic3-tiger {VERSION}: {EXECUTABLE}")
        return
    with urllib.request.urlopen(URL, timeout=90) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Downloaded archive does not match the pinned SHA-256.")
    TOOL_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        with tempfile.TemporaryDirectory(dir=TOOL_DIR) as staging_dir:
            for name in checksums:
                staged = Path(staging_dir) / name
                staged.write_bytes(archive.read(name))
                staged.replace(TOOL_DIR / name)
    print(f"Verified and installed vic3-tiger {VERSION}: {EXECUTABLE}")


def check(args):
    if not EXECUTABLE.is_file() or hashlib.sha256(EXECUTABLE.read_bytes()).hexdigest() != EXE_SHA256:
        raise ValueError("Pinned executable missing or changed. Run tools/tiger.py install.")
    command = [str(EXECUTABLE), "--json"]
    if args.game:
        command.extend(["--game", str(args.game.resolve())])
    if args.config:
        command.extend(["--config", str(args.config.resolve())])
    command.append(str(args.mod.resolve()))
    result = subprocess.run(command, stdout=subprocess.PIPE)
    if result.returncode:
        return 2
    reports = json.loads(result.stdout)
    if not isinstance(reports, list):
        raise ValueError("Unexpected Tiger report format.")
    if args.json:
        print(json.dumps(reports, ensure_ascii=False, indent=2))
    elif not reports:
        print("No Tiger findings.")
    else:
        for report in reports:
            print(f"[{report['severity']}] {report['key']} - {report['message']}")
            for location in report.get("locations", []):
                print(f"  {location['path']}:{location['linenr']}:{location['column']}")
            if report.get("info"):
                print(f"  {report['info']}")
    return int(any(report["severity"] in {"fatal", "error"} for report in reports))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("install", help="Download and verify the pinned upstream Windows release")
    validate = commands.add_parser("check", help="Validate a mod directory against the installed game")
    validate.add_argument("mod", type=Path, help="Mod root containing .metadata/metadata.json")
    validate.add_argument("--game", type=Path, help="Victoria 3 installation root (parent of game/)")
    validate.add_argument("--config", type=Path, help="Optional Tiger configuration file")
    validate.add_argument("--json", action="store_true", help="Write all upstream findings as JSON")
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("This helper uses the Windows build of vic3-tiger.")
    try:
        if args.action == "install":
            install()
            return 0
        return check(args)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print(f"Tiger: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
