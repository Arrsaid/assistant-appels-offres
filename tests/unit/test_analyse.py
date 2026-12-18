import json
from pathlib import Path

import pytest

from tender_assistant.ingestion.lecture import charger_dossier
from tender_assistant.workflow.analyse import analyser, construire_workflow
from tender_assistant.workflow.exigences import ExigencesExtraites
from tender_assistant.workflow.ports import Reponse, ReponseInvalide
from tender_assistant.workflow.rapprochement import ConstatsExtraits

DONNEES = Path(__file__).resolve().parents[2] / "data" / "synthetic"
PDF = "/consultation/01_consultation_maintenance.pdf"
SUPPORT = "/entreprise/08_support_maintenance.md"
PLAGE = "Du lundi au vendredi, 9 h–18 h, heure de Paris"
INVENTEE = "Support assuré 24 h/24 et 7 j/7"


class FauxModele:
    """Rend deux exigences ; la seconde peut citer un extrait choisi."""

    def __init__(self, second_extrait: str = "Support du lundi au vendredi"):
        self.extraits = ["Support du lundi au vendredi, de 8 h à 20 h", second_extrait]

    def demander(self, **demande) -> Reponse:
        exigences = [
            {
                "description": "Assurer un support de 8 h à 20 h.",
                "nature": "obligatoire",
                "citations": [
                    {
                        "document": PDF,
                        "page": 1,
                        "section": "Exigences obligatoires",
                        "extrait": extrait,
                    }
                ],
            }
            for extrait in self.extraits
        ]
        contenu = ExigencesExtraites.model_validate({"exigences": exigences})

        return Reponse(contenu=contenu, jetons_entree=1000, jetons_sortie=100)


class FauxAgent:
    """Rend une réponse préparée par appel, et retient chaque demande."""

    def __init__(self, *reponses):
        self.reponses = list(reponses)
        self.demandes = []

    def chercher(self, **recu) -> Reponse:
        self.demandes.append(json.loads(recu["demande"]))
        reponse = self.reponses.pop(0)
        if isinstance(reponse, Exception):
            raise reponse

        contenu = ConstatsExtraits.model_validate({"constats": reponse})

        return Reponse(contenu=contenu, jetons_entree=5000, jetons_sortie=500)


def constat(identifiant: str, extrait: str = PLAGE, statut="couvert_declaratif"):
    return {
        "exigence_id": identifiant,
        "statut": statut,
        "justification": "Le support est décrit.",
        "citations": [
            {
                "document": SUPPORT,
                "page": None,
                "section": "Couverture",
                "extrait": extrait,
            }
        ],
        "valeurs": None,
    }


@pytest.fixture
def dossiers():
    return (
        charger_dossier(
            DONNEES / "consultations" / "maintenance_portail", "/consultation"
        ),
        charger_dossier(DONNEES / "companies" / "pme_a" / "documents", "/entreprise"),
    )


def lancer(agent, dossiers, modele=None):
    return analyser(modele or FauxModele(), agent, *dossiers)


def motifs(resultat):
    return [(anomalie.element, anomalie.motif) for anomalie in resultat.anomalies]


def test_sans_anomalie_l_agent_n_est_appele_qu_une_fois(dossiers):
    agent = FauxAgent([constat("EX-01"), constat("EX-02")])

    resultat = lancer(agent, dossiers)

    assert len(agent.demandes) == 1
    assert resultat.corrections == 0
    assert resultat.anomalies == ()
    assert (resultat.jetons_entree, resultat.jetons_sortie) == (6000, 600)


def test_seule_l_exigence_en_defaut_est_renvoyee_avec_ses_raisons(dossiers):
    agent = FauxAgent(
        [constat("EX-01"), constat("EX-02", INVENTEE)],
        [constat("EX-02")],
    )

    resultat = lancer(agent, dossiers)

    correction = agent.demandes[1]
    assert [element["id"] for element in correction] == ["EX-02"]
    assert correction[0]["a_corriger"] == [f"extrait_introuvable : {INVENTEE}"]
    assert resultat.corrections == 1
    assert resultat.anomalies == ()
    assert [c.statut for c in resultat.constats] == ["couvert_declaratif"] * 2
    assert (resultat.jetons_entree, resultat.jetons_sortie) == (11000, 1100)


def test_un_constat_oublie_est_redemande(dossiers):
    agent = FauxAgent([constat("EX-01")], [constat("EX-02")])

    resultat = lancer(agent, dossiers)

    assert agent.demandes[1][0]["a_corriger"][0].startswith("constat_manquant")
    assert [c.exigence_id for c in resultat.constats] == ["EX-01", "EX-02"]
    assert resultat.anomalies == ()


def test_il_n_y_a_qu_une_correction_puis_le_statut_est_retrograde(dossiers):
    agent = FauxAgent(
        [constat("EX-01"), constat("EX-02", INVENTEE)],
        [constat("EX-02", INVENTEE)],
    )

    resultat = lancer(agent, dossiers)

    assert len(agent.demandes) == 2
    assert resultat.constats[1].statut == "a_confirmer"
    assert motifs(resultat) == [
        ("EX-02", "extrait_introuvable"),
        ("EX-02", "statut_retrograde"),
    ]


def test_une_correction_moins_bonne_est_ignoree(dossiers):
    pire = constat("EX-02", INVENTEE)
    pire["citations"] = pire["citations"] * 2
    agent = FauxAgent([constat("EX-01"), constat("EX-02", INVENTEE)], [pire])

    resultat = lancer(agent, dossiers)

    assert len(resultat.constats[1].citations) == 1
    assert motifs(resultat).count(("EX-02", "extrait_introuvable")) == 1


def test_une_correction_en_echec_n_efface_pas_le_premier_resultat(dossiers):
    agent = FauxAgent(
        [constat("EX-01"), constat("EX-02", INVENTEE)],
        ReponseInvalide("limite d’appels atteinte"),
    )

    resultat = lancer(agent, dossiers)

    assert [c.exigence_id for c in resultat.constats] == ["EX-01", "EX-02"]
    assert ("analyse", "correction_impossible") in motifs(resultat)
    assert resultat.corrections == 1


def test_les_constats_en_trop_ne_declenchent_pas_de_correction(dossiers):
    agent = FauxAgent(
        [constat("EX-01"), constat("EX-01"), constat("EX-02"), constat("EX-99")]
    )

    resultat = lancer(agent, dossiers)

    assert len(agent.demandes) == 1
    assert motifs(resultat) == [
        ("EX-01", "constat_en_double"),
        ("EX-99", "exigence_inconnue"),
    ]


def test_les_anomalies_de_l_extraction_sont_conservees(dossiers):
    agent = FauxAgent([constat("EX-01"), constat("EX-02")])

    resultat = lancer(agent, dossiers, FauxModele(second_extrait=INVENTEE))

    assert len(agent.demandes) == 1
    assert motifs(resultat) == [("EX-02", "extrait_introuvable")]


def test_le_workflow_a_les_etapes_de_l_architecture():
    graphe = construire_workflow(FauxModele(), FauxAgent()).get_graph()

    assert set(graphe.nodes) == {
        "__start__",
        "extraire",
        "comparer",
        "corriger",
        "finaliser",
        "__end__",
    }
