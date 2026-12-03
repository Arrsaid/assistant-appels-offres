from pathlib import Path

from pypdf import PdfReader

from tender_assistant.domain.documents import Document, Page

EXTENSIONS_DOCUMENTS = {".md", ".pdf"}
TAILLE_MAX_OCTETS = 100 * 1024 * 1024
PAGES_MAX = 1000
MOTS_MINIMUM_PAR_PAGE = 5


class DocumentIllisible(Exception):
    """Le fichier ne peut pas être analysé. Le message est destiné à l’utilisateur."""


def charger_document(chemin: Path, chemin_source: str) -> Document:
    extension = chemin.suffix.lower()

    if extension not in EXTENSIONS_DOCUMENTS:
        raise DocumentIllisible(f"{chemin.name} : format non pris en charge")
    if chemin.stat().st_size > TAILLE_MAX_OCTETS:
        raise DocumentIllisible(f"{chemin.name} : fichier trop volumineux")

    pages = _lire_pdf(chemin) if extension == ".pdf" else _lire_texte(chemin)

    return Document(chemin=chemin_source, pages=pages)


def charger_dossier(dossier: Path, prefixe: str) -> dict[str, Document]:
    racine = dossier.resolve()
    documents = {}

    for chemin in sorted(racine.rglob("*")):
        if not chemin.is_file() or chemin.suffix.lower() not in EXTENSIONS_DOCUMENTS:
            continue
        # Un lien symbolique ne doit pas faire sortir du dossier choisi.
        if not chemin.resolve().is_relative_to(racine):
            continue

        chemin_source = f"{prefixe}/{chemin.relative_to(racine).as_posix()}"
        documents[chemin_source] = charger_document(chemin, chemin_source)

    return documents


def pages_sans_texte(document: Document) -> tuple[int, ...]:
    """Numéros des pages probablement scannées, qui demanderont un OCR."""
    return tuple(
        page.numero
        for page in document.pages
        if page.numero is not None and len(page.texte.split()) < MOTS_MINIMUM_PAR_PAGE
    )


def rendre_pour_agent(document: Document) -> tuple[str, str]:
    """Chemin et texte du document, tels que l’agent les verra."""
    if document.pages[0].numero is None:
        return document.chemin, document.pages[0].texte

    texte = "\n\n".join(
        f"--- Page {page.numero} ---\n\n{page.texte}" for page in document.pages
    )
    contenu = (
        f"Source originale : `{document.chemin}`\n\n"
        "Texte extrait du PDF. Les marqueurs indiquent "
        "les numéros de page du document original.\n\n"
        f"{texte}"
    )

    return f"{document.chemin}.md", contenu


def _lire_texte(chemin: Path) -> tuple[Page, ...]:
    try:
        texte = chemin.read_text(encoding="utf-8")
    except UnicodeDecodeError as erreur:
        raise DocumentIllisible(f"{chemin.name} : texte non UTF-8") from erreur

    return (Page(numero=None, texte=texte),)


def _lire_pdf(chemin: Path) -> tuple[Page, ...]:
    with chemin.open("rb") as fichier:
        if b"%PDF-" not in fichier.read(1024):
            raise DocumentIllisible(f"{chemin.name} : ce n’est pas un PDF")

    # Un PDF vient d’un tiers : toute erreur de lecture est attendue.
    try:
        return _extraire_pages(chemin)
    except DocumentIllisible:
        raise
    except Exception as erreur:
        raise DocumentIllisible(f"{chemin.name} : PDF endommagé") from erreur


def _extraire_pages(chemin: Path) -> tuple[Page, ...]:
    lecteur = PdfReader(chemin)

    if lecteur.is_encrypted and not lecteur.decrypt(""):
        raise DocumentIllisible(f"{chemin.name} : PDF protégé par mot de passe")
    if len(lecteur.pages) > PAGES_MAX:
        raise DocumentIllisible(f"{chemin.name} : plus de {PAGES_MAX} pages")

    return tuple(
        Page(numero=numero, texte=page.extract_text() or "")
        for numero, page in enumerate(lecteur.pages, start=1)
    )
