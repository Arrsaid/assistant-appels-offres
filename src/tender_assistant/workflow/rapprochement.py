import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Literal

from pydantic import ValidationError

from tender_assistant.domain.base import ModeleDomaine
from tender_assistant.domain.controles import Anomalie, controler_citations
from tender_assistant.domain.documents import Document
from tender_assistant.domain.ecarts import EcartDelai, EcartPlage, Jour, UniteDelai
from tender_assistant.domain.modeles import Citation, Constat, Exigence, Statut
from tender_assistant.ingestion.lecture import rendre_pour_agent
from tender_assistant.workflow.exigences import CitationExtraite, SchemaModele
from tender_assistant.workflow.ports import Agent

PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "rapprochement.md"


class PlageExtraite(SchemaModele):
    jours: list[Jour]
    debut: str
    fin: str


class DelaiExtrait(SchemaModele):
    valeur: float
    unite: UniteDelai


class PlagesExtraites(SchemaModele):
    type: Literal["plage"]
    demande: PlageExtraite
    offre: PlageExtraite


class DelaisExtraits(SchemaModele):
    type: Literal["delai"]
    demande: DelaiExtrait
    offre: DelaiExtrait
    limite_exclue: bool


class ConstatExtrait(SchemaModele):
    exigence_id: str
    statut: Statut
    justification: str
    citations: list[CitationExtraite]
    valeurs: PlagesExtraites | DelaisExtraits | None


class ConstatsExtraits(SchemaModele):
    constats: list[ConstatExtrait]


class ResultatRapprochement(ModeleDomaine):
    constats: tuple[Constat, ...]
    anomalies: tuple[Anomalie, ...]
    jetons_entree: int
    jetons_sortie: int


def rapprocher(
    agent: Agent,
    exigences: Sequence[Exigence],
    documents: Mapping[str, Document],
    retours: Mapping[str, Sequence[Anomalie]] | None = None,
) -> ResultatRapprochement:
    reponse = agent.chercher(
        schema=ConstatsExtraits,
        instructions=PROMPT.read_text(encoding="utf-8"),
        demande=presenter_exigences(exigences, retours or {}),
        fichiers=dict(rendre_pour_agent(document) for document in documents.values()),
    )

    attendus = {exigence.id for exigence in exigences}
    constats: dict[str, Constat] = {}
    anomalies: list[Anomalie] = []

    for extrait in reponse.contenu.constats:
        identifiant = extrait.exigence_id

        if identifiant not in attendus:
            anomalies.append(_anomalie(identifiant, "exigence_inconnue", extrait))
            continue
        if identifiant in constats:
            anomalies.append(_anomalie(identifiant, "constat_en_double", extrait))
            continue

        constat, problemes = _convertir(extrait, documents)
        constats[identifiant] = constat
        anomalies.extend(problemes)

    for identifiant in sorted(attendus - constats.keys()):
        anomalies.append(
            Anomalie(
                element=identifiant,
                motif="constat_manquant",
                detail="l’agent n’a rien rendu pour cette exigence",
            )
        )

    return ResultatRapprochement(
        constats=tuple(constats[identifiant] for identifiant in sorted(constats)),
        anomalies=tuple(anomalies),
        jetons_entree=reponse.jetons_entree,
        jetons_sortie=reponse.jetons_sortie,
    )


def presenter_exigences(
    exigences: Sequence[Exigence],
    retours: Mapping[str, Sequence[Anomalie]],
) -> str:
    elements = []

    for exigence in exigences:
        element = {
            "id": exigence.id,
            "nature": exigence.nature,
            "description": exigence.description,
            "extraits": [citation.extrait for citation in exigence.citations],
        }
        if exigence.id in retours:
            element["a_corriger"] = [
                f"{anomalie.motif} : {anomalie.detail}"
                for anomalie in retours[exigence.id]
            ]
        elements.append(element)

    return json.dumps(elements, ensure_ascii=False, indent=2)


def _convertir(
    extrait: ConstatExtrait,
    documents: Mapping[str, Document],
) -> tuple[Constat, list[Anomalie]]:
    """Le constat est toujours gardé : en cas de doute, il devient « à confirmer »."""
    identifiant = extrait.exigence_id
    citations, anomalies = _convertir_citations(extrait, documents)

    try:
        ecart = _convertir_valeurs(extrait.valeurs)
    except ValidationError as erreur:
        ecart = None
        anomalies.append(
            _anomalie(identifiant, "ecart_non_calculable", extrait, erreur)
        )

    valeurs = {
        "exigence_id": identifiant,
        "justification": extrait.justification.strip() or "Aucune justification.",
        "citations": citations,
        "ecart": ecart,
    }

    try:
        constat = Constat(statut=extrait.statut, **valeurs)
    except ValidationError as erreur:
        constat = Constat(statut=Statut.A_CONFIRMER, **valeurs)
        anomalies.append(_anomalie(identifiant, "statut_retrograde", extrait, erreur))

    anomalies.extend(controler_citations(identifiant, citations, documents))

    return constat, anomalies


def _convertir_citations(
    extrait: ConstatExtrait,
    documents: Mapping[str, Document],
) -> tuple[tuple[Citation, ...], list[Anomalie]]:
    citations = []
    anomalies = []

    for brute in extrait.citations:
        champs = brute.model_dump()
        # L’agent lit « x.pdf.md » ; la source à citer est « x.pdf ».
        if champs["document"] not in documents:
            champs["document"] = champs["document"].removesuffix(".md")

        try:
            citations.append(Citation(**champs))
        except ValidationError as erreur:
            anomalies.append(
                _anomalie(extrait.exigence_id, "citation_refusee", extrait, erreur)
            )

    return tuple(citations), anomalies


def _convertir_valeurs(
    valeurs: PlagesExtraites | DelaisExtraits | None,
) -> EcartPlage | EcartDelai | None:
    if valeurs is None:
        return None

    modele = EcartPlage if isinstance(valeurs, PlagesExtraites) else EcartDelai

    return modele.model_validate(valeurs.model_dump())


def _anomalie(
    identifiant: str,
    motif: str,
    extrait: ConstatExtrait,
    erreur: ValidationError | None = None,
) -> Anomalie:
    detail = extrait.justification.strip() or "sans justification"
    if erreur is not None:
        detail = " ; ".join(
            probleme["msg"].removeprefix("Value error, ")
            for probleme in erreur.errors()
        )

    return Anomalie(element=identifiant or "?", motif=motif, detail=detail)
