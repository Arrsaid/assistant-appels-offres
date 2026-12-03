"""Essai manuel de l’extraction. Utilise la clé OpenAI : quelques centimes."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from tender_assistant.adapters.modele import ModeleOpenAI, creer_modele
from tender_assistant.ingestion.lecture import charger_dossier
from tender_assistant.workflow.exigences import extraire_exigences

RACINE = Path(__file__).resolve().parents[1]


def main() -> None:
    nom = sys.argv[1] if len(sys.argv) > 1 else "maintenance_portail"
    dossier = RACINE / "data" / "synthetic" / "consultations" / nom
    if not dossier.is_dir():
        raise SystemExit(f"Consultation introuvable : {nom}")

    load_dotenv(RACINE / ".env")
    modele = ModeleOpenAI(creer_modele(os.environ["OPENAI_MODEL"]))

    resultat = extraire_exigences(modele, charger_dossier(dossier, "/consultation"))

    for exigence in resultat.exigences:
        print(f"\n{exigence.id} [{exigence.nature}] {exigence.description}")
        for citation in exigence.citations:
            page = f", p. {citation.page}" if citation.page else ""
            print(f"   « {citation.extrait} » ({citation.document}{page})")

    print(f"\nExigences : {len(resultat.exigences)}")
    print(f"Anomalies : {len(resultat.anomalies)}")
    for anomalie in resultat.anomalies:
        print(f"   {anomalie.element} {anomalie.motif} : {anomalie.detail}")
    print(f"Jetons : {resultat.jetons_entree} lus, {resultat.jetons_sortie} produits")


if __name__ == "__main__":
    main()
