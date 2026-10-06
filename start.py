"""Starter fuer VOB-Check.

Startet Backend (FastAPI) + Frontend (Next.js) und oeffnet den Browser.
Wird in der .exe verwendet, kann aber auch im Dev-Modus genutzt werden.
"""

import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path


def get_base_dir() -> Path:
    """Liefert das Basisverzeichnis (neben der .exe oder im Projekt)."""
    if getattr(sys, "frozen", False):
        # In der .exe: neben der .exe
        return Path(sys.executable).parent
    # Im Dev-Modus: das Projektverzeichnis
    return Path(__file__).resolve().parent


def find_node() -> str:
    """Sucht die Node.js-Binary."""
    base = get_base_dir()

    # Kandidaten: in _internal/, in node/, oder im System-PATH
    candidates = [
        base / "_internal" / "node" / "node.exe",
        base / "node" / "node.exe",
        base / "_internal" / "node" / "node",
        base / "node" / "node",
    ]
    for c in candidates:
        if c.exists():
            return str(c)

    # Fallback: System-Node
    return "node"


def start_backend() -> subprocess.Popen:
    """Startet das FastAPI-Backend."""
    base = get_base_dir()

    # In der .exe: Backend ist ein eigener Prozess oder in-process
    # Im Dev-Modus: uvicorn
    if getattr(sys, "frozen", False):
        # In der .exe: starte uvicorn aus demselben Prozess?
        # Einfacher: als Subprozess mit dem eingebetteten Python
        uvicorn_cmd = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"]
    else:
        uvicorn_cmd = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"]

    return subprocess.Popen(
        uvicorn_cmd,
        cwd=str(base / "backend") if not getattr(sys, "frozen", False) else str(base),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )


def start_frontend() -> subprocess.Popen:
    """Startet den Next.js-Standalone-Server."""
    base = get_base_dir()

    # In der .exe: Frontend liegt unter _internal/frontend/standalone
    # Im Dev-Modus: frontend/.next/standalone
    if getattr(sys, "frozen", False):
        frontend_dir = base / "_internal" / "frontend" / "standalone"
    else:
        frontend_dir = base / "frontend" / ".next" / "standalone"

    node = find_node()

    env = os.environ.copy()
    env["PORT"] = "3000"
    env["HOSTNAME"] = "127.0.0.1"

    return subprocess.Popen(
        [node, "server.js"],
        cwd=str(frontend_dir),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )


def wait_for_server(url: str, timeout: float = 30.0) -> bool:
    """Wartet, bis ein Server antwortet."""
    import urllib.request
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status < 500:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def main() -> int:
    print("=" * 60)
    print("  VOB-Check wird gestartet...")
    print("=" * 60)

    # 1) Backend starten
    print("[1/3] Backend startet auf http://127.0.0.1:8000 ...")
    backend = start_backend()

    if not wait_for_server("http://127.0.0.1:8000/health", timeout=30):
        print("FEHLER: Backend antwortet nicht.")
        backend.terminate()
        return 1
    print("      Backend bereit.")

    # 2) Frontend starten
    print("[2/3] Frontend startet auf http://127.0.0.1:3000 ...")
    frontend = start_frontend()

    if not wait_for_server("http://127.0.0.1:3000", timeout=30):
        print("FEHLER: Frontend antwortet nicht.")
        backend.terminate()
        frontend.terminate()
        return 1
    print("      Frontend bereit.")

    # 3) Browser oeffnen
    print("[3/3] Browser wird geoeffnet ...")
    webbrowser.open("http://127.0.0.1:3000")
    print()
    print("=" * 60)
    print("  VOB-Check laeuft. Fenster nicht schliessen!")
    print("  Zum Beenden: Strg+C druecken.")
    print("=" * 60)

    try:
        # Warten, bis einer der Prozesse endet
        while True:
            if backend.poll() is not None:
                print("Backend wurde beendet.")
                break
            if frontend.poll() is not None:
                print("Frontend wurde beendet.")
                break
            time.sleep(1)
    except KeyboardInterrupt:
        print()
        print("Beenden...")

    # Aufraeumen
    backend.terminate()
    frontend.terminate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
