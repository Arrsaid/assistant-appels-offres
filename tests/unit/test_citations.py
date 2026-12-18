import pytest

from tender_assistant.domain.citations import Verdict, verifier_citation
from tender_assistant.domain.documents import Document, Page
from tender_assistant.domain.modeles import Citation

PDF = "/consultation/01_consultation_maintenance.pdf"
CONDITIONS = "/consultation/02_conditions.md"
PRESENTATION = "/entreprise/01_presentation.md"
METHODES = "/entreprise/06_methodes_qualite.md"
SUPPORT = "/entreprise/08_support_maintenance.md"
JUSTIFICATIFS = "/entreprise/09_justificatifs.md"


def document_markdown(chemin: str, texte: str) -> Document:
    return Document(chemin=chemin, pages=(Page(numero=None, texte=texte),))


DOCUMENTS = {
    document.chemin: document
    for document in (
        Document(
            chemin=PDF,
            pages=(
                Page(
                    numero=1,
                    texte=(
                        "Maintenance d’un\nportail clients\n\n"
                        "• Support du lundi au vendredi, de 8 h à 20 h, heure de Paris."
                    ),
                ),
                Page(
                    numero=2,
                    texte=(
                        "Calendrier\n"
                        "• Démarrage attendu : 15 janvier 2027.\n"
                        "Le candidat doit préciser :\n"
                        "• l’équipe mobilisée ;\n"
                        "• la procédure d’escalade ;\n"
                        "1. Délai\n"
                        "• ..."
                    ),
                ),
            ),
        ),
        document_markdown(
            CONDITIONS,
            "Le budget maximal de **160 000 EUR HT** concerne uniquement "
            "le développement initial.",
        ),
        document_markdown(
            PRESENTATION,
            "## Limites explicites\n\n"
            "Aucune astreinte 24 h/24 ; aucune référence de migration Java ; "
            "aucune certification ISO 27001 détenue.\n\n"
            "Une sauvegarde n’est pas une preuve de haute disponibilité.",
        ),
        document_markdown(
            METHODES,
            "## Compétences non démontrées\n\n"
            "Le QA prépare les scénarios de test. Délai moyen de 3,5 jours ouvrés. "
            "L’entreprise n’assure plus le support de nuit. "
            "Aucun contrat ni qualification d’hébergeur n’est fourni.",
        ),
        document_markdown(
            SUPPORT,
            "Du lundi au vendredi, 9 h–18 h, heure de Paris, hors jours fériés "
            "français. Pas de couverture de nuit, de week-end ou d’astreinte "
            "24 h/24 incluse.",
        ),
        document_markdown(
            JUSTIFICATIFS,
            "| Élément | État |\n"
            "|---|---|\n"
            "| Références de projets | Fiches fournies |\n"
            "| Certification ISO 27001 | Non détenue dans le scénario |",
        ),
    )
}


def verdict(document: str, extrait: str, page: int | None = None) -> Verdict:
    citation = Citation(
        document=document,
        page=page,
        section="Section",
        extrait=extrait,
    )

    return verifier_citation(citation, DOCUMENTS)


@pytest.mark.parametrize(
    ("document", "page", "extrait"),
    [
        (PDF, 1, "Support du lundi au vendredi, de 8 h à 20 h, heure de Paris."),
        (PDF, 1, "support du lundi au vendredi"),
        (PDF, 1, "Maintenance d'un portail clients"),
        (PDF, 2, "Démarrage attendu : 15 janvier 2027"),
        (PDF, 2, "l’équipe mobilisée ;"),
        (PDF, 2, "• l’équipe mobilisée"),
        (PDF, 2, "Délai"),
        (PDF, 2, "la procédure d’escalade ;"),
        (CONDITIONS, None, "Le budget maximal de 160 000 EUR HT"),
        (CONDITIONS, None, "budget maximal de 160\u00a0000 EUR HT"),
        (PRESENTATION, None, "Limites explicites Aucune astreinte 24 h/24"),
        (PRESENTATION, None, "aucune certification ISO 27001 détenue"),
        (METHODES, None, "Le QA prépare les scénarios de test"),
        (METHODES, None, "ni qualification d’hébergeur n’est fourni"),
        (SUPPORT, None, "Du lundi au vendredi, 9 h-18 h, heure de Paris"),
        (JUSTIFICATIFS, None, "Références de projets | Fiches fournies"),
    ],
)
def test_une_citation_fidele_est_verifiee(document, page, extrait):
    assert verdict(document, extrait, page) == Verdict.VERIFIEE


@pytest.mark.parametrize(
    ("document", "extrait"),
    [
        (SUPPORT, "Support assuré 24 h/24 et 7 j/7"),
        (CONDITIONS, "60 000 EUR HT concerne"),
        (CONDITIONS, "000 EUR HT concerne"),
        (CONDITIONS, "Le budget maximal de 160"),
        (METHODES, "5 jours ouvrés"),
        (SUPPORT, "Du lundi au vendre"),
    ],
)
def test_un_extrait_invente_ou_coupe_est_introuvable(document, extrait):
    assert verdict(document, extrait) == Verdict.EXTRAIT_INTROUVABLE


@pytest.mark.parametrize(
    ("document", "extrait"),
    [
        (PRESENTATION, "certification ISO 27001 détenue"),
        (PRESENTATION, "une preuve de haute disponibilité"),
        (METHODES, "le support de nuit"),
        (SUPPORT, "astreinte 24 h/24 incluse"),
        (JUSTIFICATIFS, "Certification ISO 27001"),
    ],
)
def test_une_negation_oubliee_est_detectee(document, extrait):
    assert verdict(document, extrait) == Verdict.NEGATION_OMISE


@pytest.mark.parametrize(
    ("document", "page", "extrait"),
    [
        (SUPPORT, None, "9 h"),
        (PDF, 2, "Calendrier"),
        (PDF, 2, "l’équipe"),
        (PDF, 2, "..."),
    ],
)
def test_un_extrait_trop_court_ne_prouve_rien(document, page, extrait):
    assert verdict(document, extrait, page) == Verdict.EXTRAIT_TROP_COURT


def test_deux_morceaux_colles_sont_introuvables():
    assert (
        verdict(PDF, "Le candidat doit préciser : • la procédure d’escalade", page=2)
        == Verdict.EXTRAIT_INTROUVABLE
    )


def test_un_document_inconnu_est_refuse():
    assert (
        verdict("/entreprise/99_inexistant.md", "Du lundi au vendredi")
        == Verdict.DOCUMENT_INCONNU
    )


@pytest.mark.parametrize(
    ("document", "page"),
    [(PDF, 3), (PDF, None), (SUPPORT, 1)],
)
def test_une_page_inconnue_est_refusee(document, page):
    assert verdict(document, "Du lundi au vendredi", page) == Verdict.PAGE_INCONNUE


def test_un_extrait_place_sur_une_autre_page_est_introuvable():
    assert (
        verdict(PDF, "Support du lundi au vendredi", page=2)
        == Verdict.EXTRAIT_INTROUVABLE
    )
