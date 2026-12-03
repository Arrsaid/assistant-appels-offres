from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

TexteNonVide = Annotated[str, Field(min_length=1)]


class ModeleDomaine(BaseModel):
    """Réglages communs : aucun champ inconnu, aucune modification après coup."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        str_strip_whitespace=True,
    )
