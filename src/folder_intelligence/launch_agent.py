"""LaunchAgent di macOS che avvia il servizio in background (installa, togli, stato)."""

from __future__ import annotations

import os
import plistlib
import subprocess
import sys
from pathlib import Path

from .audit import app_home

LABEL = "com.folderintelligence.background"


def plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"


def plist_content() -> dict:
    log = str(app_home() / "background.log")
    env = {k: v for k, v in os.environ.items() if k.startswith("FI_") and k not in ("FI_MASTER_KEY",)}
    return {
        "Label": LABEL,
        # taskpolicy -b: QoS "background" (core efficienti, I/O a bassa priorità)
        "ProgramArguments": ["/usr/sbin/taskpolicy", "-b", sys.executable, "-m", "folder_intelligence",
                             "--background"],
        "RunAtLoad": True,
        "KeepAlive": True,
        "ProcessType": "Background",
        "LowPriorityIO": True,
        "Nice": 10,
        "StandardOutPath": log,
        "StandardErrorPath": log,
        "EnvironmentVariables": env,
    }


def _launchctl(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["launchctl", *args], capture_output=True, text=True, timeout=20)


def install() -> str:
    path = plist_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    domain = f"gui/{os.getuid()}"
    _launchctl("bootout", f"{domain}/{LABEL}")  # se già installato, si ricarica
    with open(path, "wb") as f:
        plistlib.dump(plist_content(), f)
    r = _launchctl("bootstrap", domain, str(path))
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or f"launchctl exit {r.returncode}")
    return str(path)


def uninstall() -> bool:
    _launchctl("bootout", f"gui/{os.getuid()}/{LABEL}")
    if plist_path().exists():
        plist_path().unlink()
        return True
    return False


def status() -> dict:
    r = _launchctl("print", f"gui/{os.getuid()}/{LABEL}")
    from .background import _load_status

    st = _load_status()
    return {"installed": plist_path().exists(), "running": r.returncode == 0 and "state = running" in r.stdout,
            "loaded": r.returncode == 0, "total_completed": st.get("total", 0), "last_run": st.get("last_run")}
