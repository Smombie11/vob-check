"""Starter fuer VOB-Check.

Startet Backend (FastAPI) + Frontend (Next.js) und oeffnet den Browser
GENAU EINMAL.
"""

import os
import signal
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path


# Globale Prozessliste zum Aufraeumen
_CHILD_PROCESSES: list[subprocess.Popen] = []


def get_base_dir() -> Path:
    """Liefert das Basisverzeichnis (neben der .exe oder im Projekt)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


def find_node() -> str:
    """Sucht die Node.js-Binary."""
    base = get_base_dir()
    candidates = [
        base / "_internal" / "node" / "node.exe",
        base / "node" / "node.exe",
        base / "_internal" / "node" / "node",
        base / "node" / "node",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return "node"


def find_tesseract() -> str | None:
    """Sucht Tesseract."""
    base = get_base_dir()
    candidates = [
        base / "_internal" / "tesseract" / "tesseract.exe",
        base / "tesseract" / "tesseract.exe",
        base / "_internal" / "tesseract" / "tesseract",
        base / "tesseract" / "tesseract",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return None


def find_poppler() -> str | None:
    """Sucht Poppler."""
    base = get_base_dir()
    candidates = [
        base / "_internal" / "poppler",
        base / "poppler",
    ]
    for c in candidates:
        if c.exists() and c.is_dir():
            return str(c)
    return None


def start_backend() -> subprocess.Popen:
    """Startet das FastAPI-Backend."""
    base = get_base_dir()

    # Umgebungsvariablen fuer Tesseract + Poppler setzen
    env = os.environ.copy()

    tesseract = find_tesseract()
    if tesseract:
        env["TESSERACT_CMD"] = tesseract
        env["PATH"] = str(Path(tesseract).parent) + os.pathsep + env.get("PATH", "")

    poppler = find_poppler()
    if poppler:
        env["POPPLER_PATH"] = poppler
        env["PATH"] = poppler + os.pathsep + env.get("PATH", "")

    if getattr(sys, "frozen", False):
        # In der .exe: uvicorn aus demselben Python starten
        cmd = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"]
        cwd = str(base)
    else:
        cmd = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"]
        cwd = str(base / "backend")

    return subprocess.Popen(cmd, cwd=cwd, env=env)


def start_frontend() -> subprocess.Popen:
    """Startet den Next.js-Standalone-Server."""
    base = get_base_dir()

    if getattr(sys, "frozen", False):
        frontend_dir = base / "_internal" / "frontend" / "standalone"
    else:
        frontend_dir = base / "frontend" / ".next" / "standalone"

    if not frontend_dir.exists():
        print(f"FEHLER: Frontend-Ordner nicht gefunden: {frontend_dir}")
        sys.exit(1)

    node = find_node()
    env = os.environ.copy()
    env["PORT"] = "3000"
    env["HOSTNAME"] = "127.0.0.1"

    return subprocess.Popen(
        [node, "server.js"],
        cwd=str(frontend_dir),
        env=env,
    )


def wait_for_server(url: str, timeout: float = 30.0) -> bool:
    """Wartet, bis ein Server antwortet (mit Timeout)."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status < 500:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def cleanup() -> None:
    """Beendet alle Kindprozesse sauber."""
    print()
    print("Beende alle Prozesse...")
    for proc in _CHILD_PROCESSES:
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    # Wine-spezifisch: wineserver beenden (falls vorhanden)
    try:
        subprocess.run(["wineserver", "-k"], timeout=5, capture_output=True)
    except Exception:
        pass


def signal_handler(signum, frame):
    """Reagiert auf Strg+C."""
    print()
    print("Abbruch angefordert...")
    cleanup()
    sys.exit(0)


def main() -> int:
    print("=" * 60)
    print("  VOB-Check wird gestartet...")
    print("=" * 60)

    # Signal-Handler fuer Strg+C
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # 1) Backend starten
    print("[1/3] Backend startet auf http://127.0.0.1:8000 ...")
    backend = start_backend()
    _CHILD_PROCESSES.append(backend)

    if not wait_for_server("http://127.0.0.1:8000/health", timeout=20):
        print("FEHLER: Backend antwortet nicht innerhalb von 20 Sekunden.")
        print("       App wird beendet.")
        cleanup()
        return 1
    print("      Backend bereit.")

    # 2) Frontend starten
    print("[2/3] Frontend startet auf http://127.0.0.1:3000 ...")
    frontend = start_frontend()
    _CHILD_PROCESSES.append(frontend)

    if not wait_for_server("http://127.0.0.1:3000", timeout=20):
        print("FEHLER: Frontend antwortet nicht innerhalb von 20 Sekunden.")
        print("       App wird beendet.")
        cleanup()
        return 1
    print("      Frontend bereit.")

    # 3) Browser GENAU EINMAL oeffnen
    print("[3/3] Browser wird geoeffnet ...")
    try:
        webbrowser.open("http://127.0.0.1:3000")
    except Exception as e:
        print(f"WARNUNG: Browser konnte nicht geoeffnet werden: {e}")
        print("         Bitte manuell oeffnen: http://127.0.0.1:3000")

    print()
    print("=" * 60)
    print("  VOB-Check laeuft. Fenster nicht schliessen!")
    print("  Zum Beenden: Strg+C druecken.")
    print("=" * 60)

    # Warten, bis einer der Prozesse endet
    try:
        while True:
            if backend.poll() is not None:
                print("Backend wurde beendet.")
                break
            if frontend.poll() is not None:
                print("Frontend wurde beendet.")
                break
            time.sleep(1)
    except KeyboardInterrupt:
        pass

    cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(main())
