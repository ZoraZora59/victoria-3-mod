"""Project entry point extending Clausewitz MCP with Vic3 patch and language selection."""

import json
from pathlib import Path
import re

from clausewitz_mcp import games, localisation, server
from clausewitz_mcp.index import Workspace
from fastmcp.exceptions import ToolError

from inspect_environment import REPOSITORY, game_install, steam_libraries


class VictoriaWorkspace(Workspace):
    def resolve(self, rel: str, source: str | None = None):
        # The upstream index keys use native separators; MCP callers often use '/' on Windows.
        return super().resolve(str(Path(rel)), source)


server.ws = VictoriaWorkspace()


@server.mcp.tool
def open_victoria3_workspace(mod_roots: list[str] | None = None, game_root: str | None = None,
                             docs_dir: str | None = None) -> dict:
    """Index the installed Victoria 3 game and optional unpacked mods (absolute paths in load order).
    Auto-select the prepared docs for the installed patch. docs_dir overrides this with a
    prepared MCP-format directory. Run again to refresh after changing files.
    """
    root, _, build = game_install(steam_libraries(None), Path(game_root) if game_root else None)
    if not root or not (root / "game" / "common" / "production_methods").is_dir():
        raise ToolError("Victoria 3 installation not found. Set game_root to its installation folder.")
    settings = root / "launcher" / "launcher-settings.json"
    version = json.loads(settings.read_text(encoding="utf-8-sig")).get("rawVersion") if settings.is_file() else None
    docs = Path(docs_dir).resolve() if docs_dir else None
    origin = "explicit" if docs else None
    if docs is None and version:
        base = REPOSITORY / ".tools" / "script-docs"
        for origin_label, folder in [("local export", f"local-{version}"), ("community digest", version)]:
            candidate = base / folder / "mcp"
            if (candidate / "effects.log").is_file() and (candidate / "triggers.log").is_file():
                docs, origin = candidate, origin_label
                break

    fresh = VictoriaWorkspace()
    fresh.configure(str(root), mod_roots, str(docs) if docs else None, "vic3")
    stats = fresh.reindex()
    server.ws = fresh
    return {"game_root": str(root), "version": version, "steam_build": build,
            "mod_roots": [str(path) for path in fresh.mod_roots], "index": vars(stats),
            "docs_source": origin, "docs_dir": str(docs) if docs else None,
            "doc_entries_by_kind": fresh.docs.kinds()}


@server.mcp.tool
def lookup_vic3_localisation(key: str, language: str = "simp_chinese") -> dict:
    """Find all exact definitions of a localisation key in one language. Includes file and line
    from vanilla and the configured mods. Duplicate hits identify candidates for in-game checking.
    """
    ws = server.ws
    if not ws.indexed or not ws.game_root:
        raise ToolError("Call open_victoria3_workspace first.")
    if not re.fullmatch(r"[a-z][a-z_]*", language):
        raise ToolError("Use a language folder name such as simp_chinese or english.")
    if not key or "\n" in key or "\r" in key:
        raise ToolError("Pass one nonempty localisation key.")
    matches = []
    encoded_key = key.encode("utf-8")
    # Vanilla stores language folders directly under localization/. Mods can also use
    # nested folders, for example replace/; select by the language header in the file.
    sources = [("vanilla", ws.game_root), *((str(root), root) for root in ws.mod_roots)]
    for name, root in sources:
        base = games.script_root(root)
        for loc_dir in games.loc_dirs(root):
            for path in sorted(loc_dir.rglob("*.yml")):
                suffix = re.search(r"_l_([a-z_]+)$", path.stem)
                if suffix and suffix[1] != language:
                    continue
                if encoded_key not in path.read_bytes():
                    continue
                rel = path.relative_to(base).as_posix()
                entries, _ = localisation.parse_file(path, rel)
                for entry in entries:
                    if entry.key == key and entry.language == f"l_{language}":
                        matches.append({"source": name, **entry.as_dict()})
    return {"key": key, "language": language, "matches": matches}


if __name__ == "__main__":
    server.mcp.run()
