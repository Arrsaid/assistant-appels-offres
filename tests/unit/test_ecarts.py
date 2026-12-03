from decimal import Decimal

import pytest
from pydantic import ValidationError

from tender_assistant.domain.ecarts import (
    Delai,
    EcartDelai,
    EcartPlage,
    Jour,
    PlageHoraire,
)
from tender_assistant.domain.modeles import Citation, Constat

SEMAINE = ["lundi", "mardi", "mercredi", "jeudi", "vendredi"]


def plage(debut: str, fin: str, jours=SEMAINE) -> PlageHoraire:
    return PlageHoraire(jours=jours, debut=debut, fin=fin)


def ecart_plage(demande: tuple[str, str], offre: tuple[str, str]) -> EcartPlage:
    return EcartPlage(demande=plage(*demande), offre=plage(*offre))


def ecart_delai(
    demande: str,
    offre: str,
    limite_exclue: bool = False,
) -> EcartDelai:
    return EcartDelai(
        demande=Delai(valeur=demande, unite="heures_ouvrees"),
        offre=Delai(valeur=offre, unite="heures_ouvrees"),
        limite_exclue=limite_exclue,
    )


def creer_constat(statut: str, ecart) -> Constat:
    return Constat(
        exigence_id="EX-03",
        statut=statut,
        justification="Comparaison des plages.",
        citations=(
            Citation(
                document="/entreprise/08_support_maintenance.md",
                page=None,
                section="Couverture",
                extrait="Du lundi au vendredi, 9 h–18 h, heure de Paris",
            ),
        ),
        ecart=ecart,
    )


ECART_REEL = ecart_plage(("08:00", "20:00"), ("09:00", "18:00"))
ECART_NUL = ecart_plage(("09:00", "18:00"), ("08:00", "20:00"))


def test_l_erreur_des_deux_heures_du_matin_est_corrigee():
    assert ECART_REEL.minutes_manquantes_debut == 60
    assert ECART_REEL.minutes_manquantes_fin == 120
    assert ECART_REEL.resume == "Il manque 1 h au début ; 2 h à la fin."


@pytest.mark.parametrize(
    ("demande", "offre", "debut", "fin"),
    [
        (("09:00", "18:00"), ("09:00", "18:00"), 0, 0),
        (("09:00", "18:00"), ("08:00", "20:00"), 0, 0),
        (("08:30", "18:00"), ("09:00", "18:00"), 30, 0),
        (("00:00", "24:00"), ("09:00", "18:00"), 540, 360),
        (("08:00", "12:00"), ("14:00", "18:00"), 240, 0),
        (("14:00", "18:00"), ("08:00", "12:00"), 0, 240),
    ],
)
def test_les_minutes_manquantes_sont_calculees(demande, offre, debut, fin):
    ecart = ecart_plage(demande, offre)

    assert ecart.minutes_manquantes_debut == debut
    assert ecart.minutes_manquantes_fin == fin
    assert ecart.respecte == (debut == fin == 0)


def test_les_jours_manquants_sont_detectes():
    ecart = EcartPlage(
        demande=plage("09:00", "18:00", [*SEMAINE, "dimanche", "samedi"]),
        offre=plage("09:00", "18:00"),
    )

    assert ecart.jours_manquants == (Jour.SAMEDI, Jour.DIMANCHE)
    assert not ecart.respecte
    assert ecart.resume == "Il manque les jours suivants : samedi, dimanche."


def test_les_jours_sont_tries_et_sans_doublon():
    assert plage("09:00", "18:00", ["mardi", "lundi", "mardi"]).jours == (
        Jour.LUNDI,
        Jour.MARDI,
    )


@pytest.mark.parametrize(
    ("debut", "fin"),
    [("18:00", "09:00"), ("09:00", "09:00"), ("8 h", "20 h"), ("09:00", "25:00")],
)
def test_une_plage_invalide_est_refusee(debut, fin):
    with pytest.raises(ValidationError):
        plage(debut, fin)


@pytest.mark.parametrize(
    ("demande", "offre", "limite_exclue", "respecte", "depassement"),
    [
        ("2", "4", True, False, "2"),
        ("2", "2", True, False, "0"),
        ("2", "2", False, True, "0"),
        ("2", "1", True, True, "0"),
        ("0.5", "1", False, False, "0.5"),
    ],
)
def test_les_delais_sont_compares(demande, offre, limite_exclue, respecte, depassement):
    ecart = ecart_delai(demande, offre, limite_exclue)

    assert ecart.respecte == respecte
    assert ecart.depassement == Decimal(depassement)


@pytest.mark.parametrize(
    ("ecart", "resume"),
    [
        (ecart_delai("2", "4"), "Dépassement : 2 heures ouvrées."),
        (ecart_delai("0.5", "11"), "Dépassement : 10,5 heures ouvrées."),
        (ecart_delai("2", "1"), "Le délai demandé est respecté."),
        (
            ecart_delai("2", "2", limite_exclue=True),
            "Le délai proposé doit être strictement inférieur à la limite.",
        ),
        (ECART_NUL, "La plage demandée est entièrement couverte."),
        (
            ecart_plage(("08:15", "18:30"), ("09:45", "18:00")),
            "Il manque 1 h 30 au début ; 30 min à la fin.",
        ),
    ],
)
def test_le_resume_est_redige_par_le_code(ecart, resume):
    assert ecart.resume == resume


def test_deux_unites_differentes_ne_se_comparent_pas():
    with pytest.raises(ValidationError, match="ne se comparent pas"):
        EcartDelai(
            demande=Delai(valeur="2", unite="heures_ouvrees"),
            offre=Delai(valeur="1", unite="jours_ouvres"),
            limite_exclue=False,
        )


@pytest.mark.parametrize(
    ("statut", "ecart"),
    [
        ("couvert_declaratif", ECART_REEL),
        ("non_fourni", ECART_REEL),
        ("ecart_explicite", ECART_NUL),
        ("non_fourni", ECART_NUL),
    ],
)
def test_un_statut_ne_peut_pas_contredire_le_calcul(statut, ecart):
    with pytest.raises(ValidationError, match="contredit le calcul"):
        creer_constat(statut, ecart)


@pytest.mark.parametrize(
    ("statut", "ecart"),
    [
        ("ecart_explicite", ECART_REEL),
        ("a_confirmer", ECART_REEL),
        ("couvert_declaratif", ECART_NUL),
        ("a_confirmer", ECART_NUL),
    ],
)
def test_un_statut_coherent_avec_le_calcul_est_accepte(statut, ecart):
    assert creer_constat(statut, ecart).statut == statut


def test_un_ecart_calcule_ne_peut_pas_etre_fourni_par_le_modele():
    with pytest.raises(ValidationError, match="Extra inputs"):
        EcartPlage(
            demande=plage("08:00", "20:00"),
            offre=plage("09:00", "18:00"),
            minutes_manquantes_debut=120,
        )


@pytest.mark.parametrize("ecart", [ECART_REEL, ecart_delai("2", "4", True)])
def test_un_constat_chiffre_survit_a_un_aller_retour_json(ecart):
    constat = creer_constat("ecart_explicite", ecart)

    assert Constat.model_validate_json(constat.model_dump_json()) == constat
