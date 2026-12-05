from pathlib import Path

import pytest

from tender_assistant.domain.documents import Document, Page
from tender_assistant.domain.modeles import Citation, Exigence
from tender_assistant.ingestion.lecture import charger_dossier
from tender_assistant.workflow.ports import Reponse
from tender_assistant.workflow.rapprochement import ConstatsExtraits, rapprocher

DONNEES = Path(__file__).resolve().parents[2] / "data" / "synthetic"
SUPPORT = "/entreprise/08_support_maintenance.md"
SEMAINE = ["lundi", "mardi", "mercredi", "jeudi", "vendredi"]


class FauxAgent:
    """Rend une réponse préparée et retient ce qui lui a été demandé."""

    def __init__(self, *constats: dict):
        self.contenu = ConstatsExtraits.model_validate({"constats": list(constats)})
        self.recu = None

    def chercher(self, **recu) -> Reponse:
        self.recu = recu

        return Reponse(contenu=self.contenu, jetons_entree=9000, jetons_sortie=700)


@pytest.fixture
def documents():
    return charger_dossier(DONNEES / "companies" / "pme_a" / "documents", "/entreprise")


def exigence(identifiant: str = "EX-01") -> Exigence:
    return Exigence(
        id=identifiant,
        description="Assurer un support de 8 h à 20 h.",
        nature="obligatoire",
        citations=(
            Citation(
                document="/consultation/01_consultation_maintenance.pdf",
                page=1,
                section="Exigences obligatoires",
                extrait="Support du lundi au vendredi, de 8 h à 20 h",
            ),
        ),
    )


def citation(
    extrait: str = "Du lundi au vendredi, 9 h–18 h, heure de Paris",
    document: str = SUPPORT,
    page: int | None = None,
) -> dict:
    return {
        "document": document,
        "page": page,
        "section": "Couverture",
        "extrait": extrait,
    }


def constat(**champs) -> dict:
    return {
        "exigence_id": "EX-01",
        "statut": "couvert_declaratif",
        "justification": "Le support est décrit.",
        "citations": [citation()],
        "valeurs": None,
    } | champs


def plages(debut: str, fin: str) -> dict:
    return {
        "type": "plage",
        "demande": {"jours": SEMAINE, "debut": debut, "fin": fin},
        "offre": {"jours": SEMAINE, "debut": "09:00", "fin": "18:00"},
    }


def delais(unite_offre: str = "heures_ouvrees") -> dict:
    return {
        "type": "delai",
        "demande": {"valeur": 2, "unite": "heures_ouvrees"},
        "offre": {"valeur": 4, "unite": unite_offre},
        "limite_exclue": True,
    }


def motifs(resultat) -> list[tuple[str, str]]:
    return [(anomalie.element, anomalie.motif) for anomalie in resultat.anomalies]


def test_un_constat_fidele_est_accepte(documents):
    resultat = rapprocher(FauxAgent(constat()), [exigence()], documents)

    assert resultat.constats[0].statut == "couvert_declaratif"
    assert resultat.anomalies == ()
    assert (resultat.jetons_entree, resultat.jetons_sortie) == (9000, 700)


def test_l_ecart_est_calcule_par_le_code(documents):
    agent = FauxAgent(
        constat(statut="ecart_explicite", valeurs=plages("08:00", "20:00"))
    )

    resultat = rapprocher(agent, [exigence()], documents)

    assert resultat.constats[0].ecart.resume == "Il manque 1 h au début ; 2 h à la fin."
    assert resultat.anomalies == ()


def test_un_delai_est_compare(documents):
    agent = FauxAgent(constat(statut="ecart_explicite", valeurs=delais()))

    resultat = rapprocher(agent, [exigence()], documents)

    assert resultat.constats[0].ecart.resume == "Dépassement : 2 heures ouvrées."


@pytest.mark.parametrize(
    "champs",
    [
        {"statut": "couvert_declaratif", "valeurs": plages("08:00", "20:00")},
        {"statut": "ecart_explicite", "valeurs": plages("09:00", "18:00")},
        {"statut": "couvert_declaratif", "citations": []},
        {"statut": "ecart_explicite", "citations": []},
    ],
)
def test_un_statut_injustifie_devient_a_confirmer(documents, champs):
    resultat = rapprocher(FauxAgent(constat(**champs)), [exigence()], documents)

    assert resultat.constats[0].statut == "a_confirmer"
    assert motifs(resultat) == [("EX-01", "statut_retrograde")]


