import re
import unicodedata
from collections.abc import Mapping
from enum import StrEnum

from tender_assistant.domain.documents import Document
from tender_assistant.domain.modeles import Citation

MOTS_MINIMUM = 3
MOTS_SUIVANTS = 4
PONCTUATION = " .,;:!?•|-\"'()[]«»"
NEGATIONS = {"aucun", "aucune", "jamais", "ne", "ni", "non", "pas", "sans"}

SEPARATEUR = "¶"
FIN_DE_PARAGRAPHE = re.compile(r"\n\s*\n|\n(?=\s*(?:[#|\u2022\uf0b7]|[-\u2013]\s))")
ELEMENT_DE_LISTE = re.compile(r"\s*(?:[\u2022\uf0b7\u2013-]|\d+[.)])\s")
LIMITE_DE_PHRASE = re.compile(rf"[.;!?]\s|[\u2022\uf0b7{SEPARATEUR}]")


class Verdict(StrEnum):
    VERIFIEE = "verifiee"
    DOCUMENT_INCONNU = "document_inconnu"
    PAGE_INCONNUE = "page_inconnue"
    EXTRAIT_TROP_COURT = "extrait_trop_court"
    EXTRAIT_INTROUVABLE = "extrait_introuvable"
    NEGATION_OMISE = "negation_omise"


def normaliser(texte: str) -> str:
    """Efface les différences de forme, sans toucher aux mots ni aux nombres."""
    texte = unicodedata.normalize("NFKC", texte).casefold()
    texte = re.sub(r"[\u2018\u2019]", "'", texte)
    texte = re.sub(r"[\u2010-\u2014]", "-", texte)
    texte = re.sub(r"[*`\u00ad]", "", texte)

    return " ".join(texte.split())


def verifier_citation(
    citation: Citation,
    documents: Mapping[str, Document],
) -> Verdict:
    document = documents.get(citation.document)
    if document is None:
        return Verdict.DOCUMENT_INCONNU

    page = document.trouver_page(citation.page)
    if page is None:
        return Verdict.PAGE_INCONNUE

    extrait = normaliser(citation.extrait).strip(PONCTUATION)
    if len(extrait.split()) < MOTS_MINIMUM and not _est_un_element_de_liste(
        extrait, page.texte
    ):
        return Verdict.EXTRAIT_TROP_COURT

    texte = normaliser(FIN_DE_PARAGRAPHE.sub(f" {SEPARATEUR} ", page.texte))
    positions = [trouve.span() for trouve in _motif(extrait).finditer(texte)]
    if not positions:
        return Verdict.EXTRAIT_INTROUVABLE

    if not _contient_negation(extrait) and all(
        _contient_negation(_reste_de_la_phrase(texte, debut, fin))
        for debut, fin in positions
    ):
        return Verdict.NEGATION_OMISE

    return Verdict.VERIFIEE


def _est_un_element_de_liste(extrait: str, texte: str) -> bool:
    """Un élément de liste complet a un sens, même en un ou deux mots."""
    elements = (
        ligne[marque.end() :]
        for ligne in texte.splitlines()
        if (marque := ELEMENT_DE_LISTE.match(ligne))
    )

    return bool(extrait) and any(
        normaliser(element).strip(PONCTUATION) == extrait for element in elements
    )


def _motif(extrait: str) -> re.Pattern[str]:
    """Cherche l’extrait sans couper un mot ni un nombre."""
    mots = rf"\s(?:{SEPARATEUR}\s)?".join(re.escape(mot) for mot in extrait.split())
    avant = r"(?<!\w)"
    apres = r"(?!\w)"

    if extrait[0].isdigit():
        avant += r"(?<!\d[,.])"
    if re.match(r"\d{3}(?!\d)", extrait):
        avant += r"(?<!\d\s)"
    if extrait[-1].isdigit():
        apres += r"(?![,.]\d|\s\d{3}(?!\d))"

    return re.compile(avant + mots + apres)


def _reste_de_la_phrase(texte: str, debut: int, fin: int) -> str:
    avant = LIMITE_DE_PHRASE.split(texte[:debut])[-1]
    apres = LIMITE_DE_PHRASE.split(texte[fin:])[0].split()[:MOTS_SUIVANTS]

    return f"{avant} {' '.join(apres)}"


def _contient_negation(texte: str) -> bool:
    return any(
        mot.strip(PONCTUATION) in NEGATIONS or mot.startswith("n'")
        for mot in texte.split()
    )
