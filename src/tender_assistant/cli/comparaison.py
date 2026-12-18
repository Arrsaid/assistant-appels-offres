from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

from tender_assistant.domain.documents import Document
from tender_assistant.export.rapport import AnalyseEnregistree, enregistrer_analyse
from tender_assistant.workflow.analyse import analyser
from tender_assistant.workflow.ports import Agent, Modele


def executer_comparaison(
    modele: Modele,
    agent: Agent,
    consultation: tuple[str, Mapping[str, Document]],
    entreprise: tuple[str, Mapping[str, Document]],
    dossier_sortie: Path,
    date: datetime,
) -> tuple[AnalyseEnregistree, Path]:
    """Lance la chaîne vérifiée et enregistre son rapport."""
    (nom_consultation, documents_consultation) = consultation
    (nom_entreprise, documents_entreprise) = entreprise

    resultat = analyser(modele, agent, documents_consultation, documents_entreprise)
    analyse = AnalyseEnregistree(
        consultation=nom_consultation,
        entreprise=nom_entreprise,
        date=date,
        resultat=resultat,
    )
    rapport, _ = enregistrer_analyse(analyse, dossier_sortie)

    return analyse, rapport


def resumer(analyse: AnalyseEnregistree, rapport: Path) -> str:
    resultat = analyse.resultat

    return "\n".join(
        [
            f"Exigences : {len(resultat.exigences)}",
            f"Corrections : {resultat.corrections}",
            f"Anomalies : {len(resultat.anomalies)}",
            f"Jetons : {resultat.jetons_entree} lus, {resultat.jetons_sortie} produits",
            f"Rapport : {rapport}",
        ]
    )
