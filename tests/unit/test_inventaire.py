from pathlib import Path

from pypdf import PdfWriter

from tender_assistant.ingestion.lecture import inventorier_dossier

DONNEES = Path(__file__).resolve().parents[2] / "data" / "synthetic"


def test_un_dossier_lisible_est_complet():
    inventaire = inventorier_dossier(
        DONNEES / "consultations" / "portail_web", "/consultation"
    )

    assert len(inventaire.documents) == 3
    assert inventaire.complet


def test_un_format_non_pris_en_charge_est_signale_et_non_tu():
    inventaire = inventorier_dossier(
        DONNEES / "companies" / "pme_a" / "documents", "/entreprise"
    )

    assert inventaire.ignores == ("/entreprise/profile.json",)
    assert len(inventaire.documents) == 10
    assert not inventaire.complet


def test_un_fichier_illisible_n_empeche_pas_de_lire_les_autres(tmp_path):
    (tmp_path / "a.md").write_text("Besoin.", encoding="utf-8")
    (tmp_path / "faux.pdf").write_text("Ceci n’est pas un PDF.", encoding="utf-8")

    inventaire = inventorier_dossier(tmp_path, "/consultation")

    assert list(inventaire.documents) == ["/consultation/a.md"]
    assert inventaire.illisibles == {
        "/consultation/faux.pdf": "faux.pdf : ce n’est pas un PDF"
    }
    assert not inventaire.complet


def test_les_pages_sans_texte_sont_reperees(tmp_path):
    redacteur = PdfWriter()
    redacteur.add_blank_page(width=200, height=200)
    redacteur.write(tmp_path / "scan.pdf")

    inventaire = inventorier_dossier(tmp_path, "/consultation")

    assert inventaire.pages_sans_texte == {"/consultation/scan.pdf": (1,)}
    assert not inventaire.complet


def test_les_fichiers_caches_sont_ignores_sans_bruit(tmp_path):
    (tmp_path / "a.md").write_text("Besoin.", encoding="utf-8")
    (tmp_path / ".DS_Store").write_bytes(b"\x00")

    inventaire = inventorier_dossier(tmp_path, "/consultation")

    assert inventaire.ignores == ()
    assert inventaire.complet
