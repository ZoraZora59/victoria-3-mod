"""Create a local Victoria 3 mod under the repository's mods/ directory."""

import argparse
import json
from pathlib import Path
import re
import sys
import tempfile

from inspect_environment import REPOSITORY, game_install, steam_libraries


def installed_version() -> str:
    game, _, _ = game_install(steam_libraries(None), None)
    if game is not None:
        settings_path = game / "launcher" / "launcher-settings.json"
        if settings_path.is_file():
            settings = json.loads(settings_path.read_text(encoding="utf-8-sig"))
            if isinstance(settings, dict) and settings.get("rawVersion"):
                return settings["rawVersion"]
    raise ValueError("未找到已安装游戏的版本，请用 --game-version 指定目标版本。")


def create_mod(repository: Path, slug: str, name: str, game_version: str | None) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", slug):
        raise ValueError("slug 须以英文字母或数字开头，仅可包含英文字母、数字、短横线和下划线。")
    if re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", slug, re.IGNORECASE):
        raise ValueError(f"Windows 保留名称不能作为模组目录名：{slug}")
    name = name.strip()
    if not name:
        raise ValueError("模组显示名称不能为空。")
    if game_version is None:
        game_version = installed_version()
    if not isinstance(game_version, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.(?:[0-9]+|\*)", game_version):
        raise ValueError("目标版本格式示例：1.15.3 或 1.15.*。")

    metadata = {
        "name": name,
        "id": slug,
        "version": "0.1.0",
        "supported_game_version": game_version,
        "short_description": "",
        "tags": [],
        "relationships": [],
        "game_custom_data": {"multiplayer_synchronized": True},
    }
    content = json.dumps(metadata, ensure_ascii=False, indent=2) + "\n"
    mods = repository.resolve() / "mods"
    if mods.resolve() != mods:
        raise ValueError("mods 目录指向其他位置，无法保证文件写入仓库。")
    mods.mkdir(exist_ok=True)
    target = mods / slug
    # Finish writing before claiming the mod name. mkdir fails even for an empty existing mod.
    with tempfile.TemporaryDirectory(dir=mods, prefix=".new-mod-") as staging:
        descriptor_dir = Path(staging) / ".metadata"
        descriptor_dir.mkdir()
        (descriptor_dir / "metadata.json").write_text(content, encoding="utf-8", newline="\n")
        try:
            target.mkdir()
        except FileExistsError:
            raise ValueError(f"目标已存在，无法创建：{target}") from None
        try:
            descriptor_dir.rename(target / ".metadata")
        except OSError:
            target.rmdir()
            raise
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug", help="项目目录及模组 ID，例如 local_industry")
    parser.add_argument("--name", required=True, help="启动器中显示的模组名称，可用中文")
    parser.add_argument("--game-version", help="目标游戏版本，默认读取已安装 Steam 版的 rawVersion")
    args = parser.parse_args()
    try:
        target = create_mod(REPOSITORY, args.slug, args.name, args.game_version)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
