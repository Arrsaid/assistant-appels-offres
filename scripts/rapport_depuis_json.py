"""Régénère un rapport à partir des données d’une analyse. Gratuit : aucun appel à l’IA."""

import sys
from pathlib import Path

from tender_assistant.export.rapport import AnalyseEnregistree, rediger_rapport


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage : rapport_depuis_json.py <fichier .json>")

    donnees = Path(sys.argv[1])
    analyse = AnalyseEnregistree.model_validate_json(
        donnees.read_text(encoding="utf-8")
    )

    rapport = donnees.with_suffix(".md")
    rapport.write_text(rediger_rapport(analyse), encoding="utf-8")

    print(f"Rapport régénéré : {rapport}")


if __name__ == "__main__":
    main()
