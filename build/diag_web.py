"""Gera o pacote web de DIAGNOSTICO (audio instrumentado) em build/out/diag/app. Nao publicar.

python build/diag_web.py [--serve]   (--serve sobe em localhost:8000)
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stage import make_stage  # noqa: E402

HOOK = "    audio.setup = partial("


def main() -> int:
    app = make_stage(HERE / "out" / "diag" / "app")
    src = (HERE / "web" / "main.py").read_text(encoding="utf-8")
    assert HOOK in src, "web/main.py mudou: ajuste o HOOK"
    hook = "    import diag\n    diag.install()\n    asyncio.ensure_future(diag.commands())\n"
    (app / "main.py").write_text(src.replace(HOOK, hook + HOOK), encoding="utf-8")
    shutil.copy(HERE / "web" / "jsonschema.py", app / "jsonschema.py")
    shutil.copy(HERE / "web" / "diag.py", app / "diag.py")
    cmd = [sys.executable, "-m", "pygbag", "--ume_block", "0", "--title", "Chaoscats"]
    if "--serve" not in sys.argv:
        cmd.append("--build")
    return subprocess.call(cmd + [str(app)])


if __name__ == "__main__":
    sys.exit(main())
