import re
from datetime import datetime
from pathlib import Path

from tender_assistant.domain.base import ModeleDomaine, TexteNonVide
from tender_assistant.domain.controles import Anomalie
from tender_assistant.domain.modeles import Citation, Constat, Exigence, Nature, Statut
from tender_assistant.workflow.analyse import ResultatAnalyse

LIBELLES_STATUTS = {
    Statut.ECART_EXPLICITE: "Écart explicite",
    Statut.A_CONFIRMER: "À confirmer",
    Statut.NON_FOURNI: "Non fourni",
    Statut.COUVERT_DECLARATIF: "Couvert (déclaratif)",
}
LIBELLES_NATURES = {
    Nature.OBLIGATOIRE: "obligatoire",
    Nature.SOUHAITEE: "souhaitée",
    Nature.NON_PRECISEE: "non précisée",
}
LIBELLES_MOTIFS = {
    "extrait_introuvable": "citation introuvable dans le document",
    "negation_omise": "citation qui omet une négation",
    "extrait_trop_court": "citation trop courte pour prouver quoi que ce soit",
    "page_inconnue": "page inexistante",
    "document_inconnu": "document inexistant",
    "exigence_refusee": "exigence mal formée, écartée",
    "citation_refusee": "citation mal formée, écartée",
    "statut_retrograde": "statut ramené à « à confirmer »",
    "ecart_non_calculable": "écart impossible à calculer",
    "constat_manquant": "aucun constat rendu",
    "constat_en_double": "constat en double, ignoré",
    "exigence_inconnue": "constat sans exigence correspondante, ignoré",
    "correction_impossible": "la correction automatique a échoué",
}
SANS_CONSTAT = "Sans constat"
STATUTS_A_SUIVRE = {Statut.A_CONFIRMER, Statut.NON_FOURNI}

# Caractères qui changeraient la mise en page : tableau, lien, image, HTML, gras.
SYMBOLES_MARKDOWN = re.compile(r"([\\`*_\[\]<>|!~#])")


class AnalyseEnregistree(ModeleDomaine):
    """Ce qui est écrit sur le disque : le résultat et son contexte."""

    consultation: TexteNonVide
    entreprise: TexteNonVide
    date: datetime
    resultat: ResultatAnalyse


def rediger_rapport(analyse: AnalyseEnregistree) -> str:
    """Rédige le rapport à partir des données ; aucun texte n’est inventé ici."""
    resultat = analyse.resultat
    constats = {constat.exigence_id: constat for constat in resultat.constats}
    anomalies: dict[str, list[Anomalie]] = {}
    for anomalie in resultat.anomalies:
        anomalies.setdefault(anomalie.element, []).append(anomalie)

    sections = [
        _entete(analyse),
        _synthese(resultat, constats),
        _points_d_attention(resultat, constats),
        _matrice(resultat.exigences, constats, anomalies),
        _details(resultat.exigences, constats, anomalies),
        _consommation(resultat),
    ]

    return "\n\n".join(sections) + "\n"


def enregistrer_analyse(
    analyse: AnalyseEnregistree,
    dossier: Path,
) -> tuple[Path, Path]:
    """Écrit le rapport et ses données sous un nom unique, sans rien écraser."""
    dossier.mkdir(parents=True, exist_ok=True)
    base = "_".join(
        [
            f"{analyse.date:%Y%m%d-%H%M%S}",
            _nom_de_fichier(analyse.consultation),
            _nom_de_fichier(analyse.entreprise),
        ]
    )

    rapport = dossier / f"{base}.md"
    donnees = dossier / f"{base}.json"
    if rapport.exists() or donnees.exists():
        raise FileExistsError(f"Une analyse porte déjà ce nom : {base}")

    donnees.write_text(analyse.model_dump_json(indent=2), encoding="utf-8")
    rapport.write_text(rediger_rapport(analyse), encoding="utf-8")

    return rapport, donnees


def securiser(texte: str) -> str:
    """Texte venu d’un document ou du modèle : une ligne, sans mise en forme."""
    return SYMBOLES_MARKDOWN.sub(r"\\\1", " ".join(texte.split()))


def _entete(analyse: AnalyseEnregistree) -> str:
    return "\n".join(
        [
            "# Analyse d’une consultation",
            "",
            "| | |",
            "|---|---|",
            f"| Consultation | {securiser(analyse.consultation)} |",
            f"| Entreprise | {securiser(analyse.entreprise)} |",
            f"| Date | {analyse.date:%d/%m/%Y %H:%M} |",
            "",
            "> Rapport généré automatiquement, à relire par une personne.",
            "> Il ne constitue pas une décision de répondre à la consultation.",
        ]
    )


def _synthese(resultat: ResultatAnalyse, constats: dict[str, Constat]) -> str:
    lignes = ["## Synthèse", "", "| Statut | Exigences |", "|---|---:|"]

    for statut, libelle in LIBELLES_STATUTS.items():
        nombre = sum(1 for constat in constats.values() if constat.statut == statut)
        lignes.append(f"| {libelle} | {nombre} |")

    sans_constat = sum(1 for e in resultat.exigences if e.id not in constats)
    if sans_constat:
        lignes.append(f"| {SANS_CONSTAT} | {sans_constat} |")

    lignes += [
        "",
        f"Exigences : {len(resultat.exigences)}. "
        f"Anomalies à vérifier : {len(resultat.anomalies)}. "
        f"Corrections automatiques : {resultat.corrections}.",
    ]

    return "\n".join(lignes)


