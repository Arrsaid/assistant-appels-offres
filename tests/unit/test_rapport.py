from datetime import datetime

import pytest

from tender_assistant.domain.controles import Anomalie
from tender_assistant.domain.ecarts import EcartPlage
from tender_assistant.domain.modeles import Citation, Constat, Exigence
from tender_assistant.export.rapport import (
    AnalyseEnregistree,
    enregistrer_analyse,
    rediger_rapport,
    securiser,
)
from tender_assistant.workflow.analyse import ResultatAnalyse

DATE = datetime(2026, 12, 5, 14, 30, 15)
SEMAINE = ["lundi", "mardi", "mercredi", "jeudi", "vendredi"]
PIEGE = "Texte | piégé\n![image](https://exemple.invalid/fuite?x=1) <script>"
INVENTEE = "Support assuré 24 h/24 et 7 j/7"


def citation(document: str, extrait: str, page: int | None = None) -> Citation:
    return Citation(document=document, page=page, section="Section", extrait=extrait)


def exigence(identifiant: str, nature: str, description: str) -> Exigence:
    return Exigence(
        id=identifiant,
        description=description,
        nature=nature,
        citations=(
            citation("/consultation/01.pdf", "Support de 8 h à 20 h requis", 1),
        ),
    )


def creer_resultat(**modifications) -> ResultatAnalyse:
    valeurs = {
        "exigences": (
            exigence("EX-01", "souhaitee", "Organiser des ateliers à Lyon"),
            exigence("EX-02", "obligatoire", "Assurer un support de 8 h à 20 h"),
            exigence("EX-03", "obligatoire", "Fournir un rapport mensuel"),
            exigence("EX-04", "obligatoire", "Respecter un budget"),
        ),
        "constats": (
            Constat(
                exigence_id="EX-01",
                statut="ecart_explicite",
                justification="Aucun atelier prévu.",
                citations=(citation("/entreprise/a.md", "Aucun atelier sur site"),),
            ),
            Constat(
                exigence_id="EX-02",
                statut="ecart_explicite",
                justification="Le support finit plus tôt de deux heures le matin.",
                citations=(
                    citation("/entreprise/b.md", "Du lundi au vendredi, 9 h–18 h"),
                ),
                ecart=EcartPlage(
                    demande={"jours": SEMAINE, "debut": "08:00", "fin": "20:00"},
                    offre={"jours": SEMAINE, "debut": "09:00", "fin": "18:00"},
                ),
            ),
            Constat(
                exigence_id="EX-04",
                statut="a_confirmer",
                justification="Aucun prix ferme.",
                citations=(citation("/entreprise/c.md", INVENTEE),),
            ),
        ),
        "anomalies": (
            Anomalie(element="EX-03", motif="constat_manquant", detail="Rien rendu."),
            Anomalie(element="EX-04", motif="extrait_introuvable", detail=INVENTEE),
        ),
        "corrections": 1,
        "jetons_entree": 15000,
        "jetons_sortie": 2500,
    }

    return ResultatAnalyse(**(valeurs | modifications))


def analyse(resultat: ResultatAnalyse | None = None, **contexte) -> AnalyseEnregistree:
    valeurs = {"consultation": "maintenance_portail", "entreprise": "pme_a"} | contexte

    return AnalyseEnregistree(
        date=DATE, resultat=resultat or creer_resultat(), **valeurs
    )


def rediger(resultat: ResultatAnalyse | None = None) -> str:
    return rediger_rapport(analyse(resultat))


def section(rapport: str, titre: str) -> str:
    return rapport.split(f"## {titre}")[1].split("\n## ")[0]


def detail(rapport: str, identifiant: str) -> str:
    return rapport.split(f"### {identifiant}")[1].split("\n### ")[0]


def test_l_entete_rappelle_que_la_decision_reste_humaine():
    rapport = rediger()

    assert rapport.startswith("# Analyse d’une consultation")
    assert "| Consultation | maintenance\\_portail |" in rapport
    assert "| Date | 05/12/2026 14:30 |" in rapport
    assert "ne constitue pas une décision de répondre" in rapport


def test_la_synthese_compte_les_statuts_et_les_oublis():
    synthese = section(rediger(), "Synthèse")

    assert "| Écart explicite | 2 |" in synthese
    assert "| À confirmer | 1 |" in synthese
    assert "| Couvert (déclaratif) | 0 |" in synthese
    assert "| Sans constat | 1 |" in synthese
    assert "Anomalies à vérifier : 2. Corrections automatiques : 1." in synthese


