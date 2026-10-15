"""Lizenz- und Zeitlimit-Pruefung fuer VOB-Check.

Zwei Modi:
- "trial":    30 Stunden Limit ab dem ersten Start
- "unlimited": kein Limit (Vollversion)

Der Modus wird ueber die Umgebungsvariable BAUPRUEF_MODE gesteuert.
Standard: "unlimited" (fuer Dev und Vollversion)
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path


# Modus: "trial" oder "unlimited"
# Wird beim Build gesetzt (siehe GitHub Action)
MODE = os.environ.get("BAUPRUEF_MODE", "unlimited")

# Trial-Laufzeit in Stunden
TRIAL_HOURS = 30


def _get_storage_path() -> Path:
    """Liefert den Pfad zur Lizenzdatei.

    - In der .exe: neben der .exe
    - Im Dev-Modus: im Projektordner
    """
    import sys

    if getattr(sys, "frozen", False):
        base = Path(sys.executable).parent
    else:
        base = Path(__file__).resolve().parents[3]
    return base / ".vob_check_license"


def _read_license() -> dict:
    """Liest die Lizenzdatei."""
    path = _get_storage_path()
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _write_license(data: dict) -> None:
    """Schreibt die Lizenzdatei."""
    path = _get_storage_path()
    try:
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError:
        pass


def get_first_start() -> datetime:
    """Liefert den ersten Startzeitpunkt (oder setzt ihn jetzt)."""
    data = _read_license()
    if "first_start" in data:
        try:
            return datetime.fromisoformat(data["first_start"])
        except (ValueError, TypeError):
            pass

    # Erster Start: jetzt
    now = datetime.now()
    data["first_start"] = now.isoformat()
    _write_license(data)
    return now


def is_trial_expired() -> bool:
    """Prueft, ob die Trial-Version abgelaufen ist."""
    if MODE != "trial":
        return False

    first_start = get_first_start()
    expiry = first_start + timedelta(hours=TRIAL_HOURS)
    return datetime.now() > expiry


def get_license_status() -> dict:
    """Liefert den aktuellen Lizenzstatus als Dictionary."""
    if MODE != "trial":
        return {
            "mode": "unlimited",
            "expired": False,
            "days_left": None,
            "expiry_date": None,
            "first_start": None,
        }

    first_start = get_first_start()
    expiry = first_start + timedelta(hours=TRIAL_HOURS)
    delta = expiry - datetime.now()
    days_left = max(0, delta.days)
    hours_left = max(0, int(delta.total_seconds() // 3600))

    return {
        "mode": "trial",
        "expired": is_trial_expired(),
        "days_left": days_left,
        "hours_left": hours_left,
        "expiry_date": expiry.isoformat(),
        "first_start": first_start.isoformat(),
    }
