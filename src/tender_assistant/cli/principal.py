import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from tender_assistant.adapters.agent import AgentLecteur
from tender_assistant.adapters.modele import ModeleOpenAI, creer_modele
from tender_assistant.cli.comparaison import executer_comparaison, resumer
from tender_assistant.cli.historique import executer_historique, nom_de_rapport
from tender_assistant.cli.menu import (
    afficher_inventaire,
    choisir_dossier,
    confirmer,
    demander_mode,
    demander_question,
)
from tender_assistant.ingestion.lecture import inventorier_dossier
from tender_assistant.workflow.exigences import DossierTropLong
from tender_assistant.workflow.ports import ReponseInvalide

RACINE = Path(__file__).resolve().parents[3]
DONNEES = RACINE / "data" / "synthetic"
SORTIE = RACINE / "outputs" / "analyses"


def main() -> None:
    load_dotenv(RACINE / ".env")
    nom_modele = os.getenv("OPENAI_MODEL")
    if not os.getenv("OPENAI_API_KEY") or not nom_modele:
        print("OPENAI_API_KEY ou OPENAI_MODEL absent : vérifiez votre fichier .env.")
        return

    mode = demander_mode()
    question = demander_question() if mode == "question" else None

    dossiers = {}
    if mode in {"entreprise", "comparaison", "question"}:
        entreprise = choisir_dossier(DONNEES / "companies", "Entreprises")
        if entreprise is None:
            return
        dossiers["Entreprise"] = (entreprise.name, entreprise / "documents")
    if mode in {"consultation", "comparaison", "question"}:
        consultation = choisir_dossier(DONNEES / "consultations", "Consultations")
        if consultation is None:
            return
        dossiers["Consultation"] = (consultation.name, consultation)

    inventaires = {}
    for role, (nom, dossier) in dossiers.items():
        inventaires[role] = inventorier_dossier(dossier, f"/{role.lower()}")
        afficher_inventaire(f"{role} « {nom} »", inventaires[role])

    if any(not inventaire.documents for inventaire in inventaires.values()):
        print("\nAucun document exploitable : analyse impossible.")
        return
    if not all(inventaire.complet for inventaire in inventaires.values()):
        if not confirmer("\nCes éléments ne seront pas analysés. Continuer ?"):
            print("Analyse annulée.")
            return

    noms = [nom for nom, _ in dossiers.values()]
    date = datetime.now()

    try:
        if mode == "comparaison":
            modele = creer_modele(nom_modele)
            analyse, rapport = executer_comparaison(
                ModeleOpenAI(modele),
                AgentLecteur(modele),
                (dossiers["Consultation"][0], inventaires["Consultation"].documents),
                (dossiers["Entreprise"][0], inventaires["Entreprise"].documents),
                SORTIE,
                date,
            )
            print(f"\n{resumer(analyse, rapport)}")
        else:
            documents = {}
            for inventaire in inventaires.values():
                documents |= inventaire.documents
            rapport = executer_historique(
                mode,
                question,
                documents,
                nom_modele,
                SORTIE / nom_de_rapport(mode, noms, date),
            )
            print(f"\nRapport : {rapport}")
    except (ReponseInvalide, DossierTropLong) as erreur:
        print(f"\nAnalyse interrompue : {erreur}")