def test_les_ecarts_obligatoires_passent_en_premier():
    points = section(rediger(), "Points d’attention")

    assert points.index("**EX-02** (obligatoire)") < points.index(
        "**EX-01** (souhaitée)"
    )
    assert "Il manque 1 h au début ; 2 h à la fin." in points


def test_les_obligations_sans_conclusion_sont_signalees():
    points = section(rediger(), "Points d’attention").split("### Obligations")[1]

    assert "**EX-03** (obligatoire) Fournir un rapport mensuel — sans constat" in points
    assert "**EX-04** (obligatoire) Respecter un budget — à confirmer" in points


def test_un_souhait_a_confirmer_n_est_pas_une_obligation():
    resultat = creer_resultat()
    souhait = resultat.constats[0].model_copy(update={"statut": "a_confirmer"})
    resultat = creer_resultat(constats=(souhait, *resultat.constats[1:]))

    points = section(rediger(resultat), "Points d’attention")
    obligations = points.split("### Obligations")[1].split("### Anomalies")[0]

    assert "EX-01" not in obligations


def test_les_anomalies_sont_expliquees_en_francais():
    points = section(rediger(), "Points d’attention")

    assert "- **EX-03** aucun constat rendu : Rien rendu." in points
    assert "citation introuvable dans le document" in points
    assert "extrait\\_introuvable" not in points


def test_une_citation_non_verifiee_est_marquee_la_ou_elle_apparait():
    assert f"« {INVENTEE} » **(non vérifiée)**" in detail(rediger(), "EX-04")
    assert "(non vérifiée)" not in detail(rediger(), "EX-02")


def test_le_calcul_est_affiche_avant_la_justification_du_modele():
    texte = detail(rediger(), "EX-02")

    assert texte.index("- Calcul : Il manque 1 h") < texte.index("- Constat :")


def test_une_exigence_sans_constat_reste_visible():
    rapport = rediger()

    assert (
        "| EX-03 | Fournir un rapport mensuel | obligatoire | Sans constat |" in rapport
    )
    assert "- Statut : **Sans constat**" in detail(rapport, "EX-03")


def test_les_citations_indiquent_leur_source():
    rapport = rediger()

    assert (
        "- « Support de 8 h à 20 h requis » — /consultation/01.pdf, p. 1, "
        "section « Section »"
    ) in rapport
    assert "/entreprise/b.md, section" in rapport


@pytest.mark.parametrize("champ", ["justification", "extrait", "description"])
def test_un_texte_piege_ne_casse_pas_la_mise_en_page(champ):
    resultat = creer_resultat()
    premier = resultat.constats[0]
    if champ == "justification":
        constats = (premier.model_copy(update={"justification": PIEGE}),)
        resultat = creer_resultat(constats=constats + resultat.constats[1:])
    elif champ == "extrait":
        piege = citation("/entreprise/a.md", PIEGE)
        constats = (premier.model_copy(update={"citations": (piege,)}),)
        resultat = creer_resultat(constats=constats + resultat.constats[1:])
    else:
        piege = resultat.exigences[0].model_copy(update={"description": PIEGE})
        resultat = creer_resultat(exigences=(piege, *resultat.exigences[1:]))

    rapport = rediger(resultat)

    assert "![image]" not in rapport
    assert "<script>" not in rapport
    for ligne in section(rapport, "Matrice").strip().splitlines()[2:]:
        assert ligne.count("|") - ligne.count("\\|") == 7


def test_securiser_neutralise_sans_rien_perdre():
    assert securiser(PIEGE) == (
        "Texte \\| piégé \\!\\[image\\](https://exemple.invalid/fuite?x=1) \\<script\\>"
    )


def test_l_analyse_est_enregistree_sans_rien_ecraser(tmp_path):
    originale = analyse(consultation="maintenance portail", entreprise="pme/a")

    rapport, donnees = enregistrer_analyse(originale, tmp_path / "analyses")

    assert rapport.name == "20261205-143015_maintenance-portail_pme-a.md"
    relue = AnalyseEnregistree.model_validate_json(donnees.read_text("utf-8"))
    assert relue == originale
    assert rediger_rapport(relue) == rapport.read_text("utf-8")

    with pytest.raises(FileExistsError):
        enregistrer_analyse(originale, tmp_path / "analyses")