def test_la_raison_du_changement_de_statut_est_expliquee(documents):
    agent = FauxAgent(constat(valeurs=plages("08:00", "20:00")))

    resultat = rapprocher(agent, [exigence()], documents)

    assert resultat.anomalies[0].detail == (
        "couvert_declaratif contredit le calcul : "
        "Il manque 1 h au début ; 2 h à la fin."
    )


def test_des_unites_differentes_ne_sont_pas_converties(documents):
    agent = FauxAgent(constat(statut="a_confirmer", valeurs=delais("jours_ouvres")))

    resultat = rapprocher(agent, [exigence()], documents)

    assert resultat.constats[0].ecart is None
    assert motifs(resultat) == [("EX-01", "ecart_non_calculable")]


def test_une_citation_inventee_est_signalee(documents):
    agent = FauxAgent(constat(citations=[citation("Support assuré 24 h/24 et 7 j/7")]))

    resultat = rapprocher(agent, [exigence()], documents)

    assert motifs(resultat) == [("EX-01", "extrait_introuvable")]


def test_une_citation_mal_formee_ne_fait_pas_perdre_le_constat(documents):
    agent = FauxAgent(
        constat(citations=[citation(), citation(document="/skills/x.md")])
    )

    resultat = rapprocher(agent, [exigence()], documents)

    assert len(resultat.constats[0].citations) == 1
    assert motifs(resultat) == [("EX-01", "citation_refusee")]


def test_une_exigence_oubliee_est_signalee(documents):
    resultat = rapprocher(
        FauxAgent(constat()), [exigence("EX-01"), exigence("EX-02")], documents
    )

    assert motifs(resultat) == [("EX-02", "constat_manquant")]


def test_les_constats_en_trop_sont_ecartes(documents):
    agent = FauxAgent(
        constat(),
        constat(justification="Doublon."),
        constat(exigence_id="EX-99"),
    )

    resultat = rapprocher(agent, [exigence()], documents)

    assert [c.justification for c in resultat.constats] == ["Le support est décrit."]
    assert motifs(resultat) == [
        ("EX-01", "constat_en_double"),
        ("EX-99", "exigence_inconnue"),
    ]


def test_les_constats_sont_ranges_par_exigence(documents):
    agent = FauxAgent(constat(exigence_id="EX-02"), constat())

    resultat = rapprocher(agent, [exigence("EX-01"), exigence("EX-02")], documents)

    assert [c.exigence_id for c in resultat.constats] == ["EX-01", "EX-02"]


def test_une_justification_vide_est_remplacee(documents):
    resultat = rapprocher(
        FauxAgent(constat(justification=" ")), [exigence()], documents
    )

    assert resultat.constats[0].justification == "Aucune justification."


def test_une_citation_de_pdf_est_rattachee_a_la_source():
    pdf = Document(
        chemin="/entreprise/cv.pdf",
        pages=(Page(numero=1, texte="Sept ans d’expérience en développement."),),
    )
    agent = FauxAgent(
        constat(
            citations=[citation("Sept ans d’expérience", "/entreprise/cv.pdf.md", 1)]
        )
    )

    resultat = rapprocher(agent, [exigence()], {pdf.chemin: pdf})

    assert resultat.constats[0].citations[0].document == "/entreprise/cv.pdf"
    assert resultat.anomalies == ()
    assert list(agent.recu["fichiers"]) == ["/entreprise/cv.pdf.md"]


def test_l_agent_ne_recoit_que_les_documents_de_l_entreprise(documents):
    agent = FauxAgent(constat())

    rapprocher(agent, [exigence()], documents)

    assert len(agent.recu["fichiers"]) == 10
    assert all(c.startswith("/entreprise/") for c in agent.recu["fichiers"])
    assert '"id": "EX-01"' in agent.recu["demande"]
    assert "Support du lundi au vendredi" in agent.recu["demande"]
    assert "Ne décide jamais" in agent.recu["instructions"]
