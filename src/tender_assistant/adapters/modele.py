from langchain_openai import ChatOpenAI
from openai import ContentFilterFinishReasonError, LengthFinishReasonError
from pydantic import BaseModel, ValidationError

from tender_assistant.workflow.ports import Reponse, ReponseInvalide

DELAI_MAX_SECONDES = 180
NOUVEAUX_ESSAIS = 2


def creer_modele(nom_modele: str, **options) -> ChatOpenAI:
    return ChatOpenAI(
        model=nom_modele,
        reasoning_effort="none",
        store=False,
        timeout=DELAI_MAX_SECONDES,
        max_retries=NOUVEAUX_ESSAIS,
        **options,
    )


class ModeleOpenAI:
    """Traduit les demandes du workflow pour OpenAI, et ses erreurs en retour."""

    def __init__(self, modele: ChatOpenAI):
        self._modele = modele

    def demander[T: BaseModel](
        self,
        schema: type[T],
        instructions: str,
        contenu: str,
    ) -> Reponse[T]:
        modele_structure = self._modele.with_structured_output(
            schema,
            method="json_schema",
            strict=True,
            include_raw=True,
        )

        try:
            reponse = modele_structure.invoke(
                [("system", instructions), ("human", contenu)]
            )
        except LengthFinishReasonError as erreur:
            raise ReponseInvalide("réponse tronquée") from erreur
        except ContentFilterFinishReasonError as erreur:
            raise ReponseInvalide("réponse bloquée par le filtre") from erreur
        except ValidationError as erreur:
            raise ReponseInvalide("réponse hors format") from erreur

        if reponse["parsed"] is None:
            raise ReponseInvalide("refus du modèle") from reponse["parsing_error"]

        consommation = reponse["raw"].usage_metadata or {}

        return Reponse(
            contenu=reponse["parsed"],
            jetons_entree=consommation.get("input_tokens", 0),
            jetons_sortie=consommation.get("output_tokens", 0),
        )
