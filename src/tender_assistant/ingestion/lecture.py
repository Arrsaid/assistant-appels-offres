from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

from tender_assistant.domain.documents import Document, Page

EXTENSIONS_DOCUMENTS = {".md", ".pdf"}
TAILLE_MAX_OCTETS = 100 * 1024 * 1024
PAGES_MAX = 1000
MOTS_MINIMUM_PAR_PAGE = 5


class DocumentIllisible(Exception):
    """Le fichier ne peut pas être analysé. Le message est destiné à l’utilisateur."""


@dataclass(frozen=True)
class Inventaire:
    """Ce qui a été lu dans un dossier, et tout ce qui ne l’a pas été."""

    documents: dict[str, Document] = field(default_factory=dict)
    ignores: tuple[str, ...] = ()
    illisibles: dict[str, str] = field(default_factory=dict)

    @property
    def pages_sans_texte(self) -> dict[str, tuple[int, ...]]:
        return {
            chemin: pages
            for chemin, document in self.documents.items()
            if (pages := pages_sans_texte(document))
        }

    @property
    def complet(self) -> bool:
        return not (self.ignores or self.illisibles or self.pages_sans_texte)


def charger_document(chemin: Path, chemin_source: str) -> Document:
    extension = chemin.suffix.lower()

    if extension not in EXTENSIONS_DOCUMENTS:
        raise DocumentIllisible(f"{chemin.name} : format non pris en charge")
    if chemin.stat().st_size > TAILLE_MAX_OCTETS:
        raise DocumentIllisible(f"{chemin.name} : fichier trop volumineux")

    pages = _lire_pdf(chemin) if extension == ".pdf" else _lire_texte(chemin)

    return Document(chemin=chemin_source, pages=pages)


def charger_dossier(dossier: Path, prefixe: str) -> dict[str, Document]:
    """Charge tous les documents pris en charge ; s’arrête au premier illisible."""
    return {
        chemin_source: charger_document(chemin, chemin_source)
        for chemin, chemin_source in _fichiers(dossier, prefixe)
        if chemin.suffix.lower() in EXTENSIONS_DOCUMENTS
    }


def inventorier_dossier(dossier: Path, prefixe: str) -> Inventaire:
    """Charge ce qui peut l’être et note tout le reste, sans rien taire."""
    documents = {}
    ignores = []
    illisibles = {}

    for chemin, chemin_source in _fichiers(dossier, prefixe):
        if chemin.suffix.lower() not in EXTENSIONS_DOCUMENTS:
            ignores.append(chemin_source)
            continue

        try:
            documents[chemin_source] = charger_document(chemin, chemin_source)
        except DocumentIllisible as erreur:
            illisibles[chemin_source] = str(erreur)

    return Inventaire(
        documents=documents,
        ignores=tuple(ignores),
        illisibles=illisibles,
    )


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


def _fichiers(dossier: Path, prefixe: str) -> Iterator[tuple[Path, str]]:
    """Fichiers du dossier, avec le chemin sous lequel l’agent les verra."""
    racine = dossier.resolve()

    for chemin in sorted(racine.rglob("*")):
        if not chemin.is_file() or chemin.name.startswith("."):
            continue
        # Un lien symbolique ne doit pas faire sortir du dossier choisi.
        if not chemin.resolve().is_relative_to(racine):
            continue

        yield chemin, f"{prefixe}/{chemin.relative_to(racine).as_posix()}"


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
