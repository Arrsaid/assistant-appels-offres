"""Parcours encore rédigés librement par l’agent, sans contrôle des citations.

Ils seront remplacés un à un par des chaînes vérifiées, comme la comparaison.
"""

from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

from deepagents.backends.utils import create_file_data

from tender_assistant.agent import creer_agent
from tender_assistant.domain.documents import Document
from tender_assistant.ingestion.lecture import rendre_pour_agent

PAQUET = Path(__file__).resolve().parents[1]


def _tache(skill: str, perimetre: str) -> str:
    return (
        f"Commence par lire intégralement le skill /skills/{skill}/SKILL.md "
        f"avec read_file, puis applique sa méthode. {perimetre} "
        "Si le skill est inaccessible, signale le problème au lieu de répondre."
    )


TACHES = {
    "consultation": "Analyse la consultation sélectionnée. "
    + _tache(
        "analyse-consultation",
        "Consulte uniquement les documents sous /consultation/.",
    ),
    "entreprise": "Réalise une synthèse de l’entreprise sélectionnée. "
    + _tache(
        "resume-entreprise",
        "Consulte uniquement les documents sous /entreprise/.",
    ),
    "question": "Réponds à la question de l’utilisateur. "
    + _tache(
        "question-documents",
        "Consulte uniquement les documents nécessaires sous /entreprise/ "
        "et /consultation/.",
    ),
}


def obtenir_tache(mode: str, question: str | None = None) -> str | None:
    if mode not in TACHES or (mode == "question") != bool(question):
        return None

    tache = TACHES[mode]

    return f"{tache} Question : {question}" if question else tache


def executer_historique(
    mode: str,
    question: str | None,
    documents: Mapping[str, Document],
    nom_modele: str,
    fichier_sortie: Path,
) -> Path:
    tache = obtenir_tache(mode, question)
    if tache is None:
        raise ValueError(f"Mode inconnu : {mode}")

    agent = creer_agent(
        instructions=(PAQUET / "prompts" / "systeme.md").read_text(encoding="utf-8"),
        nom_modele=nom_modele,
    )
    resultat = agent.invoke(
        {
            "files": _fichiers_agent(documents),
            "messages": [{"role": "user", "content": tache}],
        }
    )

    print("\nAppels d’outils effectués :")
    for message in resultat["messages"]:
        for appel in getattr(message, "tool_calls", []):
            print(appel["name"], appel["args"])

    fichier_sortie.parent.mkdir(parents=True, exist_ok=True)
    fichier_sortie.write_text(resultat["messages"][-1].text, encoding="utf-8")

    return fichier_sortie


def nom_de_rapport(mode: str, noms: list[str], date: datetime) -> str:
    return "_".join([f"{date:%Y%m%d-%H%M%S}", mode, *noms]) + ".md"


def _fichiers_agent(documents: Mapping[str, Document]) -> dict:
    fichiers = {
        "/AGENTS.md": (PAQUET / "AGENTS.md").read_text(encoding="utf-8"),
    }

    dossier_skills = PAQUET / "skills"
    for chemin in sorted(dossier_skills.rglob("*")):
        if chemin.is_file():
            relatif = chemin.relative_to(dossier_skills).as_posix()
            fichiers[f"/skills/{relatif}"] = chemin.read_text(encoding="utf-8")

    fichiers |= dict(rendre_pour_agent(document) for document in documents.values())

    return {chemin: create_file_data(contenu) for chemin, contenu in fichiers.items()}
