from pathlib import Path

from tender_assistant.ingestion.lecture import charger_document, rendre_pour_agent


def lire_document(chemin: Path) -> str:
    return chemin.read_text(encoding="utf-8")


def preparer_document_agent(chemin: Path, chemin_source: str) -> tuple[str, str]:
    return rendre_pour_agent(charger_document(chemin, chemin_source))
