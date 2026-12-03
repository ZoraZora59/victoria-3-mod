"""Install the pinned Clausewitz MCP in this checkout and register its local path."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib


ROOT = Path(__file__).resolve().parents[1]
CHECKOUT = ROOT / ".tools" / "clausewitz-mcp"
REMOTE = "https://github.com/jacklenzotti/clausewitz-mcp.git"
COMMIT = "11724f3608f58c63d7882f075645cb5c19050680"


def git(*args, capture=False):
    result = subprocess.run(["git", "-C", str(CHECKOUT), *args], check=True,
                            capture_output=capture, text=True, encoding="utf-8")
    return result.stdout.strip() if capture else None


def install():
    for command in ["git", "uv"]:
        if not shutil.which(command):
            raise ValueError(f"Missing executable on PATH: {command}")
    if not CHECKOUT.exists():
        CHECKOUT.parent.mkdir(exist_ok=True)
        subprocess.run(["git", "clone", "--no-checkout", REMOTE, str(CHECKOUT)], check=True)
        git("checkout", "--detach", COMMIT)
    elif (not (CHECKOUT / ".git").is_dir() or
          git("rev-parse", "HEAD", capture=True) != COMMIT or
          git("status", "--porcelain", "--untracked-files=normal", capture=True)):
        raise ValueError(f"Expected a clean checkout of {COMMIT} in {CHECKOUT}. Check its contents.")
    subprocess.run(["uv", "--no-cache", "sync", "--directory", str(CHECKOUT), "--python",
                    sys.executable, "--frozen", "--no-dev", "--link-mode", "copy"], check=True)

    python = CHECKOUT / ".venv" / "Scripts" / "python.exe"
    config = ROOT / ".codex" / "config.toml"
    entry = {
        "command": str(python),
        "args": ["-X", "utf8", str(ROOT / "scripts" / "vic3_mcp.py")],
        "cwd": str(CHECKOUT),
        "startup_timeout_sec": 45,
        "tool_timeout_sec": 300,
        "env": {"PYTHONUTF8": "1", "FASTMCP_SHOW_SERVER_BANNER": "false",
                "FASTMCP_CHECK_FOR_UPDATES": "off"},
    }
    contents = config.read_bytes() if config.exists() else b""
    previous = tomllib.loads(contents.decode("utf-8-sig")).get("mcp_servers", {}).get("vic3")
    if previous == entry:
        print(f"MCP already configured in {config}")
        return
    section = ["[mcp_servers.vic3]"]
    for key, value in entry.items():
        if key != "env":
            section.append(f"{key} = {json.dumps(value, ensure_ascii=False)}")
    section.extend(["", "[mcp_servers.vic3.env]"])
    section.extend(f"{key} = {json.dumps(value)}" for key, value in entry["env"].items())
    table = "\n".join(section) + "\n"
    if previous is not None:
        raise ValueError(f"Existing vic3 entry differs in {config}. Review these settings:\n{table}")
    config.parent.mkdir(exist_ok=True)
    with config.open("ab") as stream:
        stream.write((("\n\n" if contents else "") + table).encode("utf-8"))
    print(f"Registered vic3 in {config}")


if __name__ == "__main__":
    try:
        install()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