def _points_d_attention(resultat: ResultatAnalyse, constats: dict[str, Constat]) -> str:
    def statut(exigence: Exigence) -> Statut | None:
        constat = constats.get(exigence.id)
        return constat.statut if constat else None

    ecarts = [e for e in resultat.exigences if statut(e) == Statut.ECART_EXPLICITE]
    ecarts.sort(key=lambda e: e.nature != Nature.OBLIGATOIRE)
    a_suivre = [
        e
        for e in resultat.exigences
        if e.nature == Nature.OBLIGATOIRE
        and (statut(e) in STATUTS_A_SUIVRE or e.id not in constats)
    ]

    lignes = ["## Points d’attention", "", "### Écarts explicites", ""]
    lignes += [_point(e, constats[e.id]) for e in ecarts] or ["Aucun."]

    lignes += ["", "### Obligations à confirmer", ""]
    lignes += [_point(e, constats.get(e.id)) for e in a_suivre] or ["Aucune."]

    lignes += ["", "### Anomalies à vérifier", ""]
    lignes += [
        f"- **{securiser(a.element)}** {_motif(a)} : {securiser(a.detail)}"
        for a in resultat.anomalies
    ] or ["Aucune."]

    return "\n".join(lignes)


def _point(exigence: Exigence, constat: Constat | None) -> str:
    if constat is None:
        precision = SANS_CONSTAT.lower()
    elif constat.ecart:
        precision = securiser(constat.ecart.resume)
    else:
        precision = LIBELLES_STATUTS[constat.statut].lower()

    return (
        f"- **{exigence.id}** ({LIBELLES_NATURES[exigence.nature]}) "
        f"{securiser(exigence.description)} — {precision}"
    )


def _matrice(
    exigences: tuple[Exigence, ...],
    constats: dict[str, Constat],
    anomalies: dict[str, list[Anomalie]],
) -> str:
    lignes = [
        "## Matrice",
        "",
        "| Exigence | Description | Nature | Statut | Calcul | Anomalies |",
        "|---|---|---|---|---|---:|",
    ]

    for exigence in exigences:
        constat = constats.get(exigence.id)
        statut = LIBELLES_STATUTS[constat.statut] if constat else SANS_CONSTAT
        calcul = securiser(constat.ecart.resume) if constat and constat.ecart else ""

        lignes.append(
            f"| {exigence.id} | {securiser(exigence.description)} "
            f"| {LIBELLES_NATURES[exigence.nature]} | {statut} | {calcul} "
            f"| {len(anomalies.get(exigence.id, []))} |"
        )

    return "\n".join(lignes)


def _details(
    exigences: tuple[Exigence, ...],
    constats: dict[str, Constat],
    anomalies: dict[str, list[Anomalie]],
) -> str:
    blocs = ["## Détail des exigences"]

    for exigence in exigences:
        constat = constats.get(exigence.id)
        problemes = anomalies.get(exigence.id, [])
        douteux = {a.detail for a in problemes}

        lignes = [
            f"### {exigence.id} — {securiser(exigence.description)}",
            "",
            f"- Nature : {LIBELLES_NATURES[exigence.nature]}",
        ]

        if constat is None:
            lignes.append(f"- Statut : **{SANS_CONSTAT}**")
        else:
            lignes.append(f"- Statut : **{LIBELLES_STATUTS[constat.statut]}**")
            # Le calcul passe avant le texte du modèle, qui peut se tromper.
            if constat.ecart:
                lignes.append(f"- Calcul : {securiser(constat.ecart.resume)}")
            lignes.append(f"- Constat : {securiser(constat.justification)}")

        lignes += ["", "Consultation :", ""]
        lignes += [_citation(c, douteux) for c in exigence.citations]

        if constat is not None:
            entreprise = [_citation(c, douteux) for c in constat.citations]
            lignes += ["", "Entreprise :", ""]
            lignes += entreprise or ["- Aucune citation."]

        if problemes:
            lignes += ["", "À vérifier :", ""]
            lignes += [f"- {_motif(a)} : {securiser(a.detail)}" for a in problemes]

        blocs.append("\n".join(lignes))

    return "\n\n".join(blocs)


def _citation(citation: Citation, douteux: set[str]) -> str:
    page = f", p. {citation.page}" if citation.page is not None else ""
    alerte = " **(non vérifiée)**" if citation.extrait in douteux else ""

    return (
        f"- « {securiser(citation.extrait)} »{alerte} — "
        f"{securiser(citation.document)}{page}, "
        f"section « {securiser(citation.section)} »"
    )


def _motif(anomalie: Anomalie) -> str:
    return LIBELLES_MOTIFS.get(anomalie.motif, securiser(anomalie.motif))


def _consommation(resultat: ResultatAnalyse) -> str:
    return (
        "## Consommation\n\n"
        f"Jetons : {resultat.jetons_entree} lus, {resultat.jetons_sortie} produits."
    )


def _nom_de_fichier(texte: str) -> str:
    return re.sub(r"[^\w-]+", "-", texte).strip("-") or "sans-nom"
