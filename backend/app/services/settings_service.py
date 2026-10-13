"""Service zum Lesen und Schreiben von App-Einstellungen."""

from datetime import UTC, datetime

from sqlmodel import select

from app.db import get_session
from app.models.app_setting import AppSetting


class SettingsService:
    """Bietet Zugriff auf app-weite Einstellungen als Key-Value-Store."""

    def get(self, key: str, default: str | None = None) -> str | None:
        """Liest einen Wert aus der app_settings-Tabelle."""
        with get_session() as session:
            setting = session.exec(
                select(AppSetting).where(AppSetting.key == key)
            ).first()
            if setting is None:
                return default
            return setting.value

    def set(self, key: str, value: str) -> None:
        """Speichert oder aktualisiert einen App-Einstellungseintrag."""
        with get_session() as session:
            setting = session.exec(
                select(AppSetting).where(AppSetting.key == key)
            ).first()

            if setting is None:
                new_setting = AppSetting(key=key, value=value)
                session.add(new_setting)
            else:
                setting.value = value
                setting.updated_at = datetime.now(UTC)

            session.commit()

    def delete(self, key: str) -> None:
        """Loescht eine App-Einstellung, falls vorhanden."""
        with get_session() as session:
            setting = session.exec(
                select(AppSetting).where(AppSetting.key == key)
            ).first()
            if setting is not None:
                session.delete(setting)
                session.commit()

    def get_groq_api_key(self) -> str | None:
        """Liest den Groq-API-Key aus den App-Einstellungen."""
        return self.get("groq_api_key")

    def set_groq_api_key(self, value: str) -> None:
        """Speichert den Groq-API-Key in den App-Einstellungen."""
        self.set("groq_api_key", value)

    def delete_groq_api_key(self) -> None:
        """Loescht den Groq-API-Key aus den App-Einstellungen."""
        self.delete("groq_api_key")


settings_service = SettingsService()
