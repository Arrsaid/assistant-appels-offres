from itertools import count

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from pydantic import BaseModel, ConfigDict

from tender_assistant.adapters.agent import AgentLecteur
from tender_assistant.workflow.ports import ReponseInvalide


class Effectif(BaseModel):
    model_config = ConfigDict(extra="forbid")

    salaries: int


class FauxModele(GenericFakeChatModel):
    """Modèle simulé : il récite des réponses préparées, sans appel réseau."""

    outils: list = []

    def bind_tools(self, tools, **kwargs):
        self.outils.append(kwargs)

        return self


def appeler(nom: str, arguments: dict, numero: int = 1) -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[{"name": nom, "args": arguments, "id": str(numero)}],
        usage_metadata={"input_tokens": 100, "output_tokens": 10, "total_tokens": 110},
    )


def lire(numero: int = 1) -> AIMessage:
    return appeler("read_file", {"file_path": "/entreprise/a.md"}, numero)


def chercher(messages):
    modele = FauxModele(messages=iter(messages), outils=[])
    reponse = AgentLecteur(modele).chercher(
        schema=Effectif,
        instructions="Règles",
        demande="Combien de salariés ?",
        fichiers={"/entreprise/a.md": "Douze salariés."},
    )

    return reponse, modele


def test_la_reponse_finale_est_typee_et_les_jetons_additionnes():
    reponse, _ = chercher([lire(), appeler("Effectif", {"salaries": 12}, 2)])

    assert reponse.contenu == Effectif(salaries=12)
    assert (reponse.jetons_entree, reponse.jetons_sortie) == (200, 20)


@pytest.mark.parametrize("arguments", [{"salaries": "douze"}, {}, {"total": 12}])
def test_une_reponse_hors_format_est_redemandee(arguments):
    reponse, _ = chercher(
        [
            appeler("Effectif", arguments),
            appeler("Effectif", {"salaries": 12}, 2),
        ]
    )

    assert reponse.contenu == Effectif(salaries=12)


def test_une_reponse_toujours_hors_format_est_abandonnee():
    with pytest.raises(ReponseInvalide, match="limite d’appels"):
        chercher(appeler("Effectif", {}, numero) for numero in count())


def test_une_reponse_en_texte_libre_est_refusee():
    with pytest.raises(ReponseInvalide, match="réponse finale"):
        chercher([AIMessage("Douze salariés.")])


def test_un_agent_en_boucle_est_arrete():
    with pytest.raises(ReponseInvalide, match="limite d’appels"):
        chercher(lire(numero) for numero in count())


def test_les_outils_ne_sont_pas_envoyes_en_mode_strict():
    _, modele = chercher([appeler("Effectif", {"salaries": 12})])

    assert modele.outils
    assert not any(options.get("strict") for options in modele.outils)
