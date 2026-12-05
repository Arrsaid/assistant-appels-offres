from pathlib import Path

from tender_assistant.ingestion.lecture import Inventaire

MODES = {
    "1": ("consultation", "Analyser une consultation (rédaction libre, non vérifiée)"),
    "2": ("entreprise", "Synthétiser une entreprise (rédaction libre, non vérifiée)"),
    "3": ("comparaison", "Comparer une entreprise à une consultation (vérifiée)"),
    "4": ("question", "Poser une question (rédaction libre, non vérifiée)"),
}


def demander_mode() -> str:
    print("\nQue souhaitez-vous faire ?")
    for numero, (_, libelle) in MODES.items():
        print(f"{numero}. {libelle}")

    while True:
        choix = input(f"\nVotre choix ({', '.join(MODES)}) : ").strip()
        if choix in MODES:
            return MODES[choix][0]

        print("Choix invalide.")


def demander_question() -> str:
    while True:
        question = input("\nVotre question : ").strip()
        if question:
            return question

        print("La question ne peut pas être vide.")


def choisir_dossier(racine: Path, titre: str) -> Path | None:
    if not racine.is_dir():
        print(f"Dossier introuvable : {racine}")
        return None

    dossiers = sorted(
        (chemin for chemin in racine.iterdir() if chemin.is_dir()),
        key=lambda chemin: chemin.name.lower(),
    )
    if not dossiers:
        print(f"Aucun dossier disponible dans : {racine}")
        return None

    print(f"\n{titre} disponibles :")
    for numero, dossier in enumerate(dossiers, start=1):
        print(f"{numero}. {dossier.name}")

    while True:
        choix = input(f"\nVotre choix (1 à {len(dossiers)}) : ").strip()
        if choix.isdigit() and 1 <= int(choix) <= len(dossiers):
            return dossiers[int(choix) - 1]

        print("Choix invalide. Réessayez.")


def confirmer(question: str) -> bool:
    while True:
        reponse = input(f"{question} (o/n) : ").strip().lower()
        if reponse in {"o", "oui"}:
            return True
        if reponse in {"n", "non"}:
            return False


def afficher_inventaire(nom: str, inventaire: Inventaire) -> None:
    """Dit ce qui sera analysé, et surtout ce qui ne le sera pas."""
    print(f"\n{nom} : {len(inventaire.documents)} document(s) lu(s).")

    for chemin in inventaire.ignores:
        print(f"  ! Ignoré, format non pris en charge : {chemin}")
    for chemin, raison in inventaire.illisibles.items():
        print(f"  ! Illisible : {chemin} ({raison})")
    for chemin, pages in inventaire.pages_sans_texte.items():
        liste = ", ".join(str(page) for page in pages)
        print(f"  ! Sans texte, peut-être scanné : {chemin}, page(s) {liste}")
