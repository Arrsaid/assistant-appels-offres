from itertools import count

import pytest
from deepagents.backends.utils import create_file_data
from langchain.agents.middleware.model_call_limit import ModelCallLimitExceededError
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from tender_assistant.agent import construire_agent, creer_agent


class FauxModele(GenericFakeChatModel):
    """Modèle simulé : il récite des réponses préparées, sans appel réseau."""

    def bind_tools(self, tools, **kwargs):
        return self


def appeler_outil(nom: str, identifiant: str = "1", **arguments) -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[{"name": nom, "args": arguments, "id": identifiant}],
    )


def lancer(reponses) -> dict:
    agent = construire_agent(FauxModele(messages=iter(reponses)), "Instructions")

    return agent.invoke(
        {
            "files": {"/entreprise/a.md": create_file_data("Douze salariés.")},
            "messages": [{"role": "user", "content": "Analyse."}],
        }
    )


def test_agent_expose_uniquement_des_outils_de_lecture(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "cle-de-test")

    agent = creer_agent("Instructions", "gpt-5.6-luna")

    outils = set(agent.nodes["tools"].bound.tools_by_name)
    assert outils == {"ls", "read_file", "glob", "grep"}


def test_agent_peut_lire_un_document():
    resultat = lancer(
        [
            appeler_outil("read_file", file_path="/entreprise/a.md"),
            AIMessage("Terminé."),
        ]
    )

    lectures = [m.content for m in resultat["messages"] if m.type == "tool"]
    assert "Douze salariés." in lectures[0]


def test_agent_ne_peut_pas_ecrire():
    resultat = lancer(
        [
            appeler_outil("write_file", file_path="/pirate.md", content="X"),
            AIMessage("Terminé."),
        ]
    )

    assert "/pirate.md" not in resultat["files"]


def test_agent_en_boucle_est_arrete():
    boucle_infinie = (
        appeler_outil("read_file", str(numero), file_path="/entreprise/a.md")
        for numero in count()
    )

    with pytest.raises(ModelCallLimitExceededError):
        lancer(boucle_infinie)
