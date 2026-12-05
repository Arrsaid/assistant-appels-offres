from datetime import datetime
from pathlib import Path

import pytest

from tender_assistant.cli import principal
from tender_assistant.cli.comparaison import executer_comparaison, resumer
from tender_assistant.cli.historique import nom_de_rapport, obtenir_tache
from tender_assistant.cli.menu import choisir_dossier, confirmer, demander_mode
from tender_assistant.ingestion.lecture import charger_dossier
from tender_assistant.workflow.exigences import ExigencesExtraites
from tender_assistant.workflow.ports import Reponse
from tender_assistant.workflow.rapprochement import ConstatsExtraits

DONNEES = Path(__file__).resolve().parents[2] / "data" / "synthetic"
DATE = datetime(2026, 12, 5, 14, 30, 15)


def repondre(monkeypatch, *reponses: str) -> None:
    attendues = iter(reponses)
    monkeypatch.setattr("builtins.input", lambda _: next(attendues))


@pytest.mark.parametrize("mode", ["consultation", "entreprise"])
def test_les_parcours_libres_ont_une_tache(mode):
    assert "/skills/" in obtenir_tache(mode)


def test_la_question_est_transmise_et_obligatoire():
    assert obtenir_tache("question", "Quel budget ?").endswith(
        "Question : Quel budget ?"
    )
    assert obtenir_tache("question") is None
    assert obtenir_tache("consultation", "Quel budget ?") is None


@pytest.mark.parametrize("mode", ["comparaison", "inconnu"])
def test_un_mode_sans_parcours_libre_n_a_pas_de_tache(mode):
    assert obtenir_tache(mode) is None


def test_un_rapport_libre_a_un_nom_unique():
    assert nom_de_rapport("entreprise", ["pme_a"], DATE) == (
        "20261205-143015_entreprise_pme_a.md"
    )


def test_choisir_dossier_trie_et_retourne_le_dossier_selectionne(tmp_path, monkeypatch):
    (tmp_path / "zeta").mkdir()
    (tmp_path / "alpha").mkdir()
    repondre(monkeypatch, "3", "0", "1")

    assert choisir_dossier(tmp_path, "Dossiers de test") == tmp_path / "alpha"


def test_demander_mode_redemande_tant_que_le_choix_est_invalide(monkeypatch):
    repondre(monkeypatch, "9", "", "3")

    assert demander_mode() == "comparaison"


@pytest.mark.parametrize(
    ("reponses", "attendu"), [(["?", "oui"], True), (["N"], False)]
)
def test_confirmer(monkeypatch, reponses, attendu):
    repondre(monkeypatch, *reponses)

    assert confirmer("Continuer ?") is attendu


class FauxModele:
    def demander(self, **demande) -> Reponse:
        contenu = ExigencesExtraites.model_validate(
            {
                "exigences": [
                    {
                        "description": "Assurer un support de 8 h à 20 h.",
                        "nature": "obligatoire",
                        "citations": [
                            {
                                "document": "/consultation/01_consultation_maintenance.pdf",
                                "page": 1,
                                "section": "Exigences obligatoires",
                                "extrait": "Support du lundi au vendredi, de 8 h à 20 h",
                            }
                        ],
                    }
                ]
            }
        )
        return Reponse(contenu=contenu, jetons_entree=1000, jetons_sortie=100)


class FauxAgent:
    def chercher(self, **recu) -> Reponse:
        contenu = ConstatsExtraits.model_validate(
            {
                "constats": [
                    {
                        "exigence_id": "EX-01",
                        "statut": "non_fourni",
                        "justification": "Rien trouvé.",
                        "citations": [],
                        "valeurs": None,
                    }
                ]
            }
        )
        return Reponse(contenu=contenu, jetons_entree=5000, jetons_sortie=500)


def test_la_comparaison_enregistre_son_rapport(tmp_path):
    consultation = charger_dossier(
        DONNEES / "consultations" / "maintenance_portail", "/consultation"
    )
    entreprise = charger_dossier(
        DONNEES / "companies" / "pme_a" / "documents", "/entreprise"
    )

    analyse, rapport = executer_comparaison(
        FauxModele(),
        FauxAgent(),
        ("maintenance_portail", consultation),
        ("pme_a", entreprise),
        tmp_path,
        DATE,
    )

    assert rapport.name == "20261205-143015_maintenance_portail_pme_a.md"
    assert "| Non fourni | 1 |" in rapport.read_text(encoding="utf-8")
    assert "Jetons : 6000 lus, 600 produits" in resumer(analyse, rapport)


@pytest.fixture
def sans_ia(monkeypatch):
    """Garantit qu’aucun test du menu n’appelle OpenAI ni ne lit le vrai .env."""
    monkeypatch.setattr(principal, "load_dotenv", lambda _: None)

    def interdit(*arguments, **options):
        raise AssertionError("Le modèle ne devait pas être appelé.")

    monkeypatch.setattr(principal, "creer_modele", interdit)
    monkeypatch.setattr(principal, "executer_historique", interdit)


def test_sans_cle_le_programme_s_arrete_avant_le_menu(monkeypatch, sans_ia, capsys):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    repondre(monkeypatch)

    principal.main()

    assert "OPENAI_API_KEY ou OPENAI_MODEL absent" in capsys.readouterr().out


def test_un_dossier_incomplet_demande_confirmation(monkeypatch, sans_ia, capsys):
    monkeypatch.setenv("OPENAI_API_KEY", "cle-de-test")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-5.6-luna")
    repondre(monkeypatch, "3", "1", "1", "n")

    principal.main()

    sortie = capsys.readouterr().out
    assert "Entreprise « pme_a » : 10 document(s) lu(s)." in sortie
    assert "Ignoré, format non pris en charge : /entreprise/profile.json" in sortie
    assert "Consultation « maintenance_portail » : 1 document(s) lu(s)." in sortie
    assert sortie.rstrip().endswith("Analyse annulée.")
