"""App-weite Einstellungen (Key-Value-Store in der Datenbank)."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class AppSetting(SQLModel, table=True):
    """Eine einzelne App-Einstellung als Key-Value-Paar."""

    __tablename__ = "app_settings"

    key: str = Field(primary_key=True)
    value: str
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
