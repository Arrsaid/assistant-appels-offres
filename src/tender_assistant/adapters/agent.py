from collections.abc import Mapping

from deepagents.backends.utils import create_file_data
from langchain.agents.middleware.model_call_limit import ModelCallLimitExceededError
from langchain.agents.middleware.tool_call_limit import ToolCallLimitExceededError
from langchain.agents.structured_output import ToolStrategy
from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel

from tender_assistant.agent import construire_agent
from tender_assistant.workflow.ports import Reponse, ReponseInvalide


class AgentLecteur:
    """Agent Deep Agents en lecture seule, qui rend une réponse typée."""

    def __init__(self, modele: BaseChatModel):
        self._modele = modele

    def chercher[T: BaseModel](
        self,
        schema: type[T],
        instructions: str,
        demande: str,
        fichiers: Mapping[str, str],
    ) -> Reponse[T]:
        # ToolStrategy : la réponse finale est un appel d’outil. ProviderStrategy
        # rendrait nos outils « stricts », ce que leurs schémas ne permettent pas.
        agent = construire_agent(
            self._modele,
            instructions,
            response_format=ToolStrategy(schema),
        )

        try:
            etat = agent.invoke(
                {
                    "files": {
                        chemin: create_file_data(contenu)
                        for chemin, contenu in fichiers.items()
                    },
                    "messages": [{"role": "user", "content": demande}],
                }
            )
        except (ModelCallLimitExceededError, ToolCallLimitExceededError) as erreur:
            raise ReponseInvalide("limite d’appels atteinte") from erreur

        if etat.get("structured_response") is None:
            raise ReponseInvalide("l’agent n’a pas rendu de réponse finale")

        consommations = [
            message.usage_metadata
            for message in etat["messages"]
            if getattr(message, "usage_metadata", None)
        ]

        return Reponse(
            contenu=etat["structured_response"],
            jetons_entree=sum(c["input_tokens"] for c in consommations),
            jetons_sortie=sum(c["output_tokens"] for c in consommations),
        )
