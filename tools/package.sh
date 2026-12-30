#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="${1:?Provide an absolute ZIP output path}"
[[ "$out" = /* && "$out" = *.zip && ! -e "$out" ]] || { echo "Choose a new absolute .zip path"; exit 2; }
[[ -z "$(git status --porcelain)" ]] || { echo "Commit reviewed source first"; exit 2; }
git archive --format=zip --prefix=9antra/ HEAD > "$out"
python - "$out" <<'PY'
import re,sys,zipfile
from pathlib import PurePosixPath
with zipfile.ZipFile(sys.argv[1],"a") as z:
    z.comment=b""
    assert z.testzip() is None
    for name in z.namelist():
        if name.endswith("/"): continue
        p=PurePosixPath(name)
        assert p.parts[0]=="9antra" and ".." not in p.parts
        assert not set(p.parts)&{".git",".venv","__pycache__","data","node_modules",".codex"}
        assert p.suffix in {".md",".py",".js",".html",".css",".sh",".txt"} or p.name in {"LICENSE",".gitignore"}
        text=z.read(name).decode("utf-8")
        assert not re.search(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bghp_[A-Za-z0-9]{30,}\b|\bsk-[A-Za-z0-9]{30,}\b",text), f"Possible credential: {name}"
    print("ZIP integrity, source paths and heuristic credential scan passed")
PY
