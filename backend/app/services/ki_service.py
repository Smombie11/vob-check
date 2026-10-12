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
        return bool(settings.groq_api_key)

    def _get_client(self) -> OpenAI:
        """Liefert den Groq-Client (lazy)."""
        if self._client is None:
            if not settings.groq_api_key:
                raise RuntimeError(
                    "GROQ_API_KEY ist nicht gesetzt. "
                    "Bitte in backend/.env eintragen."
                )
            self._client = OpenAI(
                base_url=settings.groq_base_url,
                api_key=settings.groq_api_key,
            )
        return self._client

    def _chat(self, system: str, user: str, max_tokens: int = 4000) -> str:
        """Fuehrt einen Chat-Completion-Aufruf aus."""
        client = self._get_client()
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
            "Extrahiere ALLE Positionen aus dem Text. "
            "Ignoriere Kopfzeilen, Seitenzahlen, Datumsangaben und Titel. "
            "Antworte NUR mit einem JSON-Array, ohne Erklaerung, ohne Markdown. "
            "Jede Position hat die Felder: "
            "oz (String), description (String), quantity (Zahl oder null), "
            "unit (String), unit_price (Zahl oder null), total_price (Zahl oder null). "
            "Deutsche Zahlen: 1.234,56 -> 1234.56, 18,50 -> 18.50."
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

        return positions

    def _to_float(self, value: Any) -> float | None:
        """Wandelt einen Wert in float um (oder None)."""
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        text = str(value).strip().replace("€", "").replace(" ", "")
        if not text or text in {"-", "–", "—"}:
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
