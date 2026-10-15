"""KI-Chat-Service: Beantwortet Fragen zu Dokumenten und VOB/B.

Nutzt Retrieval Augmented Generation (RAG):
- Laedt relevante Daten aus der DB (Positionen, Vergleich, Regeln)
- Baut einen Kontext-Prompt
- Sendet an Groq
- Speichert die Nachricht
"""

from sqlmodel import select

from app.db import get_session
from app.models.aufmass_position import AufmassPosition
from app.models.chat_message import ChatMessage
from app.models.comparison_result import ComparisonResult
from app.models.document import Document
from app.models.document_type import DocumentType
from app.models.lv_position import LVPosition
from app.models.rechnung_position import RechnungPosition
from app.models.rule_violation import RuleViolation
from app.services.ki_service import ki_service


class ChatService:
    """Service zum Stellen von Fragen an die KI mit Dokumentkontext."""

    MAX_POSITIONEN = 30
    MAX_CHAT_HISTORY = 10

    def _format_position(self, p: object) -> str:
        """Formatiert eine Position als Klartext-Zeile."""
        oz = getattr(p, "oz", "") or ""
        description = (getattr(p, "description", "") or "")[:80]
        qty = getattr(p, "quantity", None)
        unit = getattr(p, "unit", "") or ""
        ep = getattr(p, "unit_price", None)
        gp = getattr(p, "total_price", None)

        qty_value = "-" if qty is None else str(qty)
        ep_value = "-" if ep is None else str(ep)
        gp_value = "-" if gp is None else str(gp)

        return f"  {oz} | {description} | {qty_value} {unit} | EP {ep_value} | GP {gp_value}"

    def _load_context(self, document_id: str | None) -> str:
        """Lädt den relevanten Dokumentkontext und formatiert ihn als Text."""
        if document_id is None:
            return "Kein Dokument ausgewaehlt. Beantworte allgemeine VOB/B-Fragen."

        with get_session() as session:
            document = session.get(Document, document_id)
            if document is None:
                return "Dokument nicht gefunden. Beantworte allgemeine VOB/B-Fragen."

            document_type = session.exec(
                select(DocumentType).where(DocumentType.document_id == document_id)
            ).first()
            document_type_name = document_type.type if document_type else "unbekannt"

            lv_positions = session.exec(
                select(LVPosition)
                .where(LVPosition.document_id == document_id)
                .limit(self.MAX_POSITIONEN)
            ).all()
            rechnung_positions = session.exec(
                select(RechnungPosition)
                .where(RechnungPosition.document_id == document_id)
                .limit(self.MAX_POSITIONEN)
            ).all()
            aufmass_positions = session.exec(
                select(AufmassPosition)
                .where(AufmassPosition.document_id == document_id)
                .limit(self.MAX_POSITIONEN)
            ).all()
            comparison_results = session.exec(
                select(ComparisonResult)
                .where(ComparisonResult.lv_document_id == document_id)
                .where(ComparisonResult.status.in_(["rot", "gelb"]))
                .limit(20)
            ).all()
            rule_violations = session.exec(
                select(RuleViolation)
                .where(RuleViolation.lv_document_id == document_id)
                .limit(20)
            ).all()

        lines: list[str] = []
        lines.append(f"Dokument: {document.filename}")
        lines.append(f"Typ: {document_type_name}")
        lines.append("")

        lines.append("LV-Positionen:")
        if lv_positions:
            for position in lv_positions:
                lines.append(self._format_position(position))
        else:
            lines.append("  Keine LV-Positionen gefunden.")
        lines.append("")

        lines.append("Rechnungspositionen:")
        if rechnung_positions:
            for position in rechnung_positions:
                lines.append(self._format_position(position))
        else:
            lines.append("  Keine Rechnungspositionen gefunden.")
        lines.append("")

        lines.append("Aufmaßpositionen:")
        if aufmass_positions:
            for position in aufmass_positions:
                lines.append(self._format_position(position))
        else:
            lines.append("  Keine Aufmaßpositionen gefunden.")
        lines.append("")

        lines.append("Vergleichsergebnisse:")
        if comparison_results:
            for result in comparison_results:
                lines.append(
                    f"  Status: {result.status} | Deviation: {result.deviation_type} | "
                    f"Grund: {result.reason} | VOB: {result.vob_reference or '-'}"
                )
        else:
            lines.append("  Keine auffälligen Vergleiche.")
        lines.append("")

        lines.append("Regelverstöße:")
        if rule_violations:
            for violation in rule_violations:
                lines.append(
                    f"  {violation.rule_id} | {violation.rule_name} | "
                    f"Paragraph: {violation.paragraph} | {violation.reason}"
                )
        else:
            lines.append("  Keine Regelverstöße gefunden.")

        return "\n".join(lines)

    def _build_system_prompt(self) -> str:
        """Erstellt den System-Prompt für den KI-Chat."""
        return (
            "Du bist ein KI-Assistent fuer das Baupruef-Tool VOB-Check.\n"
            "Du hilfst bei Fragen zu:\n"
            "- Hochgeladenen Dokumenten (LV, Rechnung, Aufmass)\n"
            "- Positionen, Mengen, Preisen\n"
            "- VOB/B-Paragraphen und Regelverstoessen\n"
            "- Vergleichsergebnissen\n\n"
            "WICHTIG:\n"
            "- Antworte auf DEUTSCH\n"
            "- Sei knapp und praezise (max. 5 Saetze)\n"
            "- Beziehe dich auf konkrete OZ/Positionen\n"
            "- Bei VOB-Fragen: erklaere, aber sage: 'Keine Rechtsberatung'\n"
            "- Wenn du etwas nicht weisst: sage es ehrlich\n"
            "- Erfinde NICHTS dazu"
        )

    def ask(self, question: str, document_id: str | None = None) -> ChatMessage:
        """Stellt eine Frage an die KI und speichert User- und Assistant-Nachricht."""
        with get_session() as session:
            user_message = ChatMessage(document_id=document_id, role="user", content=question)
            session.add(user_message)
            session.commit()
            session.refresh(user_message)

            context = self._load_context(document_id)
            system_prompt = self._build_system_prompt()
            user_prompt = f"Kontext:\n{context}\n\nFrage: {question}"

            try:
                answer_text = ki_service._chat(system_prompt, user_prompt, max_tokens=1000)
            except Exception as exc:
                answer_text = f"Fehler bei der KI-Anfrage: {exc}"

            assistant_message = ChatMessage(
                document_id=document_id,
                role="assistant",
                content=answer_text,
            )
            session.add(assistant_message)
            session.commit()
            session.refresh(assistant_message)

            return assistant_message

    def get_history(self, document_id: str | None = None, limit: int = 50) -> list[ChatMessage]:
        """Lädt die Chat-Historie chronologisch aufsteigend und optional gefiltert."""
        with get_session() as session:
            statement = select(ChatMessage)
            if document_id is None:
                statement = statement.where(ChatMessage.document_id.is_(None))
            else:
                statement = statement.where(ChatMessage.document_id == document_id)
            statement = statement.order_by(ChatMessage.created_at.asc()).limit(limit)
            return list(session.exec(statement).all())

    def clear_history(self, document_id: str | None = None) -> None:
        """Löscht Chat-Nachrichten für ein Dokument oder für allgemeine Chats."""
        with get_session() as session:
            if document_id is None:
                statement = select(ChatMessage).where(ChatMessage.document_id.is_(None))
            else:
                statement = select(ChatMessage).where(ChatMessage.document_id == document_id)
            messages = list(session.exec(statement).all())
            for message in messages:
                session.delete(message)
            session.commit()


chat_service = ChatService()
