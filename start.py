"""Starter fuer VOB-Check.

Startet das FastAPI-Backend IN-PROCESS (nicht als Subprozess),
das Next.js-Frontend als Subprozess und oeffnet den Browser GENAU EINMAL.
"""

import os
import signal
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path


# Globale Prozessliste zum Aufraeumen
_CHILD_PROCESSES: list[subprocess.Popen] = []
_BACKEND_THREAD: threading.Thread | None = None


def check_license_or_exit() -> None:
    """Prueft die Lizenz und beendet die App, wenn die Trial abgelaufen ist."""
    try:
        setup_paths()
        from app.core.license import get_license_status, is_trial_expired

        if is_trial_expired():
            status = get_license_status()
            print()
            print("=" * 60)
            print("  TESTVERSION ABGELAUFEN")
            print("=" * 60)
            print(f"  Die Testversion ist am {status['expiry_date']} abgelaufen.")
            print("  Bitte kontaktieren Sie den Entwickler fuer die Vollversion.")
            print()
            input("  Druecken Sie Enter zum Beenden...")
            import sys as _sys
            _sys.exit(1)
    except Exception as e:
        print(f"[WARNUNG] Lizenzpruefung fehlgeschlagen: {e}")


def get_base_dir() -> Path:
    """Liefert das Basisverzeichnis (neben der .exe oder im Projekt)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


def get_version() -> str:
    """Liest die aktuelle Version aus version.txt (INI-Format)."""
    base = get_base_dir()
    version_file = base / "version.txt"
    if version_file.exists():
        try:
            content = version_file.read_text(encoding="utf-8")
            for line in content.splitlines():
                line = line.strip()
                if line.startswith("Number="):
                    return line.split("=", 1)[1].strip()
        except Exception:
            pass
    return "0.0.0"


def setup_paths() -> None:
    """Setzt PATH fuer Node.js, Tesseract, Poppler und importiert app."""
    base = get_base_dir()

    # 1) Node.js zum PATH hinzufuegen
    node_dir = base / "_internal" / "node"
    if node_dir.exists():
        os.environ["PATH"] = str(node_dir) + os.pathsep + os.environ.get("PATH", "")

    # 2) Tesseract zum PATH + TESSERACT_CMD
    tesseract_dir = base / "_internal" / "tesseract"
    if tesseract_dir.exists():
        os.environ["PATH"] = str(tesseract_dir) + os.pathsep + os.environ.get("PATH", "")
        for exe_name in ["tesseract.exe", "tesseract"]:
            tesseract_exe = tesseract_dir / exe_name
            if tesseract_exe.exists():
                os.environ["TESSERACT_CMD"] = str(tesseract_exe)
                break

    # 3) Poppler zum PATH + POPPLER_PATH (mehrere Kandidaten durchsuchen)
    poppler_candidates = [
        base / "_internal" / "poppler",
        base / "_internal" / "poppler" / "Library" / "bin",
        base / "_internal" / "poppler" / "bin",
    ]
    for poppler_dir in poppler_candidates:
        if poppler_dir.exists() and (poppler_dir / "pdftoppm.exe").exists():
            os.environ["POPPLER_PATH"] = str(poppler_dir)
            os.environ["PATH"] = str(poppler_dir) + os.pathsep + os.environ.get("PATH", "")
            break

    # 4) Backend-Code importierbar machen
    if getattr(sys, "frozen", False):
        internal = base / "_internal"
        if str(internal) not in sys.path:
            sys.path.insert(0, str(internal))
    else:
        backend = base / "backend"
        if str(backend) not in sys.path:
            sys.path.insert(0, str(backend))

def start_backend_inprocess() -> threading.Thread:
    """Startet das FastAPI-Backend in einem eigenen Thread."""
    import uvicorn
    from app.main import app as fastapi_app

    def run():
        uvicorn.run(
            fastapi_app,
            host="127.0.0.1",
            port=8000,
            log_level="warning",
            access_log=False,
        )

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread


def find_node() -> str:
    """Sucht die Node.js-Binary."""
    base = get_base_dir()
    candidates = [
        base / "_internal" / "node" / "node.exe",
        base / "_internal" / "node" / "node",
        base / "node" / "node.exe",
        base / "node" / "node",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return "node"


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
    # Wine-spezifisch
    try:
        subprocess.run(["wineserver", "-k"], timeout=5, capture_output=True)
    except Exception:
        pass


def signal_handler(signum, frame):
    print()
    print("Abbruch angefordert...")
    cleanup()
    sys.exit(0)


def main() -> int:
    print("=" * 60)
    print("  VOB-Check wird gestartet...")
    print(f"  Version: {get_version()}")
    print("=" * 60)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # 1) Pfade einrichten
    print("[1/4] Pfade einrichten...")
    setup_paths()
    print("      OK")

    # 1.5) Lizenz pruefen
    check_license_or_exit()

    # 2) Backend starten (in-process!)
    print("[2/4] Backend startet auf http://127.0.0.1:8000 ...")
    try:
        global _BACKEND_THREAD
        _BACKEND_THREAD = start_backend_inprocess()
    except Exception as e:
        print(f"FEHLER: Backend konnte nicht gestartet werden: {e}")
        import traceback
        traceback.print_exc()
        return 1

    if not wait_for_server("http://127.0.0.1:8000/health", timeout=30):
        print("FEHLER: Backend antwortet nicht innerhalb von 30 Sekunden.")
        cleanup()
        return 1
    print("      Backend bereit.")

    # 3) Frontend starten
    print("[3/4] Frontend startet auf http://127.0.0.1:3000 ...")
    frontend = start_frontend()
    _CHILD_PROCESSES.append(frontend)

    if not wait_for_server("http://127.0.0.1:3000", timeout=30):
        print("FEHLER: Frontend antwortet nicht innerhalb von 30 Sekunden.")
        cleanup()
        return 1
    print("      Frontend bereit.")

    # 4) Browser GENAU EINMAL oeffnen
    print("[4/4] Browser wird geoeffnet ...")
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

    # Warten, bis Frontend endet
    try:
        while True:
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
