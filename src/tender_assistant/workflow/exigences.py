from collections.abc import Mapping
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

from tender_assistant.domain.base import ModeleDomaine
from tender_assistant.domain.controles import Anomalie, controler_citations
from tender_assistant.domain.documents import Document
from tender_assistant.domain.modeles import Exigence, Nature
from tender_assistant.workflow.ports import Modele, ReponseInvalide

PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "exigences.md"

# Environ 150 000 jetons : au-delà, l’appel serait trop long et trop cher.
CARACTERES_MAX = 600_000


class DossierTropLong(Exception):
    """Le dossier dépasse ce qu’un seul appel au modèle peut traiter."""


class SchemaModele(BaseModel):
    """Format imposé au modèle. Le domaine, plus strict, est vérifié ensuite."""

    model_config = ConfigDict(extra="forbid")


class CitationExtraite(SchemaModele):
    document: str
    page: int | None
    section: str
    extrait: str


class ExigenceExtraite(SchemaModele):
    description: str
    nature: Nature
    citations: list[CitationExtraite]


class ExigencesExtraites(SchemaModele):
    exigences: list[ExigenceExtraite]


class ResultatExtraction(ModeleDomaine):
    exigences: tuple[Exigence, ...]
    anomalies: tuple[Anomalie, ...]
    jetons_entree: int
    jetons_sortie: int


def extraire_exigences(
    modele: Modele,
    documents: Mapping[str, Document],
) -> ResultatExtraction:
    contenu = presenter_documents(documents)
    if len(contenu) > CARACTERES_MAX:
        raise DossierTropLong(f"{len(contenu)} caractères, maximum {CARACTERES_MAX}")

    reponse = modele.demander(
        schema=ExigencesExtraites,
        instructions=PROMPT.read_text(encoding="utf-8"),
        contenu=contenu,
    )
    if not reponse.contenu.exigences:
        raise ReponseInvalide("aucune exigence trouvée")

    exigences = []
    anomalies = []

    for numero, extraite in enumerate(reponse.contenu.exigences, start=1):
        identifiant = f"EX-{numero:02d}"

        try:
            exigence = Exigence(id=identifiant, **extraite.model_dump())
        except ValidationError as erreur:
            anomalies.append(
                Anomalie(
                    element=identifiant,
                    motif="exigence_refusee",
                    detail=f"{extraite.description} — {_resumer(erreur)}",
                )
            )
            continue

        exigences.append(exigence)
        anomalies.extend(
            controler_citations(identifiant, exigence.citations, documents)
        )

    return ResultatExtraction(
        exigences=tuple(exigences),
        anomalies=tuple(anomalies),
        jetons_entree=reponse.jetons_entree,
        jetons_sortie=reponse.jetons_sortie,
    )


def presenter_documents(documents: Mapping[str, Document]) -> str:
    """Encadre chaque page, sans qu’un document puisse fermer sa propre balise."""
    blocs = []

    for document in documents.values():
        for page in document.pages:
            numero = "aucune" if page.numero is None else page.numero
            texte = page.texte.replace("<document", "‹document")
            texte = texte.replace("</document", "‹/document")

            blocs.append(
                f'<document chemin="{document.chemin}" page="{numero}">\n'
                f"{texte}\n"
                "</document>"
            )

    return "\n\n".join(blocs)


def _resumer(erreur: ValidationError) -> str:
    return " ; ".join(detail["msg"] for detail in erreur.errors())
