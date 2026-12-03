"""Read-only Victoria 3 development environment inventory (Python 3.10+)."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys


APP_MANIFEST = "appmanifest_529340.acf"
REPOSITORY = Path(__file__).resolve().parents[1]


def registry_value(hive_name: str, key: str, value_name: str) -> str:
    if sys.platform != "win32":
        return ""
    import winreg

    try:
        with winreg.OpenKey(getattr(winreg, hive_name), key) as entry:
            return os.path.expandvars(winreg.QueryValueEx(entry, value_name)[0])
    except OSError:
        return ""


def read_optional(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return ""


def steam_libraries(override: Path | None) -> list[Path]:
    if override:
        roots = [override]
    else:
        roots = []
        for hive, key, field in (
            ("HKEY_CURRENT_USER", r"Software\Valve\Steam", "SteamPath"),
            ("HKEY_LOCAL_MACHINE", r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
            ("HKEY_LOCAL_MACHINE", r"SOFTWARE\Valve\Steam", "InstallPath"),
        ):
            value = registry_value(hive, key, field)
            if value:
                roots.append(Path(value))
        if program_files := os.getenv("ProgramFiles(x86)"):
            roots.append(Path(program_files) / "Steam")

    libraries = []
    for root in dict.fromkeys(roots):
        if not (root / "steamapps").is_dir():
            continue
        libraries.append(root.resolve())
        vdf = read_optional(root / "steamapps" / "libraryfolders.vdf")
        # Current Steam writes "path" keys. Older VDFs list numbered absolute paths.
        for match in re.finditer(r'(?im)^\s*"(?:path|\d+)"\s+"([^"\r\n]+)"', vdf):
            library = Path(match[1].replace("\\\\", "\\"))
            if library.is_absolute():
                libraries.append(library.resolve())
    return list(dict.fromkeys(libraries))


def game_install(libraries: list[Path], override: Path | None):
    if override:
        override = override.resolve()
        steamapps_dirs = [override.parent.parent, *(lib / "steamapps" for lib in libraries)]
    else:
        steamapps_dirs = [lib / "steamapps" for lib in libraries]
    for steamapps in dict.fromkeys(steamapps_dirs):
        manifest = steamapps / APP_MANIFEST
        fields = dict(re.findall(r'^\s*"(installdir|buildid)"\s+"([^"]+)"',
                                 read_optional(manifest), re.MULTILINE))
        if "installdir" not in fields:
            continue
        root = (steamapps / "common" / fields["installdir"]).resolve()
        if (override is None or override == root) and (root / "game" / "common").is_dir():
            return root, manifest, fields.get("buildid")
    return override, None, None


def user_game_dir() -> Path:
    # "Personal" follows Windows' Documents redirection, including OneDrive.
    personal = registry_value("HKEY_CURRENT_USER",
                              r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
                              "Personal")
    documents = Path(personal) if personal else Path.home() / "Documents"
    return documents / "Paradox Interactive" / "Victoria 3"


def existing_paths(root: Path, names: tuple[str, ...]) -> dict[str, bool]:
    return {name: (root / name).exists() for name in names}


def inventory(args):
    libraries = steam_libraries(args.steam_root)
    root, manifest, build = game_install(libraries, args.game_root)
    data_found = bool(root and (root / "game" / "common").is_dir())
    settings = {}
    if data_found:
        settings = json.loads(read_optional(root / "launcher" / "launcher-settings.json") or "{}")

    user = (args.user_dir or user_game_dir()).resolve()
    revision = read_optional(user / "logs" / "code_revisions.log")
    branch = re.search(r"\bgame_branch:\s*([^\r\n]+)", revision)
    report = {
        "steam_libraries": [str(path) for path in libraries],
        "game_root": str(root) if root else None,
        "game_data_found": data_found,
        "launcher_version": settings.get("version"),
        "raw_version": settings.get("rawVersion"),
        "steam_manifest": str(manifest) if manifest else None,
        "steam_build_id": build,
        "install_paths": existing_paths(root, (
            "binaries/victoria3.exe", "launcher/launcher-settings.json", "game/common",
            "game/events", "game/localization/simp_chinese", "game/gui", "game/map_data",
            "game/tools/scripted_tests/scripted_tests.md",
        )) if root else {},
        "user_dir": str(user),
        "user_dir_exists": user.is_dir(),
        "user_paths": existing_paths(user, ("mod", "docs", "logs", "logs/error.log", "logs/game.log")),
        "last_logged_game_branch": branch[1].strip() if branch else None,
        "python": sys.executable,
        "python_version": sys.version.split()[0],
        "commands_on_path": {name: shutil.which(name) for name in
                             ("git", "rg", "pwsh", "code", "vic3-tiger")},
        "repo_vic3_tiger": [str(path) for path in
                            sorted((REPOSITORY / ".tools").glob("vic3-tiger*/vic3-tiger.exe"))],
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-root", type=Path, help="Installation folder that contains game/ and binaries/")
    parser.add_argument("--steam-root", type=Path, help="Steam folder that contains steamapps/")
    parser.add_argument("--user-dir", type=Path, help="Victoria 3 user folder that contains logs/ and mod/")
    args = parser.parse_args()
    try:
        report = inventory(args)
    except (OSError, ValueError) as error:
        print(f"Could not read environment: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["game_data_found"]:
        print("Game data not found. Supply --game-root pointing to the installation.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
