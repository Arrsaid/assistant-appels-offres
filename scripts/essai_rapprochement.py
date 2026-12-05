"""Essai manuel de la comparaison. Utilise la clé OpenAI : quelques centimes."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from tender_assistant.adapters.agent import AgentLecteur
from tender_assistant.adapters.modele import ModeleOpenAI, creer_modele
from tender_assistant.ingestion.lecture import charger_dossier
from tender_assistant.workflow.exigences import extraire_exigences
from tender_assistant.workflow.rapprochement import rapprocher

RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "data" / "synthetic"


def main() -> None:
    nom = sys.argv[1] if len(sys.argv) > 1 else "maintenance_portail"
    consultation = DONNEES / "consultations" / nom
    if not consultation.is_dir():
        raise SystemExit(f"Consultation introuvable : {nom}")

    load_dotenv(RACINE / ".env")
    modele = creer_modele(os.environ["OPENAI_MODEL"])

    extraction = extraire_exigences(
        ModeleOpenAI(modele),
        charger_dossier(consultation, "/consultation"),
    )
    print(f"Exigences extraites : {len(extraction.exigences)}")

    resultat = rapprocher(
        AgentLecteur(modele),
        extraction.exigences,
        charger_dossier(DONNEES / "companies" / "pme_a" / "documents", "/entreprise"),
    )
    descriptions = {e.id: e.description for e in extraction.exigences}

    for constat in resultat.constats:
        print(f"\n{constat.exigence_id} [{constat.statut}]")
        print(f"   Exigence : {descriptions[constat.exigence_id]}")
        print(f"   Constat  : {constat.justification}")
        if constat.ecart:
            print(f"   Calcul   : {constat.ecart.resume}")
        for citation in constat.citations:
            print(f"   « {citation.extrait} » ({citation.document})")

    anomalies = extraction.anomalies + resultat.anomalies
    print(f"\nConstats : {len(resultat.constats)}")
    print(f"Anomalies : {len(anomalies)}")
    for anomalie in anomalies:
        print(f"   {anomalie.element} {anomalie.motif} : {anomalie.detail}")

    entree = extraction.jetons_entree + resultat.jetons_entree
    sortie = extraction.jetons_sortie + resultat.jetons_sortie
    print(f"Jetons : {entree} lus, {sortie} produits")


if __name__ == "__main__":
    main()
