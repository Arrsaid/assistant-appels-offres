import pytest
from pydantic import ValidationError

from tender_assistant.domain.modeles import Citation, Constat, Exigence, Nature, Statut

CITATION_CONSULTATION = Citation(
    document="/consultation/01_consultation_maintenance.pdf",
    page=1,
    section="Exigences obligatoires",
    extrait="Support du lundi au vendredi, de 8 h à 20 h, heure de Paris.",
)

CITATION_ENTREPRISE = Citation(
    document="/entreprise/08_support_maintenance.md",
    page=None,
    section="Couverture",
    extrait="Du lundi au vendredi, 9 h–18 h, heure de Paris",
)


def creer_constat(**modifications) -> Constat:
    valeurs = {
        "exigence_id": "EX-03",
        "statut": Statut.ECART_EXPLICITE,
        "justification": "La plage proposée est plus courte.",
        "citations": (CITATION_CONSULTATION, CITATION_ENTREPRISE),
    }

    return Constat(**(valeurs | modifications))


def creer_exigence(**modifications) -> Exigence:
    valeurs = {
        "id": "EX-03",
        "description": "Assurer un support de 8 h à 20 h.",
        "nature": Nature.OBLIGATOIRE,
        "citations": (CITATION_CONSULTATION,),
    }

    return Exigence(**(valeurs | modifications))


def test_un_constat_complet_est_accepte():
    assert creer_constat().statut == "ecart_explicite"


def test_une_exigence_complete_est_acceptee():
    assert creer_exigence().nature == "obligatoire"


@pytest.mark.parametrize("statut", ["couvert_declaratif", "ecart_explicite"])
def test_un_statut_affirme_exige_une_citation_de_l_entreprise(statut):
    with pytest.raises(ValidationError, match="exige une citation"):
        creer_constat(statut=statut, citations=(CITATION_CONSULTATION,))


@pytest.mark.parametrize("statut", ["a_confirmer", "non_fourni"])
def test_une_absence_peut_ne_rien_citer(statut):
    assert creer_constat(statut=statut, citations=()).citations == ()


def test_une_reponse_a_une_question_n_a_ni_exigence_ni_statut():
    assert creer_constat(exigence_id=None, statut=None).statut is None


@pytest.mark.parametrize("champ", ["exigence_id", "statut"])
def test_exigence_et_statut_vont_ensemble(champ):
    with pytest.raises(ValidationError, match="vont toujours ensemble"):
        creer_constat(**{champ: None})


def test_une_decision_de_repondre_est_impossible():
    with pytest.raises(ValidationError, match="Extra inputs"):
        creer_constat(decision="répondre")


def test_un_statut_invente_est_refuse():
    with pytest.raises(ValidationError):
        creer_constat(statut="probablement_couvert")


def test_une_exigence_sans_citation_est_refusee():
    with pytest.raises(ValidationError):
        creer_exigence(citations=())


def test_une_exigence_ne_cite_pas_l_entreprise():
    with pytest.raises(ValidationError, match="que la consultation"):
        creer_exigence(citations=(CITATION_ENTREPRISE,))


@pytest.mark.parametrize(
    ("champ", "valeur"),
    [
        ("document", "/skills/analyse.md"),
        ("page", 0),
        ("section", "   "),
        ("extrait", ""),
    ],
)
def test_une_citation_mal_formee_est_refusee(champ, valeur):
    with pytest.raises(ValidationError):
        Citation(**(CITATION_CONSULTATION.model_dump() | {champ: valeur}))


def test_un_constat_ne_se_modifie_pas_apres_creation():
    constat = creer_constat()

    with pytest.raises(ValidationError, match="frozen"):
        constat.statut = Statut.COUVERT_DECLARATIF


def test_un_constat_survit_a_un_aller_retour_json():
    constat = creer_constat()

    assert Constat.model_validate_json(constat.model_dump_json()) == constat
