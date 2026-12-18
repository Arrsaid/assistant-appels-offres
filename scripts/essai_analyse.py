"""Comparaison sans menu, pour les essais répétés. Utilise la clé OpenAI."""

import os
import sys
from datetime import datetime

from dotenv import load_dotenv

from tender_assistant.adapters.agent import AgentLecteur
from tender_assistant.adapters.modele import ModeleOpenAI, creer_modele
from tender_assistant.cli.comparaison import executer_comparaison, resumer
from tender_assistant.cli.principal import DONNEES, RACINE, SORTIE
from tender_assistant.ingestion.lecture import charger_dossier


def main() -> None:
    consultation = sys.argv[1] if len(sys.argv) > 1 else "maintenance_portail"
    entreprise = sys.argv[2] if len(sys.argv) > 2 else "pme_a"

    load_dotenv(RACINE / ".env")
    modele = creer_modele(os.environ["OPENAI_MODEL"])

    analyse, rapport = executer_comparaison(
        ModeleOpenAI(modele),
        AgentLecteur(modele),
        (
            consultation,
            charger_dossier(DONNEES / "consultations" / consultation, "/consultation"),
        ),
        (
            entreprise,
            charger_dossier(
                DONNEES / "companies" / entreprise / "documents", "/entreprise"
            ),
        ),
        SORTIE,
        datetime.now(),
    )

    print(resumer(analyse, rapport))


if __name__ == "__main__":
    main()
