import operator
from collections import defaultdict
from collections.abc import Mapping
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from tender_assistant.domain.base import ModeleDomaine
from tender_assistant.domain.citations import Verdict, verifier_citation
from tender_assistant.domain.controles import Anomalie
from tender_assistant.domain.documents import Document
from tender_assistant.domain.modeles import STATUTS_A_PROUVER, Constat, Exigence, Statut
from tender_assistant.workflow.exigences import extraire_exigences
from tender_assistant.workflow.ports import Agent, Modele, ReponseInvalide
from tender_assistant.workflow.rapprochement import rapprocher

# Ces anomalies ne visent aucune exigence à refaire : les renvoyer serait inutile.
MOTIFS_NON_CORRIGIBLES = {"exigence_inconnue", "constat_en_double"}


class EtatAnalyse(TypedDict, total=False):
    consultation: dict[str, Document]
    entreprise: dict[str, Document]
    exigences: tuple[Exigence, ...]
    anomalies_exigences: tuple[Anomalie, ...]
    constats: tuple[Constat, ...]
    anomalies_constats: tuple[Anomalie, ...]
    corrections: int
    jetons_entree: Annotated[int, operator.add]
    jetons_sortie: Annotated[int, operator.add]


class ResultatAnalyse(ModeleDomaine):
    exigences: tuple[Exigence, ...]
    constats: tuple[Constat, ...]
    anomalies: tuple[Anomalie, ...]
    corrections: int
    jetons_entree: int
    jetons_sortie: int


def construire_workflow(modele: Modele, agent: Agent):
    """Le code fixe l’ordre des étapes ; le modèle n’intervient que dans deux."""

    def extraire(etat: EtatAnalyse) -> EtatAnalyse:
        resultat = extraire_exigences(modele, etat["consultation"])

        return {
            "exigences": resultat.exigences,
            "anomalies_exigences": resultat.anomalies,
            "jetons_entree": resultat.jetons_entree,
            "jetons_sortie": resultat.jetons_sortie,
        }

    def comparer(etat: EtatAnalyse) -> EtatAnalyse:
        resultat = rapprocher(agent, etat["exigences"], etat["entreprise"])

        return {
            "constats": resultat.constats,
            "anomalies_constats": resultat.anomalies,
            "corrections": 0,
            "jetons_entree": resultat.jetons_entree,
            "jetons_sortie": resultat.jetons_sortie,
        }

    def corriger(etat: EtatAnalyse) -> EtatAnalyse:
        retours = _retours(etat)
        a_refaire = [e for e in etat["exigences"] if e.id in retours]

        try:
            resultat = rapprocher(agent, a_refaire, etat["entreprise"], retours)
        except ReponseInvalide as erreur:
            echec = Anomalie(
                element="analyse",
                motif="correction_impossible",
                detail=str(erreur),
            )
            return {
                "anomalies_constats": (*etat["anomalies_constats"], echec),
                "corrections": etat["corrections"] + 1,
            }

        constats, anomalies = _garder_le_meilleur(
            etat, resultat.constats, resultat.anomalies
        )

        return {
            "constats": constats,
            "anomalies_constats": anomalies,
            "corrections": etat["corrections"] + 1,
            "jetons_entree": resultat.jetons_entree,
            "jetons_sortie": resultat.jetons_sortie,
        }

    def finaliser(etat: EtatAnalyse) -> EtatAnalyse:
        constats, anomalies = _retrograder_sans_preuve(etat)

        return {"constats": constats, "anomalies_constats": anomalies}

    def apres_comparaison(etat: EtatAnalyse) -> str:
        # Une seule correction : « corriger » mène toujours à « finaliser ».
        return "corriger" if _retours(etat) else "finaliser"

    graphe = StateGraph(EtatAnalyse)
    graphe.add_node("extraire", extraire)
    graphe.add_node("comparer", comparer)
    graphe.add_node("corriger", corriger)
    graphe.add_node("finaliser", finaliser)

    graphe.add_edge(START, "extraire")
    graphe.add_edge("extraire", "comparer")
    graphe.add_conditional_edges(
        "comparer", apres_comparaison, ["corriger", "finaliser"]
    )
    graphe.add_edge("corriger", "finaliser")
    graphe.add_edge("finaliser", END)

    return graphe.compile()


def analyser(
    modele: Modele,
    agent: Agent,
    consultation: Mapping[str, Document],
    entreprise: Mapping[str, Document],
) -> ResultatAnalyse:
    etat = construire_workflow(modele, agent).invoke(
        {
            "consultation": dict(consultation),
            "entreprise": dict(entreprise),
            "jetons_entree": 0,
            "jetons_sortie": 0,
        }
    )

    return ResultatAnalyse(
        exigences=etat["exigences"],
        constats=etat["constats"],
        anomalies=etat["anomalies_exigences"] + etat["anomalies_constats"],
        corrections=etat["corrections"],
        jetons_entree=etat["jetons_entree"],
        jetons_sortie=etat["jetons_sortie"],
    )


def _retours(etat: EtatAnalyse) -> dict[str, list[Anomalie]]:
    """Anomalies du rapprochement, regroupées par exigence à refaire."""
    attendus = {exigence.id for exigence in etat["exigences"]}
    retours = defaultdict(list)

    for anomalie in etat["anomalies_constats"]:
        if anomalie.motif in MOTIFS_NON_CORRIGIBLES:
            continue
        if anomalie.element in attendus:
            retours[anomalie.element].append(anomalie)

    return dict(retours)


def _garder_le_meilleur(
    etat: EtatAnalyse,
    nouveaux: tuple[Constat, ...],
    nouvelles: tuple[Anomalie, ...],
) -> tuple[tuple[Constat, ...], tuple[Anomalie, ...]]:
    """Une correction ne remplace l’ancien constat que si elle fait mieux."""
    constats = {constat.exigence_id: constat for constat in etat["constats"]}
    anomalies = _par_element(etat["anomalies_constats"])
    proposes = {constat.exigence_id: constat for constat in nouveaux}
    nouvelles_par_element = _par_element(nouvelles)

    for identifiant, constat in proposes.items():
        if len(nouvelles_par_element[identifiant]) < len(anomalies[identifiant]):
            constats[identifiant] = constat
            anomalies[identifiant] = nouvelles_par_element[identifiant]

    return (
        tuple(constats[identifiant] for identifiant in sorted(constats)),
        tuple(anomalie for liste in anomalies.values() for anomalie in liste),
    )


def _retrograder_sans_preuve(
    etat: EtatAnalyse,
) -> tuple[tuple[Constat, ...], tuple[Anomalie, ...]]:
    """Un statut affirmé exige au moins une citation de l’entreprise vérifiée."""
    constats = []
    anomalies = list(etat["anomalies_constats"])

    for constat in etat["constats"]:
        prouve = any(
            citation.vient_de_entreprise
            and verifier_citation(citation, etat["entreprise"]) == Verdict.VERIFIEE
            for citation in constat.citations
        )

        if constat.statut in STATUTS_A_PROUVER and not prouve:
            anomalies.append(
                Anomalie(
                    element=constat.exigence_id,
                    motif="statut_retrograde",
                    detail=f"{constat.statut} sans citation vérifiée",
                )
            )
            constat = Constat.model_validate(
                constat.model_dump() | {"statut": Statut.A_CONFIRMER}
            )

        constats.append(constat)

    return tuple(constats), tuple(anomalies)


def _par_element(anomalies) -> defaultdict[str, list[Anomalie]]:
    regroupees = defaultdict(list)
    for anomalie in anomalies:
        regroupees[anomalie.element].append(anomalie)

    return regroupees
