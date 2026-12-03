from pathlib import Path

import pytest
from pypdf import PdfWriter

from tender_assistant.domain.citations import Verdict, verifier_citation
from tender_assistant.domain.modeles import Citation
from tender_assistant.ingestion import lecture
from tender_assistant.ingestion.lecture import (
    DocumentIllisible,
    charger_document,
    charger_dossier,
    pages_sans_texte,
    rendre_pour_agent,
)

DONNEES = Path(__file__).resolve().parents[2] / "data" / "synthetic"
MAINTENANCE = DONNEES / "consultations" / "maintenance_portail"
PDF_REEL = MAINTENANCE / "01_consultation_maintenance.pdf"
CHEMIN_PDF = "/consultation/01_consultation_maintenance.pdf"


def creer_pdf(chemin: Path, pages: int = 1, mot_de_passe: str | None = None) -> Path:
    redacteur = PdfWriter()

    for _ in range(pages):
        redacteur.add_blank_page(width=200, height=200)
    if mot_de_passe is not None:
        redacteur.encrypt(mot_de_passe, algorithm="AES-256")

    redacteur.write(chemin)

    return chemin


def test_un_pdf_est_lu_page_par_page():
    document = charger_document(PDF_REEL, CHEMIN_PDF)

    assert document.chemin == CHEMIN_PDF
    assert [page.numero for page in document.pages] == [1, 2]
    assert "80 000 EUR HT par année" in document.pages[0].texte
    assert "15 janvier 2027" in document.pages[1].texte


def test_un_markdown_a_une_seule_page_sans_numero(tmp_path):
    chemin = tmp_path / "note.md"
    chemin.write_text("Douze salariés.", encoding="utf-8")

    document = charger_document(chemin, "/entreprise/note.md")

    assert [(page.numero, page.texte) for page in document.pages] == [
        (None, "Douze salariés.")
    ]


@pytest.mark.parametrize(
    ("page", "extrait", "attendu"),
    [
        (1, "Support du lundi au vendredi, de 8 h à 20 h", Verdict.VERIFIEE),
        (1, "Maintenance d’un portail clients", Verdict.VERIFIEE),
        (2, "Support du lundi au vendredi", Verdict.EXTRAIT_INTROUVABLE),
        (1, "Support 24 h/24 et 7 j/7", Verdict.EXTRAIT_INTROUVABLE),
    ],
)
def test_les_citations_sont_verifiees_sur_le_vrai_pdf(page, extrait, attendu):
    documents = charger_dossier(MAINTENANCE, "/consultation")
    citation = Citation(
        document=CHEMIN_PDF,
        page=page,
        section="Exigences obligatoires",
        extrait=extrait,
    )

    assert verifier_citation(citation, documents) == attendu


def test_un_dossier_charge_les_sous_dossiers_et_ignore_les_autres_formats(tmp_path):
    (tmp_path / "annexes").mkdir()
    (tmp_path / "annexes" / "b.MD").write_text("Annexe.", encoding="utf-8")
    (tmp_path / "a.md").write_text("Besoin.", encoding="utf-8")
    (tmp_path / "profile.json").write_text("{}", encoding="utf-8")

    documents = charger_dossier(tmp_path, "/consultation")

    assert list(documents) == ["/consultation/a.md", "/consultation/annexes/b.MD"]


def test_un_lien_symbolique_ne_sort_pas_du_dossier(tmp_path):
    dossier = tmp_path / "dossier"
    dossier.mkdir()
    secret = tmp_path / "secret.md"
    secret.write_text("Confidentiel.", encoding="utf-8")

    try:
        (dossier / "lien.md").symlink_to(secret)
    except OSError:
        pytest.skip("Windows interdit les liens symboliques à ce compte")

    assert charger_dossier(dossier, "/consultation") == {}


@pytest.mark.parametrize(
    ("nom", "contenu", "message"),
    [
        ("faux.pdf", b"Ceci est du texte.", "pas un PDF"),
        ("casse.pdf", b"%PDF-1.7\n contenu abime", "endommagé"),
        ("note.md", b"\xff\xfe\xe9", "non UTF-8"),
        ("tableau.xlsx", b"PK", "non pris en charge"),
    ],
)
def test_un_fichier_inexploitable_est_refuse(tmp_path, nom, contenu, message):
    chemin = tmp_path / nom
    chemin.write_bytes(contenu)

    with pytest.raises(DocumentIllisible, match=message):
        charger_document(chemin, f"/consultation/{nom}")


def test_un_pdf_protege_est_refuse(tmp_path):
    chemin = creer_pdf(tmp_path / "secret.pdf", mot_de_passe="secret")

    with pytest.raises(DocumentIllisible, match="mot de passe"):
        charger_document(chemin, "/consultation/secret.pdf")


def test_un_pdf_chiffre_sans_mot_de_passe_est_lu(tmp_path):
    chemin = creer_pdf(tmp_path / "ouvert.pdf", mot_de_passe="")

    assert len(charger_document(chemin, "/consultation/ouvert.pdf").pages) == 1


def test_un_pdf_trop_long_est_refuse(tmp_path, monkeypatch):
    monkeypatch.setattr(lecture, "PAGES_MAX", 2)
    chemin = creer_pdf(tmp_path / "long.pdf", pages=3)

    with pytest.raises(DocumentIllisible, match="plus de 2 pages"):
        charger_document(chemin, "/consultation/long.pdf")


def test_un_fichier_trop_volumineux_est_refuse(tmp_path, monkeypatch):
    monkeypatch.setattr(lecture, "TAILLE_MAX_OCTETS", 3)
    chemin = tmp_path / "note.md"
    chemin.write_text("Trop long.", encoding="utf-8")

    with pytest.raises(DocumentIllisible, match="trop volumineux"):
        charger_document(chemin, "/consultation/note.md")


def test_les_pages_sans_texte_sont_signalees(tmp_path):
    scan = creer_pdf(tmp_path / "scan.pdf", pages=2)
    vide = charger_document(scan, "/consultation/scan.pdf")
    lisible = charger_document(PDF_REEL, CHEMIN_PDF)

    assert pages_sans_texte(vide) == (1, 2)
    assert pages_sans_texte(lisible) == ()


def test_un_pdf_est_presente_a_l_agent_avec_ses_pages():
    chemin, contenu = rendre_pour_agent(charger_document(PDF_REEL, CHEMIN_PDF))

    assert chemin == f"{CHEMIN_PDF}.md"
    assert f"Source originale : `{CHEMIN_PDF}`" in contenu
    assert "--- Page 1 ---" in contenu
    assert "--- Page 2 ---" in contenu


def test_un_markdown_est_presente_a_l_agent_tel_quel(tmp_path):
    chemin = tmp_path / "note.md"
    chemin.write_text("# Titre", encoding="utf-8")

    document = charger_document(chemin, "/entreprise/note.md")

    assert rendre_pour_agent(document) == ("/entreprise/note.md", "# Titre")
