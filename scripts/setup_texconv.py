"""Install the pinned Microsoft DirectXTex x64 texconv executable in this checkout."""

import hashlib
from pathlib import Path
import sys
import tempfile
from urllib.request import urlopen


TAG = "may2026"
URL = f"https://github.com/microsoft/DirectXTex/releases/download/{TAG}/texconv.exe"
SHA256 = "dcfdec10244e02cf5037fba089c55fb7e1326b1c8181742d77d15fa5cb5eef06"
SIZE = 966480
TOOL_DIR = Path(__file__).resolve().parents[1] / ".tools" / f"texconv-{TAG}"


def install() -> Path:
    executable = TOOL_DIR / "texconv.exe"
    if executable.is_file() and hashlib.sha256(executable.read_bytes()).hexdigest() == SHA256:
        return executable
    with urlopen(URL, timeout=45) as response:
        data = response.read(SIZE + 1)
    if len(data) != SIZE or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("下载内容未通过微软发行文件的 SHA-256 与长度校验。")
    TOOL_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TOOL_DIR) as staging:
        candidate = Path(staging) / executable.name
        candidate.write_bytes(data)
        candidate.replace(executable)
    return executable


if __name__ == "__main__":
    try:
        print(install())
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
