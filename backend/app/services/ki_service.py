"""KI-Service fuer Groq (OpenAI-kompatible API).

Wird fuer:
- Fließtext-LV-Parsing (wenn der regelbasierte Parser scheitert)
- OCR-Fehler-Korrektur
- Pruefberichte (Klartext)

Verwendet Groq: https://console.groq.com/
Modelle: openai/gpt-oss-120b (beste Qualitaet), openai/gpt-oss-20b (schnell)
"""

import json
import re
from typing import Any

from openai import OpenAI

from app.core.config import settings


class KiService:
    """KI-Service auf Basis von Groq (OpenAI-kompatibel)."""

    def __init__(self) -> None:
        self._client: OpenAI | None = None

    @property
    def is_available(self) -> bool:
        """Prueft, ob ein Groq-API-Key konfiguriert ist."""
        from app.services.settings_service import settings_service

        return bool(settings_service.get_groq_api_key() or settings.groq_api_key)

    def _get_client(self) -> OpenAI:
        """Liefert den Groq-Client (lazy)."""
        if self._client is None:
            from app.services.settings_service import settings_service

            api_key = settings_service.get_groq_api_key() or settings.groq_api_key
            if not api_key:
                raise RuntimeError(
                    "GROQ_API_KEY ist nicht gesetzt. "
                    "Bitte in den Einstellungen eintragen oder in backend/.env."
                )
            self._client = OpenAI(
                base_url=settings.groq_base_url,
                api_key=api_key,
            )
        return self._client

    def reset_client(self) -> None:
        """Setzt den gecachten Client zurueck (nach Key-Aenderung)."""
        self._client = None

    def _chat(self, system: str, user: str, max_tokens: int = 4000, max_retries: int = 5) -> str:
        """Fuehrt einen Chat-Completion-Aufruf aus (mit Retry bei Rate-Limit)."""
        import time

        from openai import RateLimitError

        client = self._get_client()
        last_error: Exception | None = None

        for attempt in range(max_retries):
            try:
                response = client.chat.completions.create(
                    model=settings.groq_model,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    max_tokens=max_tokens,
                    temperature=0.0,
                )
                return (response.choices[0].message.content or "").strip()
            except RateLimitError as exc:
                last_error = exc

                error_text = str(exc)
                match = re.search(r"Requested\s+(\d+),\s*Limit\s+(\d+)", error_text, flags=re.IGNORECASE)
                if match:
                    requested = int(match.group(1))
                    limit = int(match.group(2))
                    if requested > limit:
                        raise ValueError(
                            f"Prompt zu groß: {requested} Token angefordert, Limit ist {limit}."
                        )

                retry_after = None
                response = getattr(exc, "response", None)
                headers = getattr(response, "headers", None)
                if headers is not None:
                    retry_after = headers.get("Retry-After") or headers.get("retry-after")
                if retry_after is None:
                    retry_after = getattr(exc, "retry_after", None)

                if retry_after is not None:
                    try:
                        wait = float(retry_after)
                    except (TypeError, ValueError):
                        wait = 1.0
                    print(
                        f"[KI] Rate-Limit erreicht. Retry-After-Header gefunden: {wait:.1f}s "
                        f"(Versuch {attempt + 1}/{max_retries})..."
                    )
                else:
                    wait = min(5 * (2 ** attempt), 80)
                    print(
                        f"[KI] Rate-Limit erreicht. Fallback-Backoff verwendet: {wait:.1f}s "
                        f"(Versuch {attempt + 1}/{max_retries})..."
                    )

                if wait <= 0:
                    wait = 1.0

                time.sleep(wait)

        if last_error is not None:
            raise last_error
        raise RuntimeError("KI-Aufruf fehlgeschlagen.")

    def parse_lv_positions(self, page_text: str) -> list[dict[str, Any]]:
        """Parst LV-Positionen aus einem Fließtext.

        Erwartet: Eine Seite OCR-Text.
        Rueckgabe: Liste von Positionen (dict mit oz, description, quantity,
        unit, unit_price, total_price).

        Beispiel-Antwort:
        [
          {"oz": "1.2", "description": "Meterrissplakette",
           "quantity": 1.0, "unit": "Stk", "unit_price": 50.0, "total_price": 50.0},
          ...
        ]
        """
        if not page_text or len(page_text.strip()) < 20:
            return []

        system = (
            "Du bist ein Parser fuer deutsche Bau-Leistungsverzeichnisse (LVs). "
            "Der Text kann zwei Formate haben:\n"
            "1. Pipe-getrennt: '| 1.2 | Meterrißplakette | 1.0 | Stk | 50.0 | 50.0 |'\n"
            "2. Zeilenbasiert: '1.2 Meterrißplakette 1.0 Stk 50.0 50.0'\n\n"
            "Extrahiere ALLE echten LV-Positionen aus dem Text. "
            "Eine Position hat IMMER:\n"
            "- eine OZ der Form '1.2', '3.4.1', '5.1.1.3' (Ziffern, Punkt-getrennt)\n"
            "- eine Beschreibung (String)\n"
            "- eine Menge mit Einheit (z.B. '1.0 Stk', '25.0 m')\n"
            "- einen Einzelpreis (EP)\n"
            "- einen Gesamtpreis (GP)\n\n"
            "Ignoriere:\n"
            "- Kopfzeilen wie 'Pos. | OZ | Beschreibung | Menge | Einheit | EP | GP'\n"
            "- Trennzeilen wie '-----|-----'\n"
            "- Seitennummern, Datumsangaben, Titel\n\n"
            "Antworte NUR mit einem JSON-Array, ohne Erklaerung, ohne Markdown.\n"
            "Format:\n"
            "[{\"oz\": \"1.2\", \"description\": \"Meterrißplakette\", "
            "\"quantity\": 1.0, \"unit\": \"Stk\", "
            "\"unit_price\": 50.0, \"total_price\": 50.0}, ...]\n\n"
            "Deutsche Zahlen: 1.234,56 -> 1234.56, 18,50 -> 18.50.\n"
            "Wenn ein Wert unklar ist: null.\n\n"
            "Beispiel:\n"
            "Eingabe: '| 1.2 | Meterrißplakette | 1.0 | Stk | 50.0 | 50.0 |'\n"
            "Ausgabe: [{\"oz\": \"1.2\", \"description\": \"Meterrißplakette\", "
            "\"quantity\": 1.0, \"unit\": \"Stk\", \"unit_price\": 50.0, \"total_price\": 50.0}]"
        )

        user = f"Hier ist der OCR-Text:\n\n{page_text}\n\nExtrahiere alle Positionen."

        raw = self._chat(system, user, max_tokens=4000)

        # JSON aus der Antwort extrahieren (falls Markdown-Code-Block)
        json_match = re.search(r"\[.*\]", raw, re.DOTALL)
        if json_match:
            raw = json_match.group(0)

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return []

        if not isinstance(data, list):
            return []

        # Validierung + Bereinigung
        positions: list[dict[str, Any]] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            oz = str(item.get("oz", "")).strip()
            if not oz:
                continue
            positions.append({
                "oz": oz,
                "description": str(item.get("description", "")).strip(),
                "quantity": self._to_float(item.get("quantity")),
                "unit": str(item.get("unit", "")).strip(),
                "unit_price": self._to_float(item.get("unit_price")),
                "total_price": self._to_float(item.get("total_price")),
            })

        # Nachfilterung: Kopfzeilen, Summenzeilen, leere Eintraege entfernen
        verbotene_praefixe = (
            "summe", "bereich ", "titel ", "***", "fortsetzung",
            "eventualposition", "zwischensumme", "gesamt ",
            "nur einheitspreis", "vorbemerkung",
        )

        def _ist_echte_oz(oz: str) -> bool:
            if not oz:
                return False
            oz_clean = oz.strip().rstrip(".")
            if not oz_clean:
                return False
            # Reine Zahl (kein Punkt) -> Seitennummer
            if oz_clean.isdigit():
                return False
            # Enthaelt Buchstaben -> akzeptieren
            if any(c.isalpha() for c in oz_clean):
                return True
            # Ziffern mit Punkt: pruefen ob erste Zahl <= 100
            erste = oz_clean.split(".")[0]
            if not erste.isdigit():
                return False
            return int(erste) <= 100

        gereinigt: list[dict[str, Any]] = []
        gesehen: set[tuple[str, str]] = set()

        for p in positions:
            oz_raw = (p.get("oz") or "").strip()
            desc_raw = (p.get("description") or "").strip()

            if not oz_raw or not desc_raw or len(desc_raw) < 3:
                continue

            if not _ist_echte_oz(oz_raw):
                continue

            if desc_raw.lower().startswith(verbotene_praefixe):
                continue

            # OZ normalisieren: trailing Punkt entfernen
            oz_norm = oz_raw.rstrip(".")

            # Duplikat-Check
            key = (oz_norm, desc_raw.lower()[:80])
            if key in gesehen:
                continue
            gesehen.add(key)

            p["oz"] = oz_norm
            p["description"] = desc_raw
            gereinigt.append(p)

        positions = gereinigt

        return positions

    def parse_rechnung_positions(self, page_text: str) -> list[dict[str, Any]]:
        """Parst Rechnungspositionen aus einem Fließtext.

        Erwartet: Eine Seite OCR-Text einer deutschen Handwerker-Rechnung.
        Rueckgabe: Liste von Positionen (dict mit oz, description, quantity,
        unit, unit_price, total_price).

        Beispiel-Antwort:
        [
          {"oz": "1", "description": "Mauerwerk", "quantity": 12.5,
           "unit": "m2", "unit_price": 18.5, "total_price": 231.25},
          ...
        ]
        """
        if not page_text or len(page_text.strip()) < 20:
            return []

        system = (
            "Du bist ein Parser fuer deutsche Handwerker-Rechnungen. "
            "Extrahiere ALLE Rechnungspositionen aus dem Text. "
            "Ignoriere Kopfzeilen, Adressen, Datumsangaben, Bankdaten, "
            "Summenzeilen (Zwischensumme, Netto, MwSt., Brutto, Gesamtbetrag) "
            "und Zahlungsbedingungen. "
            "Antworte NUR mit einem JSON-Array, ohne Erklaerung, ohne Markdown. "
            "Jede Position hat die Felder: "
            "oz (String, z.B. '1', '2.1' oder 'Pos. 1'), description (String), "
            "quantity (Zahl oder null), unit (String, z.B. Stk, m, m2, h), "
            "unit_price (Zahl oder null, Netto-Einzelpreis), "
            "total_price (Zahl oder null, Netto-Gesamtpreis). "
            "Deutsche Zahlen: 1.234,56 -> 1234.56, 18,50 -> 18.50. "
            "Wenn eine Position keine OZ hat, nutze eine fortlaufende Nummer."
        )

        user = (
            f"Hier ist der OCR-Text der Rechnung:\n\n{page_text}\n\n"
            "Extrahiere alle Rechnungspositionen."
        )

        raw = self._chat(system, user, max_tokens=4000)

        json_match = re.search(r"\[.*\]", raw, re.DOTALL)
        if json_match:
            raw = json_match.group(0)

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return []

        if not isinstance(data, list):
            return []

        positions: list[dict[str, Any]] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            oz = str(item.get("oz", "")).strip()
            if not oz:
                continue
            positions.append({
                "oz": oz,
                "description": str(item.get("description", "")).strip(),
                "quantity": self._to_float(item.get("quantity")),
                "unit": str(item.get("unit", "")).strip(),
                "unit_price": self._to_float(item.get("unit_price")),
                "total_price": self._to_float(item.get("total_price")),
            })

        return positions

    def parse_aufmass_positions(self, page_text: str) -> list[dict[str, Any]]:
        """Parst deutsche Bau-Aufmass-Positionen aus einem OCR-Text."""
        if not page_text or len(page_text.strip()) < 20:
            return []

        system = (
            "Du bist ein Parser fuer deutsche Bau-Aufmasse. "
            "Extrahiere NUR echte Aufmass-Positionen. Eine Position hat IMMER:\n"
            "- eine OZ der Form '1.2', '3.4.1' (Ziffern, Punkt-getrennt)\n"
            "- eine kurze Beschreibung (max. 200 Zeichen)\n"
            "- eine Menge mit Einheit (z.B. '12,5 m2', '3,20 m3', '5 lfd m')\n"
            "- oft zusaetzlich Laenge x Breite x Hoehe als Formel oder in Spalten\n\n"
            "Ignoriere komplett:\n"
            "- Seitennummern, Datumsangaben, Kopf-/Fusszeilen, Adressen\n"
            "- Titel wie 'Bereich', 'Titel', 'Summe', 'Fortsetzung', 'Eventualposition'\n"
            "- Zeilen deren 'OZ' eine reine Zahl > 100 ist (Seitennummer)\n"
            "- Zeilen ohne Menge\n\n"
            "Berechne die Menge, wenn eine Formel angegeben ist (z.B. "
            "'2,50 x 3,00 = 7,50 m2' -> quantity=7.5, unit='m2').\n\n"
            "Wenn Preise fehlen, setze unit_price=null und total_price=null.\n\n"
            "Antworte NUR mit einem JSON-Array, ohne Erklaerung, ohne Markdown.\n"
            "Format:\n"
            "[{\"oz\": \"1.2\", \"description\": \"Wandflaeche KG\", "
            "\"quantity\": 12.5, \"unit\": \"m2\", "
            "\"unit_price\": null, \"total_price\": null}, ...]\n\n"
            "Deutsche Zahlen: 1.234,56 -> 1234.56, 18,50 -> 18.50.\n"
            "Wenn ein Wert unklar ist: null (nicht 'None', nicht '-')."
        )

        user = (
            f"Hier ist der OCR-Text des Aufmasses:\n\n{page_text}\n\n"
            "Extrahiere alle Aufmass-Positionen."
        )

        raw = self._chat(system, user, max_tokens=4000)

        json_match = re.search(r"\[.*\]", raw, re.DOTALL)
        if json_match:
            raw = json_match.group(0)

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return []

        if not isinstance(data, list):
            return []

        verbotene_praefixe = (
            "summe", "bereich ", "titel ", "***", "fortsetzung",
            "eventualposition", "zwischensumme", "gesamt ", "nur einheitspreis",
            "vorbemerkung",
        )

        def _ist_echte_oz(oz: str) -> bool:
            if not oz:
                return False
            oz_clean = oz.strip().rstrip(".")
            if not oz_clean:
                return False
            if oz_clean.isdigit():
                return False
            if any(c.isalpha() for c in oz_clean):
                return True
            erstes = oz_clean.split(".")[0]
            if not erstes.isdigit():
                return False
            return int(erstes) <= 100

        positions: list[dict[str, Any]] = []
        for item in data:
            if not isinstance(item, dict):
                continue

            oz = str(item.get("oz", "")).strip()
            if not oz:
                continue

            description = str(item.get("description", "")).strip()
            if len(description) < 3:
                continue
            if description.lower().startswith(verbotene_praefixe):
                continue

            positions.append({
                "oz": oz,
                "description": description,
                "quantity": self._to_float(item.get("quantity")),
                "unit": str(item.get("unit", "")).strip(),
                "unit_price": self._to_float(item.get("unit_price")),
                "total_price": self._to_float(item.get("total_price")),
            })

        gereinigt: list[dict[str, Any]] = []
        gesehen: set[tuple[str, str]] = set()

        for position in positions:
            oz_raw = (position.get("oz") or "").strip()
            desc_raw = (position.get("description") or "").strip()

            if not oz_raw or not desc_raw or len(desc_raw) < 3:
                continue
            if not _ist_echte_oz(oz_raw):
                continue
            if desc_raw.lower().startswith(verbotene_praefixe):
                continue

            oz_norm = oz_raw.rstrip(".")
            key = (oz_norm, desc_raw.lower()[:80])
            if key in gesehen:
                continue
            gesehen.add(key)

            position["oz"] = oz_norm
            position["description"] = desc_raw
            gereinigt.append(position)

        return gereinigt

    def _to_float(self, value: Any) -> float | None:
        """Wandelt einen Wert in float um (oder None)."""
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        text = str(value).strip().replace("€", "").replace(" ", "")
        if not text or text in {"-", "–", "—", "None", "none", "NONE", "null", "NoneType"}:
            return None
        # Deutsches Format
        if "," in text and "." in text:
            if text.rfind(",") > text.rfind("."):
                text = text.replace(".", "").replace(",", ".")
            else:
                text = text.replace(",", "")
        elif "," in text:
            text = text.replace(".", "").replace(",", ".")
        try:
            return float(text)
        except ValueError:
            return None


# Singleton
ki_service = KiService()
