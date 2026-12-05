"""Essai manuel de l’analyse complète. Utilise la clé OpenAI : quelques centimes."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from tender_assistant.adapters.agent import AgentLecteur
from tender_assistant.adapters.modele import ModeleOpenAI, creer_modele
from tender_assistant.ingestion.lecture import charger_dossier
from tender_assistant.workflow.analyse import analyser

RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "data" / "synthetic"


def main() -> None:
    nom = sys.argv[1] if len(sys.argv) > 1 else "maintenance_portail"
    consultation = DONNEES / "consultations" / nom
    if not consultation.is_dir():
        raise SystemExit(f"Consultation introuvable : {nom}")

    load_dotenv(RACINE / ".env")
    modele = creer_modele(os.environ["OPENAI_MODEL"])
    modele_structure, agent = ModeleOpenAI(modele), AgentLecteur(modele)

    resultat = analyser(
        modele_structure,
        agent,
        charger_dossier(consultation, "/consultation"),
        charger_dossier(DONNEES / "companies" / "pme_a" / "documents", "/entreprise"),
    )
    descriptions = {e.id: e.description for e in resultat.exigences}

    for constat in resultat.constats:
        print(f"\n{constat.exigence_id} [{constat.statut}]")
        print(f"   Exigence : {descriptions[constat.exigence_id]}")
        print(f"   Constat  : {constat.justification}")
        if constat.ecart:
            print(f"   Calcul   : {constat.ecart.resume}")
        for citation in constat.citations:
            print(f"   « {citation.extrait} » ({citation.document})")

    print(f"\nExigences : {len(resultat.exigences)}")
    print(f"Corrections : {resultat.corrections}")
    print(f"Anomalies : {len(resultat.anomalies)}")
    for anomalie in resultat.anomalies:
        print(f"   {anomalie.element} {anomalie.motif} : {anomalie.detail}")
    print(f"Jetons : {resultat.jetons_entree} lus, {resultat.jetons_sortie} produits")


if __name__ == "__main__":
    main()
